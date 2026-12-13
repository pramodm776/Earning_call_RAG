
from pathlib import Path
import json
import re


# 1. Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


# 2. Chunking configuration
CHUNK_SIZE = 400
CHUNK_OVERLAP = 50

STEP_SIZE = CHUNK_SIZE - CHUNK_OVERLAP


# 3. Default metadata
# Do not assign another company's transcript to Northstar.
DEFAULT_METADATA = {
    "company": "Not specified",
    "quarter": "Not specified",
    "speaker": "Multiple speakers"
}


def split_into_chunks(words):

    chunks = []
    start = 0

    while start < len(words):

        end = start + CHUNK_SIZE

        chunk_words = words[start:end]

        chunks.append(" ".join(chunk_words))

        if end >= len(words):
            break

        start += STEP_SIZE

    return chunks


def process_document(file_path, document_metadata=None):

    file_path = Path(file_path)

    print(f"\nProcessing: {file_path.name}")

    # Read extracted text
    text = file_path.read_text(encoding="utf-8")

    # Separate pages
    page_parts = re.split(
        r"--- PAGE (\d+) ---",
        text
    )

    all_chunks = []

    chunk_id = 0

    # Use supplied metadata or safe defaults
    metadata = DEFAULT_METADATA.copy()

    if document_metadata:
        metadata.update(document_metadata)

    # Process each page separately
    for index in range(1, len(page_parts), 2):

        page_number = int(page_parts[index])

        page_text = page_parts[index + 1]

        page_text = re.sub(
            r"\s+",
            " ",
            page_text
        ).strip()

        if not page_text:
            continue

        words = page_text.split()

        chunks = split_into_chunks(words)

        for chunk in chunks:

            chunk_id += 1

            chunk_data = {
                "chunk_id": chunk_id,
                "source_file": file_path.name,
                "page_number": page_number,
                "company": metadata["company"],
                "quarter": metadata["quarter"],
                "speaker": metadata["speaker"],
                "text": chunk
            }
            if metadata.get("content_hash"):
                chunk_data["content_hash"] = metadata["content_hash"]

            all_chunks.append(chunk_data)

    return all_chunks


# 4. Process one uploaded document
def process_single_document(file_path, document_metadata=None):

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Generate chunks
    chunks = process_document(
        file_path,
        document_metadata
    )

    if not chunks:
        raise ValueError("No text chunks generated from this document.")

    # Create a separate JSONL file for this document
    file_path = Path(file_path)

    output_file = PROCESSED_DIR / f"{file_path.stem}_chunks.jsonl"

    with output_file.open("w", encoding="utf-8") as file:

        for chunk in chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    print("\nChunking successful!")
    print("Total chunks:", len(chunks))
    print("Saved:", output_file)

    return {
        "chunks_file": output_file,
        "total_chunks": len(chunks)
    }


# 5. Manual batch processing
def main():

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    txt_files = [
        file for file in PROCESSED_DIR.glob("*.txt")
        if file.name != "chunks.txt"
    ]

    if not txt_files:
        print("No extracted TXT files found!")
        return

    all_chunks = []

    for file_path in txt_files:

        try:
            chunks = process_document(file_path)

            all_chunks.extend(chunks)

            print("Chunks generated:", len(chunks))

        except Exception as error:
            print(f"Error processing {file_path.name}: {error}")

    output_file = PROCESSED_DIR / "chunks.jsonl"

    with output_file.open("w", encoding="utf-8") as file:

        for chunk in all_chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    print("\n========== CHUNKING COMPLETE ==========")
    print("Total chunks:", len(all_chunks))
    print("Output file:", output_file)


if __name__ == "__main__":
    main()
