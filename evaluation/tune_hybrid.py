
import json
from pathlib import Path

from src.retrieval.hybrid_search import hybrid_search

PROJECT_ROOT = Path(__file__).resolve().parents[1]

with open(
    PROJECT_ROOT / "evaluation" / "ground_truth.json",
    "r",
    encoding="utf-8"
) as file:
    ground_truth = json.load(file)


# Test 16 Vector-to-BM25 weight ratios
vector_weights = [
    0.25, 0.5, 0.75, 1.0,
    1.25, 1.5, 1.75, 2.0,
    2.25, 2.5, 2.75, 3.0,
    3.5, 4.0, 5.0, 6.0
]

bm25_weight = 1.0

results_table = []

for vector_weight in vector_weights:

    hit_count = 0
    recall_scores = []
    reciprocal_ranks = []

    for item in ground_truth:

        question = item["question"]

        relevant = {
            (chunk["document_name"], chunk["chunk_id"])
            for chunk in item["relevant_chunks"]
        }

        results = hybrid_search(
            question,
            k=5,
            vector_weight=vector_weight,
            bm25_weight=bm25_weight
        )

        retrieved = [
            (r["document_name"], r["chunk_id"])
            for r in results
        ]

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

    hit_rate = hit_count / total * 100
    recall = sum(recall_scores) / total * 100
    mrr = sum(reciprocal_ranks) / total

    results_table.append({
        "vector_weight": vector_weight,
        "bm25_weight": bm25_weight,
        "hit_rate": hit_rate,
        "recall": recall,
        "mrr": mrr
    })

    print(
        f"Vector={vector_weight:<5} "
        f"BM25={bm25_weight:<4} "
        f"Hit={hit_rate:.2f}% "
        f"Recall={recall:.2f}% "
        f"MRR={mrr:.4f}"
    )


# Sort by MRR, then Recall, then Hit Rate
results_table.sort(
    key=lambda x: (
        x["mrr"],
        x["recall"],
        x["hit_rate"]
    ),
    reverse=True
)

print("\n===== TOP 5 CONFIGURATIONS =====")

for result in results_table[:5]:
    print(result)

# Save all results
output_path = PROJECT_ROOT / "evaluation" / "hybrid_tuning_results.json"

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(results_table, file, indent=4)

print("\nAll results saved to:", output_path)
