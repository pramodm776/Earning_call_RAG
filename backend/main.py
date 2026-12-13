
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
PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"


# Request model
class QuestionRequest(BaseModel):
    question: str
    company: str | None = None
    quarter: str | None = None
    document_name: str | None = None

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

    company = request.company.strip() if request.company else None
    quarter = request.quarter.strip() if request.quarter else None
    document_name = request.document_name.strip() if request.document_name else None

    try:
        result = generate_answer(
            request.question,
            company=company,
            quarter=quarter,
            document_name=document_name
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

    # 1. Validate & save uploaded PDF (includes duplicate detection)
    result = await save_uploaded_pdf(
        file,
        company=company,
        quarter=quarter
    )

    saved_path = Path(result["saved_path"])

    try:
        # 2. Extract PDF text
        processed_file = process_pdf(saved_path)

        # 3. Prepare document metadata
        document_metadata = {
            "company": company,
            "quarter": quarter,
            "content_hash": result["content_hash"]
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
    except HTTPException:
        saved_path.unlink(missing_ok=True)
        raise
    except ValueError as error:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
    except Exception as error:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process PDF: {error}"
        )

    return {
        "message": "PDF uploaded and indexed successfully!",
        "filename": result["filename"],
        "document_name": embedding_result["document_name"],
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
        source_file = None
        total_chunks = 0
        pages = set()

        # Read metadata from chunks
        try:
            with metadata_file.open("r", encoding="utf-8") as file:
                for line in file:
                    if not line.strip():
                        continue
                    total_chunks += 1
                    metadata = json.loads(line)
                    if total_chunks == 1:
                        company = metadata.get("company")
                        quarter = metadata.get("quarter")
                        source_file = metadata.get("source_file")
                    if metadata.get("page_number") is not None:
                        pages.add(metadata.get("page_number"))

        except (json.JSONDecodeError, OSError):
            continue

        documents.append({
            "document_name": folder.name,
            "display_name": folder.name.replace("_", " "),
            "company": company,
            "quarter": quarter,
            "source_file": source_file,
            "total_chunks": total_chunks,
            "total_pages": len(pages)
        })

    return {
        "total_documents": len(documents),
        "documents": documents
    }


@app.get("/transcript/{document_name}")
def get_transcript(document_name: str):

    embeddings_root = EMBEDDINGS_DIR.resolve()
    document_dir = (embeddings_root / document_name).resolve()

    if document_dir.parent != embeddings_root or not document_dir.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    metadata_file = document_dir / "metadata.jsonl"

    if not metadata_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Document metadata not found"
        )

    chunks = []
    try:
        with metadata_file.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    chunks.append(json.loads(line))
    except (json.JSONDecodeError, OSError) as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read document metadata: {error}"
        )

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="Document contains no indexed chunks"
        )

    first_chunk = chunks[0]
    company = first_chunk.get("company")
    quarter = first_chunk.get("quarter")
    source_file = first_chunk.get("source_file")

    pages = {
        chunk.get("page_number")
        for chunk in chunks
        if chunk.get("page_number") is not None
    }

    transcript_text = ""

    if source_file:
        processed_root = PROCESSED_DIR.resolve()
        processed_path = (processed_root / Path(source_file).name).resolve()
        if processed_path.parent == processed_root and processed_path.is_file():
            transcript_text = processed_path.read_text(encoding="utf-8")

    if not transcript_text:
        transcript_text = "\n\n".join(
            f"--- PAGE {chunk.get('page_number', '?')} ---\n{chunk.get('text', '')}"
            for chunk in chunks
        )

    return {
        "document_name": document_dir.name,
        "display_name": document_dir.name.replace("_", " "),
        "company": company,
        "quarter": quarter,
        "source_file": source_file,
        "total_chunks": len(chunks),
        "total_pages": len(pages),
        "transcript_text": transcript_text
    }






# Serve CSS, JavaScript and other frontend assets
app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static"
)
