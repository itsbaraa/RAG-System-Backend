import os
from fastapi import FastAPI
from dotenv import load_dotenv
load_dotenv()

from .api.chat import router as chat_router

app = FastAPI(
    title="Real Estate RAG API",
    description="Haystack RAG Pipeline with Weaviate and Gemini.",
)

if not os.getenv("GOOGLE_API_KEY"):
    raise ValueError("GOOGLE_API_KEY not found. Please ensure it is set in your .env file.")

app.include_router(chat_router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Real Estate RAG API. Use /docs to test the /chat endpoint."}