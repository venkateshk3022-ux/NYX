import pandas as pd
import numpy as np
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from ml_logic import analyze_reviews

# -----------------------------
# Logging Setup
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("api_activity.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("ReviewInsightsAPI")

# -----------------------------
# FastAPI App
# -----------------------------
app = FastAPI(title="Product Review Insights API")

# -----------------------------
# CORS Setup
# -----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows Next.js frontend to connect
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Global Variables
# -----------------------------
DATA_URL = "hf://datasets/hugginglearners/amazon-reviews-sentiment-analysis/amazon_reviews.csv"

df = None
API_CACHE = {}

# -----------------------------
# Response Model
# -----------------------------
class InsightResponse(BaseModel):
    top_aspects: list
    pros: list
    cons: list
    summary: str
    confidence: str

# -----------------------------
# Load Dataset at Startup
# -----------------------------
@app.on_event("startup")
def load_dataset():
    global df

    try:
        logger.info("Downloading dataset... please wait")
        # Using standard Pandas (Super stable, no 'datasets' library needed!)
        df = pd.read_csv(DATA_URL)

        if 'reviewText' in df.columns:
            df.rename(columns={'reviewText': 'review_text'}, inplace=True)

        # --- THE DEMO FLEX ---
        demo_ids = [
            "B0863TXGM3", # Sony WH-1000XM4 Headphones
            "B08N5WRWNW", # Apple MacBook Air M1
            "B09G9FPHY6", # Apple iPhone 13 Pro
            "B00006L9LC", # SanDisk SD Card
        ]

        if 'product_id' not in df.columns:
            np.random.seed(42) 
            df['product_id'] = np.random.choice(demo_ids, size=len(df))

        logger.info(f"Dataset loaded successfully. Total rows: {len(df)}")

    except Exception as e:
        logger.error(f"Dataset loading failed: {e}")
        raise RuntimeError("Failed to load dataset")

# -----------------------------
# Insights API Endpoint
# -----------------------------
@app.post("/insights/{product_id}", response_model=InsightResponse)
def get_insights(product_id: str):
    logger.info(f"Incoming request for Product ID: {product_id}")

    if product_id in API_CACHE:
        logger.info("Returning cached result")
        return API_CACHE[product_id]

    if df is None:
        raise HTTPException(status_code=500, detail="Dataset not loaded yet.")

    product_data = df[df['product_id'] == product_id]

    if product_data.empty:
        raise HTTPException(
            status_code=404,
            detail=f"Product {product_id} not found."
        )

    reviews = product_data['review_text'].dropna().tolist()

    if len(reviews) == 0:
        raise HTTPException(
            status_code=400,
            detail="No valid reviews available for this product"
        )

    top_aspects, pros, cons = analyze_reviews(reviews)

    summary_text = (
        f"Based on {len(reviews)} reviews, we extracted "
        f"{len(pros)} major pros and {len(cons)} major cons."
    )

    confidence_level = "high" if len(reviews) >= 5 else "low"

    final_response = {
        "top_aspects": top_aspects,
        "pros": pros,
        "cons": cons,
        "summary": summary_text,
        "confidence": confidence_level
    }

    API_CACHE[product_id] = final_response
    logger.info("Analysis completed successfully")

    return final_response

# -----------------------------
# Helper API: List Available Products
# -----------------------------
@app.get("/products")
def get_available_products():
    global df
    if df is None or 'product_id' not in df.columns:
        raise HTTPException(status_code=500, detail="Dataset not ready.")

    top_products = df['product_id'].value_counts().head(10)
    product_info = [{"product_id": pid, "total_reviews": int(count)} for pid, count in top_products.items()]

    return {"top_products": product_info}