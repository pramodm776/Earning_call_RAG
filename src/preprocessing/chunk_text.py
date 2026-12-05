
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


# 3. Document metadata
# Update these values when using another transcript.
DOCUMENT_METADATA = {
    "company": "Northstar Technologies Ltd. (Fictional)",
    "quarter": "Q2 FY2026 (Fictional)",
    "speaker": "Multiple speakers"
}


def split_into_chunks(words):
    """
    Divide words into smaller chunks
    with overlapping content.
    """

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


def process_document(file_path):

    print(f"\nProcessing: {file_path.name}")

    # Read extracted text
    text = file_path.read_text(encoding="utf-8")

    # Separate pages using markers from PDF extraction
    page_parts = re.split(
        r"--- PAGE (\d+) ---",
        text
    )

    all_chunks = []

    chunk_id = 0

    # Each page is processed separately to preserve page citations
    for index in range(1, len(page_parts), 2):

        page_number = int(page_parts[index])

        page_text = page_parts[index + 1]

        # Clean unnecessary whitespace
        page_text = re.sub(r"\s+", " ", page_text).strip()

        if not page_text:
            continue

        # Convert page text into words
        words = page_text.split()

        # Generate chunks
        chunks = split_into_chunks(words)

        for chunk in chunks:

            chunk_id += 1

            chunk_data = {
                "chunk_id": chunk_id,
                "source_file": file_path.name,
                "page_number": page_number,
                "company": DOCUMENT_METADATA["company"],
                "quarter": DOCUMENT_METADATA["quarter"],
                "speaker": DOCUMENT_METADATA["speaker"],
                "text": chunk
            }

            all_chunks.append(chunk_data)

    return all_chunks


def main():

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Find extracted TXT files, excluding previous chunk output
    txt_files = [
        file for file in PROCESSED_DIR.glob("*.txt")
        if file.name != "chunks.txt"
    ]

    if not txt_files:
        print("No extracted TXT files found!")
        print("Run extract_pdf.py first.")
        return

    all_chunks = []

    for file_path in txt_files:

        try:
            chunks = process_document(file_path)
            all_chunks.extend(chunks)

            print(f"Chunks generated: {len(chunks)}")

        except Exception as error:
            print(f"Error processing {file_path.name}: {error}")

    # Save chunks as JSON Lines
    output_file = PROCESSED_DIR / "chunks.jsonl"

    with output_file.open("w", encoding="utf-8") as file:

        for chunk in all_chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print("\n========== CHUNKING COMPLETE ==========")
    print("Total chunks:", len(all_chunks))
    print("Output file:", output_file)


if __name__ == "__main__":
    main()
