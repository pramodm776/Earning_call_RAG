
from pathlib import Path
import json
import faiss
from sentence_transformers import SentenceTransformer

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INDEX_FILE = PROJECT_ROOT / "embeddings" / "faiss_index.bin"
METADATA_FILE = PROJECT_ROOT / "embeddings" / "metadata.jsonl"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 3


def load_metadata():
    metadata = []

    with METADATA_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                metadata.append(json.loads(line))

    return metadata


def search_transcript(question):
    # Load FAISS index
    index = faiss.read_index(str(INDEX_FILE))

    # Load chunk metadata
    metadata = load_metadata()

    # Load embedding model
    model = SentenceTransformer(MODEL_NAME)

    # Convert question into embedding
    question_vector = model.encode(
        [question],
        normalize_embeddings=True
    )

    # Search for the top 3 similar chunks
    scores, indices = index.search(question_vector, TOP_K)

    results = []

    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:
            continue

        result = metadata[idx].copy()
        result["similarity_score"] = float(score)
        results.append(result)

    return results


if __name__ == "__main__":
    question = input("\nAsk a question about the earnings call: ")

    results = search_transcript(question)

    print("\n========== SEARCH RESULTS ==========")

    for i, result in enumerate(results, start=1):
        print(f"\nResult {i}")
        print("Company:", result["company"])
        print("Quarter:", result["quarter"])
        print("Page:", result["page_number"])
        print("Similarity:", round(result["similarity_score"], 4))
        print("Text:", result["text"])
        print("-" * 60)
