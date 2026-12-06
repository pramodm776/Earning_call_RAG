
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.generation.generate_answer import generate_answer

app = FastAPI(
    title="Earnings Call Analyzer",
    description="RAG-based earnings call question answering system",
    version="1.0.0"
)


class QuestionRequest(BaseModel):
    question: str


class AnswerResponse(BaseModel):
    question: str
    answer: str


@app.get("/")
def home():
    return {
        "message": "Earnings Call Analyzer API is running!"
    }


@app.post("/ask", response_model=AnswerResponse)
def ask_question(request: QuestionRequest):

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    try:
        answer = generate_answer(request.question)

        return AnswerResponse(
            question=request.question,
            answer=answer
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
