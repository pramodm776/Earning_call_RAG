import hashlib
import json
from pathlib import Path
from fastapi import UploadFile, HTTPException

PROJECT_ROOT = Path(__file__).resolve().parents[1]
UPLOAD_DIR = PROJECT_ROOT / "data" / "raw"
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _find_duplicate_index(
    content_hash: str,
    document_name: str,
    company: str | None = None,
    quarter: str | None = None,
) -> str | None:
    if not EMBEDDINGS_DIR.exists():
        return None

    target_doc = document_name.strip().casefold()
    target_company = company.strip().casefold() if company else ""
    target_quarter = quarter.strip().casefold() if quarter else ""

    for folder in EMBEDDINGS_DIR.iterdir():
        if not folder.is_dir():
            continue

        index_file = folder / "faiss_index.bin"
        metadata_file = folder / "metadata.jsonl"
        if not index_file.is_file() or not metadata_file.is_file():
            continue

        existing_company = ""
        existing_quarter = ""
        existing_source = ""
        existing_hash = ""

        try:
            with metadata_file.open("r", encoding="utf-8") as f:
                first_line = f.readline()
                if first_line.strip():
                    meta = json.loads(first_line)
                    existing_company = str(meta.get("company") or "").strip()
                    existing_quarter = str(meta.get("quarter") or "").strip()
                    existing_source = str(meta.get("source_file") or "").strip()
                    existing_hash = str(meta.get("content_hash") or "").strip()
        except (json.JSONDecodeError, OSError):
            continue

        if not existing_hash:
            candidates = [UPLOAD_DIR / f"{folder.name}.pdf"]
            if existing_source:
                candidates.append(UPLOAD_DIR / f"{Path(existing_source).stem}.pdf")
            for raw_pdf in candidates:
                if raw_pdf.is_file():
                    existing_hash = _sha256_bytes(raw_pdf.read_bytes())
                    break

        if existing_hash and existing_hash == content_hash:
            return (
                f"Duplicate PDF detected: this exact file is already indexed as "
                f"'{folder.name}' ({existing_company or 'Unknown'} - {existing_quarter or 'Unknown'})."
            )

        if folder.name.strip().casefold() == target_doc:
            return (
                f"A document named '{folder.name}' is already indexed. "
                "Please rename the file or remove the existing index first."
            )

        if (
            target_company
            and target_quarter
            and existing_company.casefold() == target_company
            and existing_quarter.casefold() == target_quarter
        ):
            return (
                f"A transcript for '{existing_company}' ({existing_quarter}) "
                f"is already indexed as '{folder.name}'."
            )

    return None


async def save_uploaded_pdf(
    file: UploadFile,
    company: str | None = None,
    quarter: str | None = None,
):
    # Check file extension
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    safe_filename = Path(file.filename).name
    content = await file.read()

    # Basic PDF signature check (allow leading whitespace/BOM within first 1KB)
    if b"%PDF-" not in content[:1024]:
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    content_hash = _sha256_bytes(content)
    document_name = Path(safe_filename).stem

    duplicate_reason = _find_duplicate_index(
        content_hash=content_hash,
        document_name=document_name,
        company=company,
        quarter=quarter,
    )
    if duplicate_reason:
        raise HTTPException(
            status_code=409,
            detail=duplicate_reason,
        )

    file_path = UPLOAD_DIR / safe_filename
    file_path.write_bytes(content)

    return {
        "filename": safe_filename,
        "saved_path": str(file_path),
        "content_hash": content_hash,
        "message": "PDF uploaded successfully"
    }
