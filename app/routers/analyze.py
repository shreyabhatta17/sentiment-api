from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from fastapi.responses import StreamingResponse
import csv
import io
from sqlalchemy.orm import Session
from datetime import date, datetime
from typing import Optional
import uuid
from app.auth import get_current_user
from app.models import User

from app.database import get_db
from app.models import Analysis, Batch
from app.schemas import (
    AnalyzeRequest, AnalysisResponse,
    BatchAnalyzeRequest, BatchAnalyzeResponse,
    BatchResultItem, AnalysisListResponse,
    DeleteResponse, AsyncJobResponse, JobStatusResponse
)
from app.ml.sentiment import predict

router = APIRouter()


# ── POST /analyze ────────────────────────────────────────
@router.post("/analyze", response_model=AnalysisResponse, status_code=201)
def analyze_text(request: AnalyzeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    result = predict(request.text)

    analysis = Analysis(
        input_text=request.text,
        sentiment=result["sentiment"],
        confidence_score=result["confidence_score"]
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    response = AnalysisResponse(
        id=analysis.id,
        sentiment=analysis.sentiment,
        confidence_score=analysis.confidence_score,
        analyzed_at=analysis.analyzed_at
    )

    if analysis.confidence_score < 0.60:
        response.warning = "Low confidence result"

    return response


# ── POST /analyze/batch ──────────────────────────────────
@router.post("/analyze/batch", response_model=BatchAnalyzeResponse, status_code=201)
def analyze_batch(request: BatchAnalyzeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if len(request.texts) > 50:
        raise HTTPException(
            status_code=422,
            detail="Batch size exceeds maximum of 50 texts"
        )

    for text in request.texts:
        if not text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")

    batch = Batch(label=request.label)
    db.add(batch)
    db.commit()
    db.refresh(batch)

    results = []
    for text in request.texts:
        result = predict(text)

        analysis = Analysis(
            input_text=text,
            sentiment=result["sentiment"],
            confidence_score=result["confidence_score"],
            batch_id=batch.id
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)

        results.append(BatchResultItem(
            id=analysis.id,
            sentiment=analysis.sentiment,
            confidence_score=analysis.confidence_score
        ))

    return BatchAnalyzeResponse(
        batch_id=batch.id,
        label=batch.label,
        results=results
    )


# ── GET /analyses/export ─────────────────────────────────
@router.get("/analyses/export")
def export_analyses(format: str = Query("csv"), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if format != "csv":
        raise HTTPException(status_code=400, detail="Only csv format is supported")

    analyses = db.query(Analysis).filter(Analysis.deleted_at == None).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "sentiment", "confidence_score", "analyzed_at", "batch_id"])

    for a in analyses:
        writer.writerow([
            str(a.id),
            a.sentiment,
            a.confidence_score,
            a.analyzed_at.isoformat(),
            str(a.batch_id) if a.batch_id else ""
        ])

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=analyses.csv"}
    )


# ── GET /analyses/export ─────────────────────────────────
@router.get("/analyses/export")
def export_analyses(format: str = Query("csv"), db: Session = Depends(get_db)):
    if format != "csv":
        raise HTTPException(status_code=400, detail="Only csv format is supported")

    analyses = db.query(Analysis).filter(Analysis.deleted_at == None).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "sentiment", "confidence_score", "analyzed_at", "batch_id"])

    for a in analyses:
        writer.writerow([
            str(a.id),
            a.sentiment,
            a.confidence_score,
            a.analyzed_at.isoformat(),
            str(a.batch_id) if a.batch_id else ""
        ])

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=analyses.csv"}
    )


# ── GET /analyses/{id} ───────────────────────────────────
@router.get("/analyses/{id}", response_model=AnalysisResponse, status_code=200)
def get_analysis(id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    analysis = db.query(Analysis).filter(
        Analysis.id == id,
        Analysis.deleted_at == None
    ).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    response = AnalysisResponse(
        id=analysis.id,
        sentiment=analysis.sentiment,
        confidence_score=analysis.confidence_score,
        analyzed_at=analysis.analyzed_at
    )

    if analysis.confidence_score < 0.60:
        response.warning = "Low confidence result"

    return response


# ── GET /analyses ────────────────────────────────────────
@router.get("/analyses", response_model=AnalysisListResponse, status_code=200)
def list_analyses(
    sentiment: Optional[str] = Query(None),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    min_confidence: Optional[float] = Query(None),
    limit: int = Query(20),
    offset: int = Query(0),
    db: Session = Depends(get_db),
     current_user: User = Depends(get_current_user)
):
    query = db.query(Analysis).filter(Analysis.deleted_at == None)

    if sentiment:
        query = query.filter(Analysis.sentiment == sentiment.upper())
    if from_date:
        query = query.filter(Analysis.analyzed_at >= datetime.combine(from_date, datetime.min.time()))
    if to_date:
        query = query.filter(Analysis.analyzed_at <= datetime.combine(to_date, datetime.max.time()))
    if min_confidence:
        query = query.filter(Analysis.confidence_score >= min_confidence)

    total = query.count()
    analyses = query.offset(offset).limit(limit).all()

    results = []
    for analysis in analyses:
        r = AnalysisResponse(
            id=analysis.id,
            sentiment=analysis.sentiment,
            confidence_score=analysis.confidence_score,
            analyzed_at=analysis.analyzed_at
        )
        if analysis.confidence_score < 0.60:
            r.warning = "Low confidence result"
        results.append(r)

    return AnalysisListResponse(
        total=total,
        limit=limit,
        offset=offset,
        results=results
    )


# ── DELETE /analyses/{id} ────────────────────────────────
@router.delete("/analyses/{id}", response_model=DeleteResponse, status_code=200)
def delete_analysis(id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    analysis = db.query(Analysis).filter(
        Analysis.id == id,
        Analysis.deleted_at == None
    ).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    analysis.deleted_at = datetime.utcnow()
    db.commit()
    db.refresh(analysis)

    return DeleteResponse(
        message="Analysis deleted successfully",
        id=analysis.id,
        deleted_at=analysis.deleted_at
    )


# ── POST /analyze/async ──────────────────────────────────
@router.post("/analyze/async", response_model=AsyncJobResponse, status_code=202)
def analyze_async(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    from app.main import job_store
    import uuid as uuid_lib

    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    job_id = uuid_lib.uuid4()
    job_id_str = str(job_id)
    text = request.text

    job_store[job_id_str] = {"status": "pending", "result": None}

    def run_analysis():
        print(f"[BG TASK] Starting job {job_id_str}")
        from app.database import SessionLocal
        background_db = SessionLocal()
        try:
            print(f"[BG TASK] Running predict for: {text}")
            result = predict(text)
            print(f"[BG TASK] Predict result: {result}")

            analysis = Analysis(
                input_text=text,
                sentiment=result["sentiment"],
                confidence_score=result["confidence_score"]
            )
            background_db.add(analysis)
            background_db.commit()
            background_db.refresh(analysis)

            job_store[job_id_str] = {
                "status": "done",
                "result": {
                    "id": analysis.id,
                    "sentiment": analysis.sentiment,
                    "confidence_score": analysis.confidence_score,
                    "analyzed_at": analysis.analyzed_at
                }
            }
            print(f"[BG TASK] Job {job_id_str} done!")

        except Exception as e:
            print(f"[BG TASK] ERROR: {e}")
            job_store[job_id_str] = {"status": "error", "result": None}
            background_db.rollback()
        finally:
            background_db.close()

    background_tasks.add_task(run_analysis)

    return AsyncJobResponse(
        job_id=job_id,
        status="pending",
        message="Job queued. Poll GET /jobs/{job_id} for result."
    )


# ── GET /jobs/{job_id} ───────────────────────────────────
@router.get("/jobs/{job_id}", response_model=JobStatusResponse, status_code=200)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)):
    from app.main import job_store

    job = job_store.get(str(job_id))

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job["status"] == "pending":
        return JobStatusResponse(
            job_id=job_id,
            status="pending"
        )

    result = job["result"]
    return JobStatusResponse(
        job_id=job_id,
        status="done",
        result=AnalysisResponse(
            id=result["id"],
            sentiment=result["sentiment"],
            confidence_score=result["confidence_score"],
            analyzed_at=result["analyzed_at"]
        )
    )