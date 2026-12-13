
from pathlib import Path
import json
import faiss
import threading

from sentence_transformers import SentenceTransformer


# 1. Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"


# 2. Model configuration
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 5

# 3. Lazy-load embedding model
_model = None
_model_lock = threading.Lock()


def get_embedding_model():
    global _model

    if _model is None:
        with _model_lock:
            if _model is None:
                print("Loading embedding model...")
                _model = SentenceTransformer(
                    MODEL_NAME,
                    device="cpu"
                )
                print("Embedding model ready!")

    return _model


def search_transcript(
    question,
    company=None,
    quarter=None,
    document_name=None
):

    if not EMBEDDINGS_DIR.exists():
        raise FileNotFoundError(
            "Embeddings directory not found."
        )

    # 4. Load model only when a question is asked
    model = get_embedding_model()

    # 5. Convert question into embedding
    question_vector = model.encode(
        [question],
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    all_results = []

    if document_name:
        embeddings_root = EMBEDDINGS_DIR.resolve()
        target_dir = (
            embeddings_root / document_name
        ).resolve()

        if (
            target_dir.parent != embeddings_root
            or not target_dir.is_dir()
        ):
            return []

        candidate_dirs = [target_dir]

    else:
        candidate_dirs = list(
            EMBEDDINGS_DIR.iterdir()
        )

    # 6. Search candidate documents
    for document_dir in candidate_dirs:

        if not document_dir.is_dir():
            continue

        index_file = document_dir / "faiss_index.bin"
        metadata_file = document_dir / "metadata.jsonl"

        if (
            not index_file.exists()
            or not metadata_file.exists()
        ):
            continue

        index = faiss.read_index(
            str(index_file)
        )

        metadata = []

        with metadata_file.open(
            "r",
            encoding="utf-8"
        ) as file:

            for line in file:
                if line.strip():
                    metadata.append(
                        json.loads(line)
                    )

        # Validate index and metadata
        if index.ntotal != len(metadata):
            raise ValueError(
                f"Index and metadata mismatch: {document_dir.name}"
            )

        if index.ntotal == 0:
            continue

        # Search document vectors
        scores, indices = index.search(
            question_vector,
            index.ntotal
        )

        # 7. Apply company and quarter filters
        for score, idx in zip(
            scores[0],
            indices[0]
        ):

            if idx == -1:
                continue

            result = metadata[idx].copy()

            result_company = str(
                result.get("company", "")
            ).strip().casefold()

            result_quarter = str(
                result.get("quarter", "")
            ).strip().casefold()

            if (
                company
                and result_company != company.strip().casefold()
            ):
                continue

            if (
                quarter
                and result_quarter != quarter.strip().casefold()
            ):
                continue

            result["similarity_score"] = float(score)
            result["document_name"] = document_dir.name

            all_results.append(result)

    # 8. Sort by similarity
    all_results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    return all_results[:TOP_K]


if __name__ == "__main__":

    question = input(
        "\nAsk a financial question: "
    ).strip()

    company = input(
        "Enter company name (or press Enter for all): "
    ).strip() or None

    quarter = input(
        "Enter quarter (or press Enter for all): "
    ).strip() or None

    results = search_transcript(
        question,
        company=company,
        quarter=quarter
    )

    print("\n========== SEARCH RESULTS ==========")

    if not results:
        print("No matching results found.")

    for i, result in enumerate(
        results,
        start=1
    ):

        print(f"\nResult {i}")
        print("Document:", result["document_name"])
        print("Company:", result.get("company"))
        print("Quarter:", result.get("quarter"))
        print("Page:", result.get("page_number"))
        print(
            "Similarity:",
            round(result["similarity_score"], 4)
        )
        print("Text:", result["text"])
        print("-" * 60)
