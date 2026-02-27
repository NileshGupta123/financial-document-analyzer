import os
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import create_engine, Column, String, Text, DateTime, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# Use SQLite by default for easier setup, can switch to MySQL via DATABASE_URL env var
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./financial_analyzer.db"  # SQLite fallback
)

# If using MySQL, ensure the database exists
if "mysql" in DATABASE_URL:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=3600,
        echo=False,
    )
else:
    # SQLite doesn't need pool_pre_ping
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
        echo=False,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class AnalysisJob(Base):
    """Stores each document analysis request and its result."""
    __tablename__ = "analysis_jobs"

    job_id        = Column(String(36),  primary_key=True, index=True)
    status        = Column(String(20),  default="pending")
    query         = Column(Text,        nullable=False)
    file_name     = Column(String(255), nullable=True)
    result        = Column(Text,        nullable=True)
    error_message = Column(Text,        nullable=True)
    duration_sec  = Column(Float,       nullable=True)
    created_at    = Column(DateTime,    default=datetime.utcnow)
    updated_at    = Column(DateTime,    default=datetime.utcnow, onupdate=datetime.utcnow)


def create_tables():
    """Create all database tables on startup."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency — yields a DB session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── CRUD helpers ──────────────────────────────────────────────────────────────

def create_job(db: Session, job_id: str, query: str, file_name: str) -> AnalysisJob:
    job = AnalysisJob(
        job_id=job_id,
        status="pending",
        query=query,
        file_name=file_name,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def update_job_processing(db: Session, job_id: str) -> None:
    db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).update(
        {"status": "processing", "updated_at": datetime.utcnow()}
    )
    db.commit()


def update_job_completed(db: Session, job_id: str, result: str, duration: float) -> None:
    db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).update(
        {"status": "completed", "result": result, "duration_sec": duration, "updated_at": datetime.utcnow()}
    )
    db.commit()


def update_job_failed(db: Session, job_id: str, error: str) -> None:
    db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).update(
        {"status": "failed", "error_message": error, "updated_at": datetime.utcnow()}
    )
    db.commit()


def get_job(db: Session, job_id: str) -> AnalysisJob | None:
    return db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()


def get_all_jobs(db: Session, limit: int = 50) -> list[AnalysisJob]:
    return (
        db.query(AnalysisJob)
        .order_by(AnalysisJob.created_at.desc())
        .limit(limit)
        .all()
    )
