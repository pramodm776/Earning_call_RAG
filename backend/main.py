
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from fastapi import UploadFile, File
from backend.upload import save_uploaded_pdf
from src.ingestion.extract_pdf import process_pdf
from src.preprocessing.chunk_text import process_single_document

from src.generation.generate_answer import generate_answer


# Initialize FastAPI
app = FastAPI(
    title="Earnings Call Analyzer",
    description="RAG-based earnings call question answering system",
    version="1.0.0"
)


# Frontend directory
FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


# Request model
class QuestionRequest(BaseModel):
    question: str


# Response model
class AnswerResponse(BaseModel):
    question: str
    answer: str
    sources: list[dict]


# Home route - serve frontend
@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


# Ask endpoint - RAG pipeline
@app.post("/ask", response_model=AnswerResponse)
def ask_question(request: QuestionRequest):

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    try:
        result = generate_answer(request.question)

        return AnswerResponse(
            question=request.question,
            answer=result["answer"],
            sources=result["sources"]
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )



# PDF Upload endpoint

# PDF Upload and Extraction endpoint

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):

    # Step 1: Save uploaded PDF
    result = await save_uploaded_pdf(file)

    # Step 2: Extract PDF text
    processed_file = process_pdf(result["saved_path"])

    # Step 3: Generate chunks
    chunk_result = process_single_document(processed_file)

    return {
        "message": "PDF uploaded, extracted and chunked successfully",
        "filename": result["filename"],
        "processed_file": processed_file.name,
        "chunks_file": chunk_result["chunks_file"].name,
        "total_chunks": chunk_result["total_chunks"]
    }





# Serve CSS, JavaScript and other frontend assets
app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static"
)
