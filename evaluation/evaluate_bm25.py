
import json
from pathlib import Path

from src.retrieval.bm25_search import bm25_search

PROJECT_ROOT = Path(__file__).resolve().parents[1]

with open(PROJECT_ROOT / "evaluation" / "ground_truth.json", "r", encoding="utf-8") as file:
    ground_truth = json.load(file)


def bm25_vector_search(question, k=5):
    results = bm25_search(question, k=k)

    return [
        (r["document_name"], r["chunk_id"])
        for r in results
    ]


hit_count = 0
recall_scores = []
reciprocal_ranks = []

for item in ground_truth:

    question = item["question"]

    relevant = {
        (chunk["document_name"], chunk["chunk_id"])
        for chunk in item["relevant_chunks"]
    }

    retrieved = bm25_vector_search(question, k=5)

    hits = set(retrieved) & relevant

    if hits:
        hit_count += 1

    recall_scores.append(
        len(hits) / len(relevant) if relevant else 0
    )

    reciprocal_rank = 0

    for rank, result in enumerate(retrieved, start=1):
        if result in relevant:
            reciprocal_rank = 1 / rank
            break

    reciprocal_ranks.append(reciprocal_rank)


total = len(ground_truth)

print("\n===== BM25 EVALUATION =====")
print(f"Questions: {total}")
print(f"Hit Rate@5: {hit_count / total * 100:.2f}%")
print(f"Recall@5: {sum(recall_scores) / total * 100:.2f}%")
print(f"MRR@5: {sum(reciprocal_ranks) / total:.4f}")
