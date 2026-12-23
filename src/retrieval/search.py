from collections import Counter
import json
import math
from pathlib import Path
import re
import threading

import faiss
from sentence_transformers import SentenceTransformer


# 1. Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"


# 2. Model configuration
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 5

_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "does",
    "for", "from", "had", "has", "have", "how", "in", "into", "is", "it",
    "its", "many", "much", "of", "on", "or", "say", "said", "that", "the",
    "their", "there", "these", "this", "to", "was", "were", "what", "which",
    "who", "with", "would",
}

# 3. Lazy-load embedding model
_model = None
_model_lock = threading.Lock()


def get_embedding_model():
    global _model

    if _model is None:
        with _model_lock:
            if _model is None:
                print("Loading embedding model...")
                _model = SentenceTransformer(
                    MODEL_NAME,
                    device="cpu"
                )
                print("Embedding model ready!")

    return _model


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    return [tok for tok in tokens if tok not in _STOP_WORDS]


def _normalize_fy(year_str: str) -> str:
    if len(year_str) == 2:
        return f"20{year_str}"
    return year_str


def _extract_query_scope(question: str, available_companies: set[str]):
    """Infer optional company and quarter filters from natural-language queries."""
    q_lower = question.lower()
    q_tokens = set(re.findall(r"[a-z0-9]+", q_lower))

    inferred_company = None
    best_match_len = 0

    for comp in available_companies:
        comp_cf = comp.strip().casefold()
        if not comp_cf or comp_cf == "not specified":
            continue

        # Match full company name or primary brand token (e.g. "northstar", "infosys")
        comp_words = [
            w for w in re.findall(r"[a-z0-9]+", comp_cf)
            if len(w) >= 4 and w not in {"ltd", "limited", "inc", "corp", "fictional", "technologies", "labs"}
        ]
        if comp_cf in q_lower or any(w in q_tokens for w in comp_words):
            if len(comp_cf) > best_match_len:
                inferred_company = comp_cf
                best_match_len = len(comp_cf)

    # Only infer quarter when an explicit Q1-Q4 token is present in the question
    quarter_match = re.search(r"\bq([1-4])\b", q_lower)
    inferred_q = f"q{quarter_match.group(1)}" if quarter_match else None

    fy_match = re.search(r"\bfy\s*'?(\d{2,4})\b", q_lower) if inferred_q else None
    inferred_fy = _normalize_fy(fy_match.group(1)) if fy_match else None

    return inferred_company, inferred_q, inferred_fy


def _matches_inferred_quarter(result_quarter: str, inferred_q: str | None, inferred_fy: str | None) -> bool:
    if not inferred_q:
        return True
    rq = (result_quarter or "").lower()
    if not re.search(rf"\b{re.escape(inferred_q)}\b", rq):
        return False
    if inferred_fy:
        short_fy = inferred_fy[-2:]
        if inferred_fy not in rq and f"fy{short_fy}" not in rq and f"fy'{short_fy}" not in rq:
            return False
    return True


def _compute_bm25_scores(query: str, documents: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    query_tokens = _tokenize(query)
    if not query_tokens or not documents:
        return [0.0] * len(documents)

    tokenized_docs = [_tokenize(doc) for doc in documents]
    doc_count = len(tokenized_docs)
    avgdl = sum(len(d) for d in tokenized_docs) / doc_count or 1.0

    df = Counter()
    for doc_tokens in tokenized_docs:
        df.update(set(doc_tokens))

    scores = []
    for doc_tokens in tokenized_docs:
        if not doc_tokens:
            scores.append(0.0)
            continue
        tf = Counter(doc_tokens)
        dl = len(doc_tokens)
        score = 0.0
        for term in query_tokens:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            term_df = df.get(term, 0)
            idf = math.log((doc_count - term_df + 0.5) / (term_df + 0.5) + 1.0)
            denom = freq + k1 * (1.0 - b + b * (dl / avgdl))
            score += idf * ((freq * (k1 + 1.0)) / denom)
        scores.append(score)

    return scores


def search_transcript(
    question,
    company=None,
    quarter=None,
    document_name=None
):

    if not EMBEDDINGS_DIR.exists():
        raise FileNotFoundError(
            "Embeddings directory not found."
        )

    # 4. Load model only when a question is asked
    model = get_embedding_model()

    # 5. Convert question into embedding
    question_vector = model.encode(
        [question],
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    if document_name:
        embeddings_root = EMBEDDINGS_DIR.resolve()
        target_dir = (
            embeddings_root / document_name
        ).resolve()

        if (
            target_dir.parent != embeddings_root
            or not target_dir.is_dir()
        ):
            return []

        candidate_dirs = [target_dir]

    else:
        candidate_dirs = list(
            EMBEDDINGS_DIR.iterdir()
        )

    # 6. Search candidate documents
    explicit_results = []
    available_companies = set()

    for document_dir in candidate_dirs:

        if not document_dir.is_dir():
            continue

        index_file = document_dir / "faiss_index.bin"
        metadata_file = document_dir / "metadata.jsonl"

        if (
            not index_file.exists()
            or not metadata_file.exists()
        ):
            continue

        index = faiss.read_index(
            str(index_file)
        )

        metadata = []

        with metadata_file.open(
            "r",
            encoding="utf-8"
        ) as file:

            for line in file:
                if line.strip():
                    metadata.append(
                        json.loads(line)
                    )

        # Validate index and metadata
        if index.ntotal != len(metadata):
            raise ValueError(
                f"Index and metadata mismatch: {document_dir.name}"
            )

        if index.ntotal == 0:
            continue

        # Search document vectors
        scores, indices = index.search(
            question_vector,
            index.ntotal
        )

        # 7. Apply explicit company and quarter filters
        for score, idx in zip(
            scores[0],
            indices[0]
        ):

            if idx == -1:
                continue

            result = metadata[idx].copy()
            raw_company = str(result.get("company", "")).strip()
            if raw_company:
                available_companies.add(raw_company)

            result_company = raw_company.casefold()
            result_quarter = str(
                result.get("quarter", "")
            ).strip().casefold()

            if (
                company
                and result_company != company.strip().casefold()
            ):
                continue

            if (
                quarter
                and result_quarter != quarter.strip().casefold()
            ):
                continue

            result["dense_score"] = float(score)
            result["document_name"] = document_dir.name

            explicit_results.append(result)

    if not explicit_results:
        return []

    # Apply inferred query scoping only when caller did not specify document/company/quarter
    scoped_results = explicit_results
    if not document_name and not company and not quarter:
        inferred_company, inferred_q, inferred_fy = _extract_query_scope(
            question,
            available_companies
        )

        if inferred_company or inferred_q:
            filtered = [
                r for r in explicit_results
                if (
                    not inferred_company
                    or str(r.get("company", "")).strip().casefold() == inferred_company
                )
                and _matches_inferred_quarter(
                    str(r.get("quarter", "")),
                    inferred_q,
                    inferred_fy
                )
            ]
            if filtered:
                scoped_results = filtered

    # 8. Hybrid ranking: dense cosine similarity + normalized BM25 lexical score
    bm25_scores = _compute_bm25_scores(
        question,
        [r.get("text", "") for r in scoped_results]
    )
    max_bm25 = max(bm25_scores) if bm25_scores else 0.0

    for result, bm25 in zip(scoped_results, bm25_scores):
        dense = result.pop("dense_score", 0.0)
        bm25_norm = (bm25 / max_bm25) if max_bm25 > 0.0 else 0.0
        result["similarity_score"] = (0.65 * dense) + (0.35 * bm25_norm)

    scoped_results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    return scoped_results[:TOP_K]


if __name__ == "__main__":

    question = input(
        "\nAsk a financial question: "
    ).strip()

    company = input(
        "Enter company name (or press Enter for all): "
    ).strip() or None

    quarter = input(
        "Enter quarter (or press Enter for all): "
    ).strip() or None

    results = search_transcript(
        question,
        company=company,
        quarter=quarter
    )

    print("\n========== SEARCH RESULTS ==========")

    if not results:
        print("No matching results found.")

    for i, result in enumerate(
        results,
        start=1
    ):

        print(f"\nResult {i}")
        print("Document:", result["document_name"])
        print("Company:", result.get("company"))
        print("Quarter:", result.get("quarter"))
        print("Page:", result.get("page_number"))
        print(
            "Similarity:",
            round(result["similarity_score"], 4)
        )
        print("Text:", result["text"])
        print("-" * 60)
