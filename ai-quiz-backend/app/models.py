from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, ForeignKey, Float
)
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="student")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    quiz_sessions = relationship("QuizSession", back_populates="user")
    topic_stats = relationship("UserTopicStats", back_populates="user")


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, index=True)
    category = Column(String(255))
    description = Column(String)
    context_text = Column(String)
    default_difficulty = Column(String(50), default="medium")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    questions = relationship("Question", back_populates="topic")
    quiz_sessions = relationship("QuizSession", back_populates="topic")
    topic_stats = relationship("UserTopicStats", back_populates="topic")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    question_text = Column(String, nullable=False)
    option_a = Column(String, nullable=False)
    option_b = Column(String, nullable=False)
    option_c = Column(String, nullable=False)
    option_d = Column(String, nullable=False)
    correct_option = Column(String(1), nullable=False)  # 'A' | 'B' | 'C' | 'D'
    explanation = Column(String)
    difficulty = Column(String(50), default="medium")
    ai_generated = Column(Boolean, default=False)
    source = Column(String(50), default="manual")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    times_asked = Column(Integer, default=0)
    times_answered_correct = Column(Integer, default=0)

    topic = relationship("Topic", back_populates="questions")
    session_questions = relationship("QuizSessionQuestion", back_populates="question")


class QuizSession(Base):
    __tablename__ = "quiz_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime)
    mode = Column(String(50), default="solo")  # solo/friend/global
    status = Column(String(50), default="in_progress")  # in_progress/completed/abandoned

    # Performance stats
    total_questions = Column(Integer, default=0)
    attempted_questions = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)
    wrong_answers = Column(Integer, default=0)
    skipped_questions = Column(Integer, default=0)
    accuracy = Column(Float, default=0.0)  # 0-100
    passed = Column(Boolean, default=False)

    # Quiz difficulty & scoring
    difficulty_level = Column(String(50), default="medium")
    score = Column(Float, default=0.0)

    # Timing
    average_time_per_question = Column(Float, default=0.0)
    total_time_taken_sec = Column(Integer, default=0)

    user = relationship("User", back_populates="quiz_sessions")
    topic = relationship("Topic", back_populates="quiz_sessions")
    questions = relationship("QuizSessionQuestion", back_populates="quiz_session")


class QuizSessionQuestion(Base):
    __tablename__ = "quiz_session_questions"

    id = Column(Integer, primary_key=True, index=True)
    quiz_session_id = Column(Integer, ForeignKey("quiz_sessions.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    order_index = Column(Integer, default=0)
    user_answer = Column(String(1))  # 'A' | 'B' | 'C' | 'D' or None
    is_correct = Column(Boolean)
    is_skipped = Column(Boolean, default=False)
    time_taken_sec = Column(Integer, default=0)
    difficulty = Column(String(50))  # copy of question difficulty

    quiz_session = relationship("QuizSession", back_populates="questions")
    question = relationship("Question", back_populates="session_questions")


class UserTopicStats(Base):
    __tablename__ = "user_topic_stats"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)

    total_quiz_sessions = Column(Integer, default=0)
    total_questions_attempted = Column(Integer, default=0)
    total_questions_skipped = Column(Integer, default=0)
    total_correct_answers = Column(Integer, default=0)
    total_wrong_answers = Column(Integer, default=0)
    overall_accuracy = Column(Float, default=0.0)
    last_attempt_at = Column(DateTime)

    best_score = Column(Float, default=0.0)
    average_score = Column(Float, default=0.0)
    avg_time_per_question = Column(Float, default=0.0)

    user = relationship("User", back_populates="topic_stats")
    topic = relationship("Topic", back_populates="topic_stats")
