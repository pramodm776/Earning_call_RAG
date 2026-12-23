
import json
from src.retrieval.search import search_transcript


# Load verified ground-truth dataset
with open("evaluation/ground_truth.json", "r", encoding="utf-8") as file:
    tests = json.load(file)


def vector_search(question, k=5):
    results = search_transcript(question)

    return [
        (r["document_name"], r["chunk_id"])
        for r in results[:k]
    ]


def evaluate_hit_rate(tests, k=5):
    hits = 0

    for test in tests:
        retrieved = vector_search(test["question"], k)

        relevant = {
            (item["document_name"], item["chunk_id"])
            for item in test["relevant_chunks"]
        }

        if relevant.intersection(retrieved):
            hits += 1

    return hits / len(tests) * 100 if tests else 0


def evaluate_recall(tests, k=5):
    total_recall = 0

    for test in tests:
        retrieved = set(vector_search(test["question"], k))

        relevant = {
            (item["document_name"], item["chunk_id"])
            for item in test["relevant_chunks"]
        }

        if relevant:
            total_recall += len(relevant.intersection(retrieved)) / len(relevant)

    return total_recall / len(tests) * 100 if tests else 0


def evaluate_mrr(tests, k=5):
    total_score = 0

    for test in tests:
        retrieved = vector_search(test["question"], k)

        relevant = {
            (item["document_name"], item["chunk_id"])
            for item in test["relevant_chunks"]
        }

        for rank, chunk in enumerate(retrieved, start=1):
            if chunk in relevant:
                total_score += 1 / rank
                break

    return total_score / len(tests) if tests else 0


print("\n===== RETRIEVAL EVALUATION =====")
print(f"Hit Rate@5: {evaluate_hit_rate(tests):.2f}%")
print(f"Recall@5:   {evaluate_recall(tests):.2f}%")
print(f"MRR@5:      {evaluate_mrr(tests):.4f}")


def show_ranking(tests, k=5):
    for test in tests:
        retrieved = vector_search(test["question"], k)

        relevant = {
            (item["document_name"], item["chunk_id"])
            for item in test["relevant_chunks"]
        }

        rank = next(
            (i for i, chunk in enumerate(retrieved, 1)
             if chunk in relevant),
            None
        )

        print(f"\nQuestion: {test['question']}")
        print(f"Relevant chunk rank: {rank}")
        print("Retrieved:", retrieved)


show_ranking(tests)


def inspect_retrieval(question, k=5):
    results = search_transcript(question)

    print("\nQUESTION:", question)
    print("=" * 80)

    for rank, result in enumerate(results[:k], start=1):
        print(f"\nRank: {rank}")
        print("Document:", result["document_name"])
        print("Chunk ID:", result["chunk_id"])
        print("Similarity:", result["similarity_score"])
        print("Text:", result["text"][:500])
        print("-" * 80)


inspect_retrieval("What was the Q2 operating margin?")

