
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

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    if not request.document_name.strip():
        raise HTTPException(
            status_code=400,
            detail="Please select a document"
        )

    # Validate selected document
    document_dir = EMBEDDINGS_DIR / request.document_name

    if (
        not document_dir.is_dir()
        or not (document_dir / "faiss_index.bin").is_file()
        or not (document_dir / "metadata.jsonl").is_file()
    ):
        raise HTTPException(
            status_code=404,
            detail="Selected document is not available or indexed"
        )

    try:
        result = generate_answer(
            request.question,
            request.document_name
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
async def upload_pdf(file: UploadFile = File(...)):

    # Step 1: Save uploaded PDF
    result = await save_uploaded_pdf(file)

    # Step 2: Extract PDF text
    processed_file = process_pdf(result["saved_path"])

    # Step 3: Generate chunks
    chunk_result = process_single_document(processed_file)

    # Step 4: Generate embeddings
    embedding_result = generate_embeddings(
        chunk_result["chunks_file"]
    )

    # Step 5: Build FAISS index
    index_file = build_faiss_index(
        embedding_result["document_name"]
    )

    return {
        "message": "PDF uploaded and indexed successfully!",
        "filename": result["filename"],
        "processed_file": processed_file.name,
        "total_chunks": chunk_result["total_chunks"],
        "total_vectors": embedding_result["total_vectors"],
        "faiss_index": index_file.name
    }



@app.get("/documents")
def get_documents():

    documents = []

    if not EMBEDDINGS_DIR.exists():
        return {"documents": documents}

    # Find all document folders
    for folder in EMBEDDINGS_DIR.iterdir():

        if not folder.is_dir():
            continue

        index_file = folder / "faiss_index.bin"
        metadata_file = folder / "metadata.jsonl"

        # Include only fully indexed documents
        if index_file.exists() and metadata_file.exists():

            documents.append({
                "document_name": folder.name,
                "display_name": folder.name.replace("_", " ")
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
