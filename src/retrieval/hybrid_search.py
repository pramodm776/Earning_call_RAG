
from src.retrieval.search import search_transcript
from src.retrieval.bm25_search import bm25_search


def hybrid_search(
    question,
    k=5,
    vector_weight=1.0,
    bm25_weight=1.0,
    rrf_k=60
):
    # Get results from both retrieval methods
    vector_results = search_transcript(question)
    bm25_results = bm25_search(question, k=10)

    # Store combined RRF scores
    fused_scores = {}
    documents = {}

    def add_results(results, weight):

        for rank, doc in enumerate(results, start=1):

            key = (
                doc["document_name"],
                doc["chunk_id"]
            )

            score = weight / (rrf_k + rank)

            fused_scores[key] = (
                fused_scores.get(key, 0) + score
            )

            documents[key] = doc

    # Combine rankings
    add_results(vector_results, vector_weight)
    add_results(bm25_results, bm25_weight)

    # Sort by combined RRF score
    ranked_keys = sorted(
        fused_scores,
        key=lambda key: fused_scores[key],
        reverse=True
    )

    final_results = []

    for key in ranked_keys[:k]:

        result = documents[key].copy()
        result["rrf_score"] = fused_scores[key]

        final_results.append(result)

    return final_results
