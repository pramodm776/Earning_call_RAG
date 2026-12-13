
from pathlib import Path
import numpy as np
import faiss


# 1. Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"


def build_faiss_index(document_name):

    # 2. Document-specific folder
    document_dir = EMBEDDINGS_DIR / document_name

    vectors_file = document_dir / "vectors.npy"
    index_file = document_dir / "faiss_index.bin"

    # 3. Validate document directory
    if not document_dir.is_dir():
        raise FileNotFoundError(
            f"Document directory not found: {document_dir}"
        )

    if not vectors_file.exists():
        raise FileNotFoundError(
            f"Vectors not found: {vectors_file}"
        )

    # 4. Load embeddings
    vectors = np.load(
        vectors_file,
        allow_pickle=False
    )

    print("Vectors loaded:", vectors.shape)

    if vectors.ndim != 2 or vectors.shape[0] == 0:
        raise ValueError(
            "Invalid or empty embeddings."
        )

    if not np.isfinite(vectors).all():
        raise ValueError(
            "Embeddings contain NaN or infinite values."
        )

    vectors = np.ascontiguousarray(
        vectors,
        dtype=np.float32
    )

    # 5. Create FAISS index
    dimension = vectors.shape[1]

    index = faiss.IndexFlatIP(dimension)

    # 6. Add vectors
    index.add(vectors)

    # 7. Save index
    faiss.write_index(
        index,
        str(index_file)
    )

    print("\n========== FAISS INDEX CREATED ==========")
    print("Document:", document_name)
    print("Total vectors:", index.ntotal)
    print("Vector dimensions:", dimension)
    print("Saved index:", index_file)

    return index_file


if __name__ == "__main__":

    build_faiss_index("chunks")
