from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
import uuid
from app.auth import get_current_user
from app.models import User

from app.database import get_db
from app.models import Batch, Analysis
from app.schemas import BatchSummaryResponse

router = APIRouter()


# ── GET /batches/{id}/summary ────────────────────────────
@router.get("/batches/{id}/summary", response_model=BatchSummaryResponse, status_code=200)
def get_batch_summary(id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Check batch exists
    batch = db.query(Batch).filter(Batch.id == id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    # Calculate stats using SQL aggregation
    stats = db.query(
        func.count(Analysis.id).label("total"),
        func.avg(Analysis.confidence_score).label("avg_confidence")
    ).filter(Analysis.batch_id == id).first()

    positive_count = db.query(Analysis).filter(
        Analysis.batch_id == id,
        Analysis.sentiment == "POSITIVE"
    ).count()

    negative_count = db.query(Analysis).filter(
        Analysis.batch_id == id,
        Analysis.sentiment == "NEGATIVE"
    ).count()

    return BatchSummaryResponse(
        batch_id=batch.id,
        label=batch.label,
        total=stats.total,
        positive_count=positive_count,
        negative_count=negative_count,
        average_confidence=round(stats.avg_confidence, 3),
        created_at=batch.created_at
    )