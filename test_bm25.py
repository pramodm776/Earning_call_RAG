
from src.retrieval.bm25_search import bm25_search

question = "What was the Q2 operating margin?"

results = bm25_search(question, k=5)

for rank, result in enumerate(results, start=1):

    print(f"\nRank: {rank}")
    print("Document:", result["document_name"])
    print("Chunk ID:", result["chunk_id"])
    print("Page:", result["page_number"])
    print("BM25 Score:", result["bm25_score"])
    print("Text:", result["text"][:300])
