
from pathlib import Path
import numpy as np
import faiss

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"

VECTORS_FILE = EMBEDDINGS_DIR / "vectors.npy"
INDEX_FILE = EMBEDDINGS_DIR / "faiss_index.bin"


def build_index():
    if not VECTORS_FILE.exists():
        print("vectors.npy not found! Generate embeddings first.")
        return

    # Load saved embeddings
    vectors = np.load(VECTORS_FILE)

    print("Vectors loaded:", vectors.shape)

    # Create FAISS index
    dimension = vectors.shape[1]
    index = faiss.IndexFlatIP(dimension)

    # Add vectors to index
    index.add(vectors)

    # Save index
    faiss.write_index(index, str(INDEX_FILE))

    print("\n========== FAISS INDEX CREATED ==========")
    print("Total vectors:", index.ntotal)
    print("Vector dimensions:", dimension)
    print("Saved index:", INDEX_FILE)


if __name__ == "__main__":
    build_index()
