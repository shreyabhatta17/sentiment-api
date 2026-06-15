from fastapi import FastAPI
from app.database import engine, Base
from app.routers import analyze, batches

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Sentiment Analysis API",
    description="Analyze text sentiment using DistilBERT",
    version="1.0.0"
)

# In-memory job store — stores background job results
# { job_id: { "status": "pending/done", "result": {...} } }
job_store = {}

app.include_router(analyze.router)
app.include_router(batches.router)


@app.get("/")
def root():
    return {"message": "Sentiment Analysis API is running!"}