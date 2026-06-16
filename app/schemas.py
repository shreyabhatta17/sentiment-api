from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid


# ── Request Models (what comes IN) ──────────────────────

class AnalyzeRequest(BaseModel):
    text: str


class BatchAnalyzeRequest(BaseModel):
    label: Optional[str] = None
    texts: List[str]


# ── Response Models (what goes OUT) ─────────────────────

class AnalysisResponse(BaseModel):
    id: uuid.UUID
    sentiment: str
    confidence_score: float
    analyzed_at: datetime
    warning: Optional[str] = None

    class Config:
        from_attributes = True


class BatchResultItem(BaseModel):
    id: uuid.UUID
    sentiment: str
    confidence_score: float

    class Config:
        from_attributes = True


class BatchAnalyzeResponse(BaseModel):
    batch_id: uuid.UUID
    label: Optional[str] = None
    results: List[BatchResultItem]


class AnalysisListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    results: List[AnalysisResponse]


class BatchSummaryResponse(BaseModel):
    batch_id: uuid.UUID
    label: Optional[str] = None
    total: int
    positive_count: int
    negative_count: int
    average_confidence: float
    created_at: datetime

class DeleteResponse(BaseModel):
    message: str
    id: uuid.UUID
    deleted_at: datetime

class AsyncJobResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    message: str

class JobStatusResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    result: Optional[AnalysisResponse] = None

class RegisterRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    created_at: datetime

    class Config:
        from_attributes = True