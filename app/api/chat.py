import traceback
from typing import List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..services.rag_pipeline import rag_pipeline

router = APIRouter()

class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    answer: str
    retrieved_context: List[str]

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        pipeline_input = {
            "text_embedder": {"text": request.question},
            "message_builder": {"question": request.question}
        }
        pipeline_result = rag_pipeline.run(pipeline_input)
        retrieved_docs = pipeline_result["message_builder"]["documents"]
        retrieved_context = [doc.content for doc in retrieved_docs]
        final_answer = pipeline_result["llm"]["replies"][0].text
        return ChatResponse(answer=final_answer, retrieved_context=retrieved_context)
    except Exception as e:
        print("--- DETAILED ERROR ---")
        traceback.print_exc()
        print("--------------------")
        error_message = f"An error occurred in the pipeline: {e}"
        raise HTTPException(status_code=500, detail=error_message)