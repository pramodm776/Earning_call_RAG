
from pathlib import Path
import numpy as np
import faiss


# 1. Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"


def build_faiss_index(document_name):

    # Document-specific folder
    document_dir = EMBEDDINGS_DIR / document_name

    vectors_file = document_dir / "vectors.npy"
    index_file = document_dir / "faiss_index.bin"

    # Check vectors
    if not vectors_file.exists():
        raise FileNotFoundError(
            f"Vectors not found: {vectors_file}"
        )

    # Load embeddings
    vectors = np.load(vectors_file)

    print("Vectors loaded:", vectors.shape)

    if vectors.ndim != 2 or len(vectors) == 0:
        raise ValueError("Invalid or empty embeddings.")

    # Create FAISS index
    dimension = vectors.shape[1]
    index = faiss.IndexFlatIP(dimension)

    # Add vectors
    index.add(vectors)

    # Save index
    faiss.write_index(index, str(index_file))

    print("\n========== FAISS INDEX CREATED ==========")
    print("Document:", document_name)
    print("Total vectors:", index.ntotal)
    print("Vector dimensions:", dimension)
    print("Saved index:", index_file)

    return index_file


if __name__ == "__main__":
    build_faiss_index("chunks")
