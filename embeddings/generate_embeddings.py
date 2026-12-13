
from pathlib import Path
import json
import threading

import numpy as np
from sentence_transformers import SentenceTransformer


# 1. Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"

# 2. Embedding model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# 3. Lazy-loaded model
_model = None
_model_lock = threading.Lock()


def get_embedding_model():
    """
    Load the embedding model only when required.
    Reuse the same model instance for future requests.
    """

    global _model

    if _model is None:
        with _model_lock:
            # Double-check after acquiring the lock
            if _model is None:
                print("\nLoading embedding model...")

                _model = SentenceTransformer(
                    MODEL_NAME,
                    device="cpu"
                )

                print("Embedding model loaded successfully.")

    return _model


def load_chunks(chunks_file):
    chunks = []

    with chunks_file.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    return chunks


def generate_embeddings(chunks_file):

    chunks_file = Path(chunks_file)

    # Check whether the chunks file exists
    if not chunks_file.exists():
        raise FileNotFoundError(
            f"Chunks file not found: {chunks_file}"
        )

    # Load chunks
    chunks = load_chunks(chunks_file)

    if not chunks:
        raise ValueError("No chunks found!")

    print("\nTotal chunks:", len(chunks))

    # Create a separate folder for this document
    document_name = chunks_file.stem

    if document_name.endswith("_chunks"):
        document_name = document_name[:-7]

    document_embeddings_dir = EMBEDDINGS_DIR / document_name
    document_embeddings_dir.mkdir(parents=True, exist_ok=True)

    # Load or reuse embedding model
    model = get_embedding_model()

    # Extract text from chunks
    texts = [chunk["text"] for chunk in chunks]

    # Generate embeddings
    print("\nGenerating embeddings...")

    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True
    )

    embeddings = np.asarray(embeddings, dtype=np.float32)

    # Save vectors
    vectors_file = document_embeddings_dir / "vectors.npy"
    np.save(vectors_file, embeddings)

    # Save metadata
    metadata_file = document_embeddings_dir / "metadata.jsonl"

    with metadata_file.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    print("\n========== EMBEDDINGS COMPLETE ==========")
    print("Document:", document_name)
    print("Total vectors:", len(embeddings))
    print("Vector dimensions:", embeddings.shape[1])
    print("Saved vectors:", vectors_file)
    print("Saved metadata:", metadata_file)

    return {
        "document_name": document_name,
        "vectors_file": vectors_file,
        "metadata_file": metadata_file,
        "total_vectors": len(embeddings)
    }


if __name__ == "__main__":

    sample_file = (
        PROJECT_ROOT / "data" / "processed" / "chunks.jsonl"
    )

    generate_embeddings(sample_file)
