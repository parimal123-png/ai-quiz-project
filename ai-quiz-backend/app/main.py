import random
from sqlalchemy import func
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware

from .database import engine, Base, get_db
from . import models
from . import schemas
from .auth_utils import hash_password, verify_password
from .jwt_utils import create_access_token


def generate_slug(name: str) -> str:
    # simple slug: lowercase, replace spaces with hyphen
    return name.strip().lower().replace(" ", "-")


app = FastAPI(title="AI Quiz Backend")
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,          # Frontend URLs allowed
    allow_credentials=True,
    allow_methods=["*"],            # Allow all methods (GET, POST, etc.)
    allow_headers=["*"],            # Allow all headers
)


# Create all tables in the database (only if they don't exist)
Base.metadata.create_all(bind=engine)


@app.get("/")
def read_root():
    return {"message": "AI Quiz Backend is running"}


@app.get("/db-test")
def db_test(db: Session = Depends(get_db)):
    """
    Simple test to ensure DB connection works.
    Returns how many users are in the database.
    """
    user_count = db.query(models.User).count()
    return {"user_count": user_count}


@app.post("/signup", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def signup(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    Create a new user account.
    """

    # 1. Check if email already exists
    existing = db.query(models.User).filter(models.User.email == user_in.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # 2. Hash the password
    hashed = hash_password(user_in.password)

    # 3. Create User model instance
    user = models.User(
        name=user_in.name,
        email=user_in.email,
        password_hash=hashed,
        role="student",
    )

    # 4. Save to DB
    db.add(user)
    db.commit()
    db.refresh(user)

    # 5. Return user data (without password)
    return user


@app.post("/login", response_model=schemas.LoginResponse)
def login(user_in: schemas.LoginRequest, db: Session = Depends(get_db)):
    """
    User login: returns JWT access token.
    """
    # 1. Find user by email
    user = db.query(models.User).filter(models.User.email == user_in.email).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or password")

    # 2. Check password
    if not verify_password(user_in.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid email or password")

    # 3. Create JWT token
    token = create_access_token({"user_id": user.id})

    return schemas.LoginResponse(access_token=token)


@app.post("/topics", response_model=schemas.TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(topic_in: schemas.TopicCreate, db: Session = Depends(get_db)):
    """
    Create a new topic.
    For now, this is open; later we can restrict to admin users.
    """
    # Create slug
    slug = generate_slug(topic_in.name)

    # Check if slug already exists
    existing = db.query(models.Topic).filter(
        func.lower(models.Topic.slug) == slug
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Topic with this name/slug already exists",
        )

    topic = models.Topic(
        name=topic_in.name,
        slug=slug,
        category=topic_in.category,
        description=topic_in.description,
        context_text=topic_in.context_text,
        default_difficulty=topic_in.default_difficulty,
    )

    db.add(topic)
    db.commit()
    db.refresh(topic)

    return topic


@app.get("/topics", response_model=list[schemas.TopicOut])
def list_topics(db: Session = Depends(get_db)):
    """
    List all active topics.
    """
    topics = db.query(models.Topic).filter(models.Topic.is_active == True).all()
    return topics


@app.get("/topics/{topic_id}", response_model=schemas.TopicOut)
def get_topic(topic_id: int, db: Session = Depends(get_db)):
    """
    Get a single topic by ID.
    """
    topic = (
        db.query(models.Topic)
        .filter(models.Topic.id == topic_id, models.Topic.is_active == True)
        .first()
    )
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    return topic


@app.post(
    "/topics/{topic_id}/questions", response_model=schemas.QuestionOut, status_code=status.HTTP_201_CREATED
)
def create_question(topic_id: int, q: schemas.QuestionCreate, db: Session = Depends(get_db)):
    """
    Create a question under a topic.
    """
    topic = db.query(models.Topic).filter(models.Topic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")

    question = models.Question(
        topic_id=topic_id,
        question_text=q.question_text,
        option_a=q.option_a,
        option_b=q.option_b,
        option_c=q.option_c,
        option_d=q.option_d,
        correct_option=q.correct_option.upper(),
        explanation=q.explanation,
        difficulty=q.difficulty,
        ai_generated=q.ai_generated,
    )

    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@app.get("/topics/{topic_id}/questions", response_model=list[schemas.QuestionOut])
def list_questions(topic_id: int, db: Session = Depends(get_db)):
    topic = db.query(models.Topic).filter(models.Topic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")

    questions = (
        db.query(models.Question)
        .filter(models.Question.topic_id == topic_id)
        .all()
    )
    return questions


@app.post("/quiz/start", response_model=schemas.QuizStartResponse)
def start_quiz(data: schemas.QuizStartRequest, db: Session = Depends(get_db)):
    """
    Start a quiz session for a user on a specific topic.
    Randomly selects questions and creates QuizSession + QuizSessionQuestion.
    """

    # Check if topic exists
    topic = db.query(models.Topic).filter(models.Topic.id == data.topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")

    # --- SMART QUESTION SELECTION (NO REPEAT) ---

    # 1. Get all questions for this topic
    all_questions = (
        db.query(models.Question)
        .filter(models.Question.topic_id == data.topic_id)
        .all()
    )

    if len(all_questions) == 0:
        raise HTTPException(
            status_code=400, detail="No questions available for this topic"
        )

    # 2. Get all question_ids already answered by this user in this topic
    answered_questions = (
        db.query(models.QuizSessionQuestion.question_id)
        .join(models.QuizSession)
        .filter(
            models.QuizSession.user_id == 1,  # TEMP: user = 1
            models.QuizSession.topic_id == data.topic_id,
        )
        .distinct()
        .all()
    )

    answered_ids = [row[0] for row in answered_questions]

    # 3. Filter out questions the user has already answered
    unanswered = [q for q in all_questions if q.id not in answered_ids]

    # 4. If not enough unanswered questions left → reset / refill
    num = data.num_questions

    if len(unanswered) < num:
        # Not enough new questions → allow old ones to fill the gap
        # But still try to give all unused ones first
        remaining_needed = num - len(unanswered)

        # Get previously answered questions back (but random)
        used_questions = [q for q in all_questions if q.id in answered_ids]
        random.shuffle(used_questions)
        refill = used_questions[:remaining_needed]

        final_questions = unanswered + refill
    else:
        # Enough fresh questions → randomly pick
        final_questions = random.sample(unanswered, num)

    # Actual number of questions selected
    num = len(final_questions)

    # Create quiz session
    session = models.QuizSession(
        user_id=1,  # TEMP: until we add authenticated user
        topic_id=data.topic_id,
        total_questions=num,
        attempted_questions=0,
        correct_answers=0,
        wrong_answers=0,
        skipped_questions=0,
        accuracy=0.0,
        mode="solo",
        difficulty_level=topic.default_difficulty,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    session_questions: list[schemas.QuizQuestion] = []

    # Save selected questions inside QuizSessionQuestion
    for idx, q in enumerate(final_questions):
        sq = models.QuizSessionQuestion(
            quiz_session_id=session.id,
            question_id=q.id,
            order_index=idx,
            difficulty=q.difficulty,
        )
        db.add(sq)
        db.commit()
        db.refresh(sq)

        # Prepare response version
        session_questions.append(
            schemas.QuizQuestion(
                session_question_id=sq.id,
                question_id=q.id,
                question_text=q.question_text,
                option_a=q.option_a,
                option_b=q.option_b,
                option_c=q.option_c,
                option_d=q.option_d,
            )
        )

    return schemas.QuizStartResponse(
        session_id=session.id,
        topic_id=data.topic_id,
        questions=session_questions,
    )


@app.post("/quiz/answer", response_model=schemas.AnswerResponse)
def submit_answer(data: schemas.AnswerRequest, db: Session = Depends(get_db)):
    """
    Submit answer for a quiz question.
    Updates the session stats and returns correctness & updated stats.
    """

    # 1. Fetch session-question
    sq = (
        db.query(models.QuizSessionQuestion)
        .filter(models.QuizSessionQuestion.id == data.session_question_id)
        .first()
    )

    if not sq:
        raise HTTPException(status_code=404, detail="Session question not found")

    # 2. Fetch real question
    question = (
        db.query(models.Question)
        .filter(models.Question.id == sq.question_id)
        .first()
    )

    # Check skipped
    if data.selected_option is None:
        sq.user_answer = None
        sq.is_correct = None
        sq.is_skipped = True
    else:
        user_ans = data.selected_option.upper()
        sq.user_answer = user_ans
        sq.is_skipped = False
        sq.is_correct = user_ans == question.correct_option

    # Save time taken
    sq.time_taken_sec = data.time_taken_sec
    db.commit()

    # 3. Update question stats
    question.times_asked += 1
    if sq.is_correct:
        question.times_answered_correct += 1
    db.commit()

    # 4. Update session stats
    session = (
        db.query(models.QuizSession)
        .filter(models.QuizSession.id == sq.quiz_session_id)
        .first()
    )

    session.attempted_questions += 1

    if sq.is_correct:
        session.correct_answers += 1
    elif sq.is_skipped:
        session.skipped_questions += 1
    else:
        session.wrong_answers += 1

    # Calculate accuracy
    if session.attempted_questions > 0:
        session.accuracy = (session.correct_answers / session.attempted_questions) * 100

    db.commit()
    db.refresh(session)

    # 5. Prepare response
    updated_stats = {
        "attempted": session.attempted_questions,
        "correct": session.correct_answers,
        "wrong": session.wrong_answers,
        "skipped": session.skipped_questions,
        "accuracy": session.accuracy,
    }

    return schemas.AnswerResponse(
        is_correct=sq.is_correct,
        correct_option=question.correct_option,
        updated_stats=updated_stats,
    )
@app.post("/quiz/finish", response_model=schemas.FinishQuizResponse)
def finish_quiz(data: schemas.FinishQuizRequest, db: Session = Depends(get_db)):
    """
    Mark a quiz session as finished and return final stats.
    """

    # 1. Find the session
    session = db.query(models.QuizSession).filter(
        models.QuizSession.id == data.session_id
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="Quiz session not found")

    # 2. Update timing
    session.total_time_taken_sec = data.total_time_taken_sec

    # Use attempted_questions (or total_questions if you prefer)
    denom = session.attempted_questions if session.attempted_questions > 0 else session.total_questions
    if denom > 0:
        session.average_time_per_question = data.total_time_taken_sec / denom

    # 3. Mark as completed & set end time
    session.status = "completed"
    session.ended_at = datetime.utcnow()

    # 4. Decide pass/fail rule (for now: 60%+ = pass)
    session.passed = session.accuracy >= 60.0

    db.commit()
    db.refresh(session)

    # 5. Build response
    return schemas.FinishQuizResponse(
        session_id=session.id,
        topic_id=session.topic_id,
        attempted_questions=session.attempted_questions,
        total_questions=session.total_questions,
        correct_answers=session.correct_answers,
        wrong_answers=session.wrong_answers,
        skipped_questions=session.skipped_questions,
        accuracy=session.accuracy,
        passed=session.passed,
        average_time_per_question=session.average_time_per_question,
        total_time_taken_sec=session.total_time_taken_sec,
    )