
from pathlib import Path
from fastapi import UploadFile, HTTPException

PROJECT_ROOT = Path(__file__).resolve().parents[1]
UPLOAD_DIR = PROJECT_ROOT / "data" / "raw"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


async def save_uploaded_pdf(file: UploadFile):

    # Check file extension
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Save PDF
    file_path = UPLOAD_DIR / Path(file.filename).name

    content = await file.read()

    # Basic PDF signature check
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    file_path.write_bytes(content)

    return {
        "filename": file.filename,
        "saved_path": str(file_path),
        "message": "PDF uploaded successfully"
    }
