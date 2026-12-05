
from pathlib import Path
import json
import numpy as np

from sentence_transformers import SentenceTransformer


# 1. Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"

CHUNKS_FILE = PROCESSED_DIR / "chunks.jsonl"


# 2. Select embedding model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def load_chunks():

    chunks = []

    with CHUNKS_FILE.open("r", encoding="utf-8") as file:

        for line in file:

            if line.strip():
                chunks.append(json.loads(line))

    return chunks


def generate_embeddings():

    # Create embeddings directory
    EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)

    # Check input file
    if not CHUNKS_FILE.exists():
        print("chunks.jsonl not found!")
        return

    # Load document chunks
    chunks = load_chunks()

    if not chunks:
        print("No chunks found!")
        return

    print("Total chunks:", len(chunks))

    # Load embedding model
    print("\nLoading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    # Extract text from chunks
    texts = [chunk["text"] for chunk in chunks]

    # Convert text into vectors
    print("\nGenerating embeddings...")

    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True
    )

    embeddings = np.asarray(embeddings, dtype=np.float32)

    # Save numerical vectors
    output_file = EMBEDDINGS_DIR / "vectors.npy"

    np.save(output_file, embeddings)

    # Save corresponding chunk metadata
    metadata_file = EMBEDDINGS_DIR / "metadata.jsonl"

    with metadata_file.open("w", encoding="utf-8") as file:

        for chunk in chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    # Display results
    print("\n========== EMBEDDINGS COMPLETE ==========")

    print("Total vectors:", len(embeddings))
    print("Vector dimensions:", embeddings.shape[1])

    print("Saved vectors:", output_file)
    print("Saved metadata:", metadata_file)


if __name__ == "__main__":
    generate_embeddings()
