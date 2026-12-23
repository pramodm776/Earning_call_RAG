
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"

# Cached BM25 index
_bm25 = None
_documents = []


# Tokenize text into searchable words
def tokenize(text):
    return re.findall(r"\b[a-z0-9]+\b", text.lower())


# Load all transcript chunks
def load_bm25_index():
    global _bm25, _documents

    if _bm25 is not None:
        return

    documents = []

    for metadata_file in EMBEDDINGS_DIR.glob("*/metadata.jsonl"):

        document_name = metadata_file.parent.name

        with open(metadata_file, "r", encoding="utf-8") as file:

            for line in file:
                item = json.loads(line)

                text = item.get("text", "")

                if not text.strip():
                    continue

                documents.append({
                    "chunk_id": item["chunk_id"],
                    "document_name": document_name,
                    "page_number": item.get("page_number"),
                    "company": item.get("company"),
                    "quarter": item.get("quarter"),
                    "text": text
                })

    if not documents:
        raise ValueError("No transcript chunks found.")

    tokenized_corpus = [
        tokenize(doc["text"]) for doc in documents
    ]

    _bm25 = BM25Okapi(tokenized_corpus)
    _documents = documents

    print(f"BM25 index loaded: {len(documents)} chunks")


# Search transcripts using BM25
def bm25_search(
    question,
    k=5,
    company=None,
    quarter=None,
    document_name=None
):

    load_bm25_index()

    query_tokens = tokenize(question)

    if not query_tokens:
        return []

    scores = _bm25.get_scores(query_tokens)

    results = []

    for index, score in enumerate(scores):

        doc = _documents[index]

        if company and doc["company"] != company:
            continue

        if quarter and doc["quarter"] != quarter:
            continue

        if document_name and doc["document_name"] != document_name:
            continue

        results.append({
            **doc,
            "bm25_score": float(score)
        })

    results.sort(
        key=lambda item: item["bm25_score"],
        reverse=True
    )

    return results[:k]
