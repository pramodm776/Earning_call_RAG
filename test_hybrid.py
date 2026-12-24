
from src.retrieval.hybrid_search import hybrid_search

question = "What was the Q2 operating margin?"

results = hybrid_search(question, k=5)

print("\n===== HYBRID SEARCH RESULTS =====")

for rank, result in enumerate(results, start=1):

    print(f"\nRank: {rank}")
    print("Document:", result["document_name"])
    print("Chunk ID:", result["chunk_id"])
    print("Page:", result["page_number"])
    print("RRF Score:", result["rrf_score"])
    print("Text:", result["text"][:300])
