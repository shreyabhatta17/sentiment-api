from transformers import pipeline

# Load the model ONCE when the app starts — not per request
# First run will download ~250MB, after that it's cached
sentiment_pipeline = pipeline(
    "sentiment-analysis",
    model="distilbert-base-uncased-finetuned-sst-2-english"
)

def predict(text: str) -> dict:
    """
    Run text through the AI model.
    Returns sentiment (POSITIVE/NEGATIVE) and confidence score.
    """
    result = sentiment_pipeline(text)[0]

    return {
        "sentiment": result["label"],        # "POSITIVE" or "NEGATIVE"
        "confidence_score": result["score"]  # 0.0 to 1.0
    }
