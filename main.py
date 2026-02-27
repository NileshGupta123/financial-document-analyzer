import os
import uuid
import time

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from crewai import Crew, Process
from task import analyze_financial_document as analyze_task
from agents import financial_analyst
from database import (
    create_tables, get_db,
    create_job, update_job_processing, update_job_completed, update_job_failed,
    get_job, get_all_jobs,
)

app = FastAPI(
    title="Financial Document Analyzer",
    description="AI-powered financial PDF analysis using CrewAI agents.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    create_tables()
    os.makedirs("data", exist_ok=True)
    os.makedirs("outputs", exist_ok=True)

def run_crew(query: str, file_path: str) -> str:
    crew = Crew(
        agents=[financial_analyst],
        tasks=[analyze_task],
        process=Process.sequential,
        verbose=True,
    )
    result = crew.kickoff(inputs={"query": query, "file_path": file_path})
    return str(result)

def validate_and_save_file(file: UploadFile, file_path: str, content: bytes) -> None:
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    with open(file_path, "wb") as f:
        f.write(content)

def normalize_query(query: str) -> str:
    if not query or not query.strip():
        return "Analyze this financial document and provide key investment insights."
    return query.strip()

@app.get("/", tags=["Health"])
async def root():
    return {"message": "Financial Document Analyzer API is running", "status": "healthy", "version": "2.0.0"}

@app.post("/analyze", tags=["Analysis"])
async def analyze_document(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document and provide key investment insights."),
    db: Session = Depends(get_db),
):
    query = normalize_query(query)
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"
    job = create_job(db, job_id=file_id, query=query, file_name=file.filename)

    try:
        content = await file.read()
        validate_and_save_file(file, file_path, content)
        update_job_processing(db, file_id)

        start = time.time()
        result = run_crew(query=query, file_path=file_path)
        duration = round(time.time() - start, 2)

        update_job_completed(db, file_id, result=result, duration=duration)

        return {
            "status": "completed",
            "job_id": file_id,
            "query": query,
            "file_processed": file.filename,
            "duration_seconds": duration,
            "analysis": result,
        }

    except HTTPException:
        raise
    except Exception as e:
        update_job_failed(db, file_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass

@app.post("/analyze/async", tags=["Analysis"])
async def analyze_document_async(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document and provide key investment insights."),
    db: Session = Depends(get_db),
):
    try:
        from worker import analyze_document_task
    except ImportError:
        raise HTTPException(status_code=503, detail="Async queue not available. Ensure Redis is running.")

    query = normalize_query(query)
    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        content = await file.read()
        validate_and_save_file(file, file_path, content)
        create_job(db, job_id=file_id, query=query, file_name=file.filename)
        analyze_document_task.delay(job_id=file_id, query=query, file_path=file_path)

        return {
            "status": "queued",
            "job_id": file_id,
            "message": f"Job queued. Poll GET /jobs/{file_id} for status and result.",
        }

    except HTTPException:
        raise
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Failed to queue job: {str(e)}")

@app.get("/jobs/{job_id}", tags=["Jobs"])
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return {
        "job_id": job.job_id,
        "status": job.status,
        "query": job.query,
        "file_name": job.file_name,
        "analysis": job.result,
        "error": job.error_message,
        "duration_seconds": job.duration_sec,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }

@app.get("/jobs", tags=["Jobs"])
async def list_jobs(limit: int = 20, db: Session = Depends(get_db)):
    limit = min(limit, 100)
    jobs = get_all_jobs(db, limit=limit)
    return {
        "total": len(jobs),
        "jobs": [
            {
                "job_id": j.job_id,
                "status": j.status,
                "query": j.query[:80] + "..." if j.query and len(j.query) > 80 else j.query,
                "file_name": j.file_name,
                "duration_seconds": j.duration_sec,
                "created_at": j.created_at.isoformat() if j.created_at else None,
            }
            for j in jobs
        ],
    }

@app.delete("/jobs/{job_id}", tags=["Jobs"])
async def delete_job(job_id: str, db: Session = Depends(get_db)):
    from database import AnalysisJob
    job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    db.delete(job)
    db.commit()
    return {"message": f"Job '{job_id}' deleted successfully."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)