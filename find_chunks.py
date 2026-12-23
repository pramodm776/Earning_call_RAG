
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EMBEDDINGS_DIR = ROOT / "embeddings"
QUESTIONS_FILE = ROOT / "evaluation" / "questions.json"


def tokenize(text):
    stop_words = {
        "what", "was", "were", "the", "how", "much",
        "did", "is", "are", "and", "in", "of", "to",
        "for", "a", "an", "at", "on", "company"
    }

    words = set(re.findall(r"\b[a-zA-Z0-9]+\b", text.lower()))
    return words - stop_words


def load_chunks():
    chunks = []

    for file_path in EMBEDDINGS_DIR.glob("*/metadata.jsonl"):
        with file_path.open(encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue

                chunk = json.loads(line)
                chunk["document_name"] = file_path.parent.name
                chunks.append(chunk)

    return chunks


def find_matches(question, chunks):
    keywords = tokenize(question)
    matches = []

    for chunk in chunks:
        text = chunk.get("text", "")
        chunk_words = tokenize(text)

        score = len(keywords & chunk_words)

        if score > 0:
            matches.append({
                "score": score,
                "chunk_id": chunk.get("chunk_id"),
                "document_name": chunk["document_name"],
                "page_number": chunk.get("page_number"),
                "text": text
            })

    return sorted(
        matches,
        key=lambda item: item["score"],
        reverse=True
    )[:3]


def main():
    with QUESTIONS_FILE.open(encoding="utf-8") as file:
        questions = json.load(file)

    chunks = load_chunks()
    output = []

    print(f"Loaded {len(chunks)} chunks.")
    print(f"Searching {len(questions)} questions.")

    for item in questions:
        matches = find_matches(item["question"], chunks)

        print("\n" + "=" * 65)
        print(f"Question {item['id']}: {item['question']}")

        candidates = []

        for match in matches:
            print(
                f"\nDocument: {match['document_name']}"
                f"\nChunk ID: {match['chunk_id']}"
                f"\nPage: {match['page_number']}"
                f"\nKeyword score: {match['score']}"
                f"\nText: {match['text']}"
            )

            candidates.append({
                "document_name": match["document_name"],
                "chunk_id": match["chunk_id"],
                "page_number": match["page_number"],
                "keyword_score": match["score"]
            })

        output.append({
            "id": item["id"],
            "question": item["question"],
            "candidates": candidates,
            "relevant_chunks": []
        })

    output_file = ROOT / "evaluation" / "chunk_candidates.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(output, file, indent=2, ensure_ascii=False)

    print("\nCandidate results saved to:", output_file)


if __name__ == "__main__":
    main()
