# Sentiment Analysis API

A production-style REST API that analyzes text sentiment using DistilBERT AI model.

## Stack
- FastAPI
- PostgreSQL
- SQLAlchemy
- HuggingFace Transformers
- Alembic

## Setup

1. Clone the repo
2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate
```
3. Install dependencies
```bash
pip install -r requirements.txt
```
4. Create `.env` file

DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/sentiment_db

5. Run migrations
```bash
alembic upgrade head
```
6. Start server
```bash
uvicorn app.main:app --reload
```
7. Open docs

http://localhost:8000/docs

## Endpoints
- `POST /analyze` — analyze single text
- `POST /analyze/batch` — analyze multiple texts
- `GET /analyses` — list all results with filters
- `GET /analyses/{id}` — get single result
- `GET /analyses/export` — download CSV
- `DELETE /analyses/{id}` — soft delete
- `GET /batches/{id}/summary` — batch stats
- `POST /analyze/async` — background job
- `GET /jobs/{job_id}` — check job status