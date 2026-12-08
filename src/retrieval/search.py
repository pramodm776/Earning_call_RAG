
from pathlib import Path
import json
import faiss

from sentence_transformers import SentenceTransformer


# 1. Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"

# 2. Model configuration
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 3

# 3. Load embedding model once
print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)
print("Embedding model ready!")


def search_transcript(question, document_name):

    # Find selected document folder
    document_dir = EMBEDDINGS_DIR / document_name

    index_file = document_dir / "faiss_index.bin"
    metadata_file = document_dir / "metadata.jsonl"

    # Check files
    if not index_file.exists():
        raise FileNotFoundError(
            f"FAISS index not found for: {document_name}"
        )

    if not metadata_file.exists():
        raise FileNotFoundError(
            f"Metadata not found for: {document_name}"
        )

    # Load FAISS index
    index = faiss.read_index(str(index_file))

    # Load metadata
    metadata = []

    with metadata_file.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                metadata.append(json.loads(line))

    # Validate index and metadata
    if index.ntotal != len(metadata):
        raise ValueError(
            "FAISS index and metadata count do not match."
        )

    if index.ntotal == 0:
        return []

    # Convert question into embedding
    question_vector = model.encode(
        [question],
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    # Search selected document
    scores, indices = index.search(
        question_vector,
        min(TOP_K, index.ntotal)
    )

    results = []

    for score, idx in zip(scores[0], indices[0]):

        if idx == -1:
            continue

        result = metadata[idx].copy()
        result["similarity_score"] = float(score)

        results.append(result)

    return results


if __name__ == "__main__":

    document_name = input(
        "\nEnter document name (example: chunks): "
    ).strip()

    question = input(
        "\nAsk a question about the earnings call: "
    )

    results = search_transcript(question, document_name)

    print("\n========== SEARCH RESULTS ==========")

    for i, result in enumerate(results, start=1):

        print(f"\nResult {i}")
        print("Company:", result["company"])
        print("Quarter:", result["quarter"])
        print("Page:", result["page_number"])
        print(
            "Similarity:",
            round(result["similarity_score"], 4)
        )
        print("Text:", result["text"])
        print("-" * 60)
