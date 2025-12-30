from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str

    class Config:
        from_attributes = True  # for SQLAlchemy models → Pydantic
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

from typing import Optional, List  # add at top if not already

# ... keep existing UserCreate, UserOut, LoginRequest, LoginResponse ...


class TopicCreate(BaseModel):
    name: str
    category: Optional[str] = None
    description: Optional[str] = None
    context_text: Optional[str] = None
    default_difficulty: str = "medium"


class TopicOut(BaseModel):
    id: int
    name: str
    slug: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    default_difficulty: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True
class QuestionCreate(BaseModel):
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: str
    explanation: str | None = None
    difficulty: str = "medium"
    ai_generated: bool = False


class QuestionOut(BaseModel):
    id: int
    topic_id: int
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: str
    explanation: str | None
    difficulty: str
    ai_generated: bool

    class Config:
        from_attributes = True
class QuizStartRequest(BaseModel):
    topic_id: int
    num_questions: int = 5


class QuizQuestion(BaseModel):
    session_question_id: int
    question_id: int
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str

    class Config:
        from_attributes = True


class QuizStartResponse(BaseModel):
    session_id: int
    topic_id: int
    questions: list[QuizQuestion]
class AnswerRequest(BaseModel):
    session_question_id: int
    selected_option: str | None = None
    time_taken_sec: int = 0


class AnswerResponse(BaseModel):
    is_correct: bool | None
    correct_option: str
    updated_stats: dict
class FinishQuizRequest(BaseModel):
    session_id: int
    total_time_taken_sec: int = 0


class FinishQuizResponse(BaseModel):
    session_id: int
    topic_id: int
    attempted_questions: int
    total_questions: int
    correct_answers: int
    wrong_answers: int
    skipped_questions: int
    accuracy: float
    passed: bool
    average_time_per_question: float
    total_time_taken_sec: int




