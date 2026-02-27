import os
import time
from celery import Celery
from dotenv import load_dotenv
load_dotenv()

from crewai import Crew, Process
from agents import financial_analyst
from task import analyze_financial_document as analyze_task
from database import (
    SessionLocal,
    update_job_processing,
    update_job_completed,
    update_job_failed,
)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Celery app using Redis as broker and result backend
celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    # Windows note: Celery doesn't support prefork on Windows
    # Start worker with: celery -A worker worker --loglevel=info --pool=solo
    worker_max_tasks_per_child=50,
)


def run_crew_analysis(query: str, file_path: str) -> str:
    """Run the CrewAI crew and return the analysis result."""
    crew = Crew(
        agents=[financial_analyst],
        tasks=[analyze_task],
        process=Process.sequential,
        verbose=True,
    )
    result = crew.kickoff(inputs={"query": query, "file_path": file_path})
    return str(result)


@celery_app.task(bind=True, name="analyze_document_task", max_retries=2)
def analyze_document_task(self, job_id: str, query: str, file_path: str):
    """
    Celery background task — runs CrewAI analysis asynchronously.
    Updates the database at every stage: pending → processing → completed/failed.
    Retries up to 2 times on unexpected errors.
    """
    db = SessionLocal()
    start_time = time.time()

    try:
        # Mark job as processing in DB
        update_job_processing(db, job_id)

        # Run the AI crew
        result = run_crew_analysis(query=query, file_path=file_path)

        duration = round(time.time() - start_time, 2)
        update_job_completed(db, job_id, result=result, duration=duration)

        return {"job_id": job_id, "status": "completed", "duration_sec": duration}

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {str(exc)}"
        update_job_failed(db, job_id, error=error_msg)

        # Retry with delay: 30s first retry, 60s second retry
        raise self.retry(exc=exc, countdown=30 * (self.request.retries + 1))

    finally:
        # Clean up uploaded file after processing
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        db.close()