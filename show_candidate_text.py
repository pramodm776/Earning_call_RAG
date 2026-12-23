import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CANDIDATES_FILE = ROOT / "evaluation" / "chunk_candidates.json"
EMBEDDINGS_DIR = ROOT / "embeddings"


def load_document_chunks(document_name: str, cache: dict) -> dict:
    """Load and cache chunks from embeddings/<document_name>/metadata.jsonl keyed by chunk_id."""
    if document_name in cache:
        return cache[document_name]

    metadata_path = EMBEDDINGS_DIR / document_name / "metadata.jsonl"
    chunks_by_id = {}

    if metadata_path.is_file():
        with metadata_path.open("r", encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                item = json.loads(line)
                chunks_by_id[item.get("chunk_id")] = item

    cache[document_name] = chunks_by_id
    return chunks_by_id


def main() -> None:
    if not CANDIDATES_FILE.is_file():
        raise FileNotFoundError(f"Candidates file not found: {CANDIDATES_FILE}")

    with CANDIDATES_FILE.open("r", encoding="utf-8") as file:
        questions = json.load(file)

    document_cache = {}
    print(f"Loaded {len(questions)} questions from {CANDIDATES_FILE}.")

    for entry in questions:
        question_id = entry.get("id")
        question_text = entry.get("question", "")
        candidates = entry.get("candidates", [])

        print("\n" + "=" * 80)
        print(f"QUESTION {question_id}: {question_text}")
        print("=" * 80)

        if not candidates:
            print("No candidate chunks found for this question.")
            continue

        seen_chunks = set()

        for candidate in candidates:
            document_name = candidate.get("document_name")
            chunk_id = candidate.get("chunk_id")
            key = (document_name, chunk_id)

            if key in seen_chunks:
                continue
            seen_chunks.add(key)

            chunks_by_id = load_document_chunks(document_name, document_cache)
            chunk = chunks_by_id.get(chunk_id)

            if chunk is None:
                print(
                    f"\n[Missing chunk] Document: {document_name} | "
                    f"Chunk ID: {chunk_id} | Page: {candidate.get('page_number')}"
                )
                print("-" * 80)
                continue

            page_number = chunk.get("page_number", candidate.get("page_number"))
            full_text = chunk.get("text", "")

            print(f"\nDocument: {document_name}")
            print(f"Chunk ID: {chunk_id}")
            print(f"Page: {page_number}")
            print("Text:")
            print(full_text)
            print("-" * 80)


if __name__ == "__main__":
    main()
