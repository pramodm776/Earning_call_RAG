
from pathlib import Path
import json
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from fastapi import UploadFile, File, Form
from backend.upload import save_uploaded_pdf
from src.ingestion.extract_pdf import process_pdf
from src.preprocessing.chunk_text import process_single_document

from src.generation.generate_answer import generate_answer
from embeddings.generate_embeddings import generate_embeddings
from embeddings.build_faiss_index import build_faiss_index


# Initialize FastAPI
app = FastAPI(
    title="Earnings Call Analyzer",
    description="RAG-based earnings call question answering system",
    version="1.0.0"
)


# Frontend directory
FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
EMBEDDINGS_DIR = Path(__file__).resolve().parents[1] / "embeddings"


# Request model
class QuestionRequest(BaseModel):
    question: str
    document_name: str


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

    # Validate question
    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    # Normalize optional filters
    company = request.company.strip() if request.company else None
    quarter = request.quarter.strip() if request.quarter else None

    company = company or None
    quarter = quarter or None

    try:
        # Search across multiple documents
        result = generate_answer(
            request.question,
            company=company,
            quarter=quarter
        )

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
async def upload_pdf(
    file: UploadFile = File(...),
    company: str = Form(...),
    quarter: str = Form(...)
):
    # Validate metadata
    company = company.strip()
    quarter = quarter.strip()

    if not company or not quarter:
        raise HTTPException(
            status_code=400,
            detail="Company and quarter are required."
        )

    # 1. Save uploaded PDF
    result = await save_uploaded_pdf(file)

    # 2. Extract PDF text
    processed_file = process_pdf(result["saved_path"])

    # 3. Prepare document metadata
    document_metadata = {
        "company": company,
        "quarter": quarter
    }

    # 4. Generate chunks with metadata
    chunk_result = process_single_document(
        processed_file,
        document_metadata=document_metadata
    )

    # 5. Generate embeddings
    embedding_result = generate_embeddings(
        chunk_result["chunks_file"]
    )

    # 6. Build FAISS index
    index_file = build_faiss_index(
        embedding_result["document_name"]
    )

    return {
        "message": "PDF uploaded and indexed successfully!",
        "filename": result["filename"],
        "company": company,
        "quarter": quarter,
        "total_chunks": chunk_result["total_chunks"],
        "total_vectors": embedding_result["total_vectors"],
        "faiss_index": index_file.name
    }



@app.get("/documents")
def get_documents():

    documents = []

    if not EMBEDDINGS_DIR.exists():
        return {
            "total_documents": 0,
            "documents": documents
        }

    # Find all document folders
    for folder in EMBEDDINGS_DIR.iterdir():

        if not folder.is_dir():
            continue

        index_file = folder / "faiss_index.bin"
        metadata_file = folder / "metadata.jsonl"

        # Include only fully indexed documents
        if not index_file.exists() or not metadata_file.exists():
            continue

        company = None
        quarter = None

        # Read metadata from the first chunk
        try:
            with metadata_file.open("r", encoding="utf-8") as file:
                first_line = file.readline()

                if first_line.strip():
                    metadata = json.loads(first_line)

                    company = metadata.get("company")
                    quarter = metadata.get("quarter")

        except (json.JSONDecodeError, OSError):
            continue

        documents.append({
            "document_name": folder.name,
            "display_name": folder.name.replace("_", " "),
            "company": company,
            "quarter": quarter
        })

    return {
        "total_documents": len(documents),
        "documents": documents
    }






# Serve CSS, JavaScript and other frontend assets
app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static"
)
