# EarningsIQ — AI-Powered Earnings Call Analyzer (RAG)

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![FAISS](https://img.shields.io/badge/FAISS-Vector%20Search-0467DF)
![Sentence%20Transformers](https://img.shields.io/badge/Sentence%20Transformers-all--MiniLM--L6--v2-FF6F00)
![Gemini](https://img.shields.io/badge/Google%20GenAI-gemini--3.8--flash-4285F4?logo=googlegemini&logoColor=white)

**EarningsIQ** is an end-to-end Retrieval-Augmented Generation (RAG) web application for ingesting quarterly earnings call PDF transcripts, indexing semantic embeddings in per-document FAISS vector stores, and answering financial questions with verifiable source and page citations.

Demo link :- http://13.233.120.218/

---

## Table of Contents

1. [Project Introduction](#1-project-introduction)
2. [Key Features](#2-key-features)
3. [Technical Architecture](#3-technical-architecture)
4. [Technology Stack](#4-technology-stack)
5. [RAG Implementation Details](#5-rag-implementation-details)
6. [Project Structure](#6-project-structure)
7. [Installation and Setup](#7-installation-and-setup)
8. [API Documentation](#8-api-documentation)
9. [Screenshots](#9-screenshots)
10. [Challenges and Engineering Decisions](#10-challenges-and-engineering-decisions)
11. [Future Improvements](#11-future-improvements)
12. [Interview Preparation Notes](#12-interview-preparation-notes)

---

## 1. Project Introduction

### What EarningsIQ Does
EarningsIQ provides a modular ingestion-to-generation pipeline paired with a multi-panel web workspace. Users upload earnings call transcript PDFs tagged with company and financial quarter metadata, inspect the extracted page-by-page transcript and index statistics, and query either a single document or across filtered company/quarter transcripts using natural language.

### Problem Statement
Quarterly earnings call transcripts typically span dozens of pages of prepared remarks and analyst Q&A. Manually locating revenue figures, margin drivers, management guidance, or risk disclosures across multiple companies and quarters is slow and error-prone. Standard general-purpose LLM chat interfaces suffer from two critical drawbacks for financial analysis:
1. **Context Limits and Missing Private/Recent Data:** Models do not reliably hold exact figures from newly released or proprietary transcripts.
2. **Hallucination Risk:** Unconstrained generation can fabricate financial numbers or conflate metrics across different companies and reporting periods.

### How RAG Solves This
Retrieval-Augmented Generation separates knowledge storage from language reasoning:
- Transcripts are parsed page by page, split into overlapping chunks with explicit metadata (`company`, `quarter`, `page_number`, `source_file`), and indexed locally in FAISS.
- At query time, only the top-k semantically relevant transcript passages (`TOP_K = 5`) are retrieved and injected into a strict grounding prompt for Gemini.
- Every answer is constrained to retrieved transcript evidence and returned alongside the underlying source chunks, similarity scores, and page numbers.

---

## 2. Key Features

- [x] **PDF Upload & Duplicate Prevention:** Supports drag-and-drop or file selection via `/upload`, validates PDF signatures (`%PDF-`), computes SHA-256 file hashes, and blocks duplicate uploads by exact file content hash, document name, or `(company, quarter)` pair (`409 Conflict`).
- [x] **Automatic Page-Aware Text Extraction:** Extracts text per page using `pypdf` with `--- PAGE N ---` markers (`src/ingestion/extract_pdf.py`) and rolls back raw files if extraction fails.
- [x] **Structured Document Metadata:** Attaches `company`, `quarter`, `speaker`, `source_file`, `page_number`, `chunk_id`, and `content_hash` to every indexed chunk.
- [x] **Overlapping Word-Window Chunking:** Splits each page into `400`-word chunks with a `50`-word overlap (`STEP_SIZE = 350`) to preserve cross-boundary context while maintaining accurate page citations.
- [x] **Dense Semantic Embeddings:** Encodes text chunks and user queries using `sentence-transformers/all-MiniLM-L6-v2` with L2 normalization (`normalize_embeddings=True`).
- [x] **Per-Document FAISS Vector Stores:** Persists each transcript in its own `embeddings/<document_name>/` folder containing `faiss_index.bin`, `vectors.npy`, and `metadata.jsonl`.
- [x] **Scoped & Cross-Document Retrieval:** Supports searching a single selected document (`document_name`) or querying across multiple documents filtered by `company` and/or `quarter`.
- [x] **Context-Grounded Gemini Generation:** Uses `google-genai` (`gemini-3.8-flash`) with a 7-rule anti-hallucination prompt and exponential backoff retries on `503` server errors.
- [x] **Source Citations & Inspection:** Returns retrieved chunks with similarity scores, company, quarter, source file, and page number in expandable Copilot source cards.
- [x] **Financial Workspace UI:** Multi-section light-themed interface featuring a searchable transcript tree, Transcript Viewer, Earning Questions prompt composer with saved templates, Upload & Ingestion card, Document Statistics panel, Document Library table, and Earnings Copilot with markdown table rendering.

---

## 3. Technical Architecture

EarningsIQ separates offline/upload-time **Indexing** from online **Query & Generation**:

```mermaid
flowchart TD
    subgraph Ingestion ["Document Upload & Indexing Pipeline (POST /upload)"]
        A["PDF Upload (backend/upload.py)"] -->|"SHA-256 & Metadata Deduplication"| B["Raw PDF Storage (data/raw/)"]
        B --> C["Text Extraction (src/ingestion/extract_pdf.py)"]
        C -->|"Page Markers: --- PAGE N ---"| D["Text Chunking (src/preprocessing/chunk_text.py)"]
        D -->|"400 words, 50 overlap"| E["Embedding Generation (embeddings/generate_embeddings.py)"]
        E -->|"all-MiniLM-L6-v2, L2 Normalized"| F["FAISS Index Builder (embeddings/build_faiss_index.py)"]
        F --> G[("FAISS Vector Store & Metadata\nembeddings/<doc>/faiss_index.bin\nembeddings/<doc>/metadata.jsonl")]
    end

    subgraph Query ["RAG Query & Answer Synthesis (POST /ask)"]
        H["User Question + Filters\n(document_name / company / quarter)"] --> I["Query Embedding\n(all-MiniLM-L6-v2)"]
        I --> J["Similarity Search (src/retrieval/search.py)"]
        G -->|"IndexFlatIP Search"| J
        J -->|"Metadata Filter + Top-K = 5"| K["Retrieved Context Chunks"]
        K --> L["Grounded Prompt Builder\n(src/generation/generate_answer.py)"]
        L -->|"gemini-3.8-flash + Retry Logic"| M["Gemini LLM"]
        M --> N["Answer + Source Citations\n(Company, Quarter, Page, Similarity)"]
    end
```

---

## 4. Technology Stack

| Layer | Technology | Purpose in EarningsIQ |
| :--- | :--- | :--- |
| **Language** | Python | Core backend, ingestion, preprocessing, retrieval, and generation pipelines |
| **Web Framework** | FastAPI | REST API server (`/upload`, `/ask`, `/documents`, `/transcript/{document_name}`), request validation, and static file serving |
| **ASGI Server** | Uvicorn | Local ASGI server hosting the FastAPI application |
| **Data Validation** | Pydantic + `python-multipart` | Request/response schemas (`QuestionRequest`, `AnswerResponse`) and multipart PDF form uploads |
| **PDF Parsing** | PyPDF (`pypdf`) | Extracts per-page text from uploaded earnings call PDFs |
| **Embeddings** | Sentence Transformers (`all-MiniLM-L6-v2`) | Generates 384-dimensional normalized dense vector representations for chunks and queries |
| **Vector Database** | FAISS (`faiss-cpu`) | Stores and searches normalized embedding vectors using `IndexFlatIP` (cosine similarity) |
| **Numerical Computing** | NumPy | Stores float32 embedding matrices (`vectors.npy`) |
| **LLM Integration** | Google GenAI SDK (`google-genai`) | Calls `gemini-3.8-flash` for context-grounded financial question answering |
| **Configuration** | `python-dotenv` | Loads `GEMINI_API_KEY` from the local `.env` file |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | Multi-panel workspace UI with dynamic filtering, transcript reader, markdown table renderer, and Copilot chat |

---

## 5. RAG Implementation Details

All configuration values below reflect the current source implementation:

### 5.1 Document Ingestion (`backend/upload.py`, `src/ingestion/extract_pdf.py`)
- **Validation & Deduplication:** `save_uploaded_pdf()` verifies the `.pdf` extension, checks for `%PDF-` within the first `1024` bytes, computes the SHA-256 hash of the uploaded bytes, and checks `embeddings/` (and legacy `data/raw/` PDFs) to reject exact content duplicates, duplicate document names, or duplicate `(company, quarter)` pairs with HTTP `409`.
- **Extraction:** `extract_text_from_pdf()` iterates over `PdfReader.pages` (1-indexed), skips blank pages, prefixes each page with `\n--- PAGE {page_number} ---\n`, and writes UTF-8 text to `data/processed/{pdf_stem}.txt`. If no readable text is found, a `ValueError` is raised and the uploaded raw PDF is removed.

### 5.2 Chunking (`src/preprocessing/chunk_text.py`)
- **Parameters:** `CHUNK_SIZE = 400` words, `CHUNK_OVERLAP = 50` words, `STEP_SIZE = 350` words.
- **Page-Scoped Splitting:** `process_document()` splits extracted text on `r"--- PAGE (\d+) ---"`, collapses excessive whitespace via `re.sub(r"\s+", " ", page_text)`, and chunks each page independently so every chunk retains an exact `page_number`.
- **Schema:** Each chunk written to `data/processed/{stem}_chunks.jsonl` stores `chunk_id`, `source_file`, `page_number`, `company`, `quarter`, `speaker` (default `"Multiple speakers"`), `text`, and optional `content_hash`.

### 5.3 Embedding Generation & Normalization (`embeddings/generate_embeddings.py`)
- **Model:** `sentence-transformers/all-MiniLM-L6-v2`.
- **Encoding:** `model.encode(texts, batch_size=32, show_progress_bar=True, normalize_embeddings=True)` converts chunk texts into L2-normalized `np.float32` vectors saved to `embeddings/{document_name}/vectors.npy`, alongside `metadata.jsonl`.

### 5.4 FAISS Indexing (`embeddings/build_faiss_index.py`)
- **Index Type:** `faiss.IndexFlatIP(dimension)` (exact inner product index). Because all chunk and query vectors are L2-normalized, inner product equals **cosine similarity**.
- **Storage:** Each document maintains an isolated index at `embeddings/{document_name}/faiss_index.bin`.

### 5.5 Top-K Retrieval (`src/retrieval/search.py`)
- **Startup Loading:** `SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")` is loaded once when `src/retrieval/search.py` is imported.
- **Scoping & Filtering:** `search_transcript(question, company=None, quarter=None, document_name=None)` encodes the query with `normalize_embeddings=True`:
  - If `document_name` is provided, it validates the path inside `embeddings/` and searches only that document's FAISS index.
  - Otherwise, it iterates across all valid document directories in `embeddings/`.
- **Scoring & Selection:** Searches all vectors (`index.ntotal`) in each candidate index, filters results by case-insensitive `company` and `quarter`, attaches `similarity_score` and `document_name`, sorts all matching chunks descending by `similarity_score`, and returns the top `TOP_K = 5` chunks.

### 5.6 Context Construction, Prompt Engineering & Generation (`src/generation/generate_answer.py`)
- **Context Assembly:** Formats each of the top-5 chunks with `Document`, `Source`, `Company`, `Quarter`, `Page`, `Content`, and `Similarity`.
- **Prompt Rules:** Instructs Gemini to:
  1. Answer using **only** the transcript context and never invent financial figures or facts.
  2. Explicitly state when requested information is unavailable.
  3. Cite company, quarter, and source page for factual claims.
  4. Keep answers clear and concise without outside knowledge.
  5. Distinguish calculated values from figures explicitly stated in the transcript.
  6. Clearly attribute figures to the respective company and quarter during comparisons.
- **Generation & Retry Handling:** Calls `client.models.generate_content(model="gemini-3.8-flash", contents=prompt)` with up to `max_attempts = 3` and exponential backoff (`2 ** (attempt + 1)` seconds: 2s, 4s) when encountering transient `503` `ServerError` responses.

---

## 6. Project Structure

```text
Earning_Call_RAG/
├── AGENTS.md                        # Workspace conventions and architecture guidelines
├── README.md                        # Project documentation
├── requirements.txt                 # Python dependencies
├── .env                             # Local API keys (ignored by git)
├── .gitignore                       # Git ignore rules
├── backend/
│   ├── main.py                      # FastAPI app, routes (/ask, /upload, /documents, /transcript/{name}), static mount
│   └── upload.py                    # PDF validation, SHA-256 duplicate detection, and raw file storage
├── src/
│   ├── ingestion/
│   │   └── extract_pdf.py           # PyPDF page-by-page text extraction
│   ├── preprocessing/
│   │   └── chunk_text.py            # Whitespace normalization, metadata attachment, and overlapping chunking
│   ├── retrieval/
│   │   └── search.py                # Query embedding, FAISS search, metadata filtering, and Top-K ranking
│   └── generation/
│       └── generate_answer.py       # Grounded prompt construction, Gemini API call, and retry handling
├── embeddings/
│   ├── generate_embeddings.py       # Sentence Transformer encoding and metadata persistence
│   ├── build_faiss_index.py         # Per-document FAISS IndexFlatIP builder
│   └── <document_name>/             # Per-document index directory (faiss_index.bin, vectors.npy, metadata.jsonl)
├── frontend/
│   ├── index.html                   # Multi-section financial workspace layout
│   ├── style.css                    # Light-themed terminal layout styles and markdown table styling
│   └── script.js                    # Document sync, upload dropzone, transcript viewer, and Copilot chat
├── data/
│   ├── raw/                         # Uploaded earnings call PDF files
│   └── processed/                   # Extracted .txt transcripts and *_chunks.jsonl files
├── notebooks/                       # Reserved for exploratory notebooks (currently empty)
└── evaluation/                      # Reserved for retrieval/generation evaluation scripts (currently empty)
```

---

## 7. Installation and Setup

### Prerequisites
- Python 3.10+ (developed with Python 3.13)
- A Google Gemini API key

### Step 1: Clone the Repository
```bash
git clone <your-repository-url>
cd Earning_Call_RAG
```

### Step 2: Create and Activate a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Create a `.env` file in the repository root (already listed in `.gitignore`):
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### Step 5: Start the FastAPI Server
Run Uvicorn from the repository root so package imports (`backend.*`, `src.*`, `embeddings.*`) resolve correctly:
```bash
uvicorn backend.main:app --reload
```

### Step 6: Open the Application
- **Web Workspace:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Interactive API Docs (Swagger UI):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 8. API Documentation

### `GET /`
Serves the frontend workspace (`frontend/index.html`).

### `GET /documents`
Lists all fully indexed documents in `embeddings/` (folders containing both `faiss_index.bin` and `metadata.jsonl`).

**Example Response (`200 OK`):**
```json
{
  "total_documents": 1,
  "documents": [
    {
      "document_name": "sample_earnings_call_transcript",
      "display_name": "sample earnings call transcript",
      "company": "Acme labs",
      "quarter": "FY2026",
      "source_file": "sample_earnings_call_transcript.txt",
      "total_chunks": 3,
      "total_pages": 3
    }
  ]
}
```

### `GET /transcript/{document_name}`
Returns metadata, chunk/page counts, and full extracted transcript text for a specific indexed document.

- **Path Parameter:** `document_name` (folder name under `embeddings/`)
- **Responses:** `200 OK`, `404 Not Found` (invalid or missing document), `500 Internal Server Error`

### `POST /upload`
Uploads a PDF earnings call transcript and executes the full ingestion pipeline: PDF validation and deduplication -> text extraction -> overlapping chunking -> embedding generation -> FAISS indexing.

- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `file` (`UploadFile`, required): `.pdf` file
  - `company` (`str`, required): Company name (e.g., `TCS`)
  - `quarter` (`str`, required): Financial quarter (e.g., `Q2 FY2026`)
- **Responses:**
  - `200 OK`: Returns `message`, `filename`, `document_name`, `company`, `quarter`, `total_chunks`, `total_vectors`, and `faiss_index`.
  - `400 Bad Request`: Missing company/quarter, non-PDF file, invalid PDF header, or empty/unreadable PDF text.
  - `409 Conflict`: Duplicate file content hash, duplicate document name, or duplicate `(company, quarter)` index.

**Example Request (`curl`):**
```bash
curl -X POST "http://127.0.0.1:8000/upload" \
  -F "file=@data/raw/sample_earnings_call_transcript.pdf" \
  -F "company=Northstar Technologies" \
  -F "quarter=Q2 FY2026"
```

### `POST /ask`
Runs semantic retrieval over FAISS indices and generates a grounded answer with Gemini.

- **Content-Type:** `application/json`
- **Request Body (`QuestionRequest`):**
  ```json
  {
    "question": "What was the revenue and operating margin?",
    "company": "Acme labs",
    "quarter": "FY2026",
    "document_name": "sample_earnings_call_transcript"
  }
  ```
  (`company`, `quarter`, and `document_name` are optional; pass `null` or omit them to query across all matching documents.)
- **Response (`200 OK`, `AnswerResponse`):**
  ```json
  {
    "question": "What was the revenue and operating margin?",
    "answer": "...",
    "sources": [
      {
        "chunk_id": 1,
        "source_file": "sample_earnings_call_transcript.txt",
        "page_number": 1,
        "company": "Acme labs",
        "quarter": "FY2026",
        "speaker": "Multiple speakers",
        "text": "...",
        "similarity_score": 0.6124,
        "document_name": "sample_earnings_call_transcript"
      }
    ]
  }
  ```
- **Error Responses:** `400 Bad Request` (empty question), `500 Internal Server Error` (retrieval/LLM error).

---

## 9. Screenshots

No screenshot image files are currently committed to the repository. After running the application locally, capture screenshots of the workspace (for example, `docs/screenshots/workspace.png` and `docs/screenshots/copilot-citations.png`) and embed them here:

```markdown
![EarningsIQ Workspace](docs/screenshots/workspace.png)
![EarningsIQ Copilot Citations](docs/screenshots/copilot-citations.png)
```

---

## 10. Challenges and Engineering Decisions

1. **Preserving Page-Level Citations During Chunking:**
   Chunking across the entire concatenated transcript blurs page boundaries. By splitting on `--- PAGE N ---` first and chunking within each page (`400` words, `50`-word overlap), every retrieved chunk retains an exact `page_number` for verifiable financial citations.
2. **Preventing Hallucinations on Financial Metrics:**
   Financial Q&A requires strict provenance. `generate_answer.py` enforces 7 explicit prompt constraints requiring the LLM to rely solely on retrieved context, disclose missing information, distinguish calculated figures from stated values, and cite company/quarter/page metadata.
3. **Document Metadata Isolation & Duplicate Prevention:**
   Re-uploading the same transcript under a renamed filename or conflating metadata across documents degrades retrieval precision. EarningsIQ stores each transcript in its own `embeddings/<document_name>/` index, attaches `company`, `quarter`, and `content_hash` to every chunk, blocks duplicates via SHA-256 and `(company, quarter)` checks (`409 Conflict`), and supports optional `document_name` scoping in `/ask`.
4. **Resilience Against Partial Ingestion & Transient API Failures:**
   If PDF extraction or chunking fails mid-pipeline (e.g., scanned image-only PDFs), `backend/main.py` deletes the partial file in `data/raw/` and returns structured JSON errors. On the generation side, `generate_answer.py` handles transient Gemini `503` server errors with exponential backoff (`3` attempts).

---

## 11. Future Improvements

The following enhancements are **planned** and not yet implemented in the repository:

- **Hybrid Search (Dense + Sparse):** Combine FAISS semantic search with BM25 lexical matching to improve recall on exact ticker symbols, fiscal codes (`Q2 FY2026`), and numeric figures.
- **Cross-Encoder Reranking:** Add a cross-encoder reranker over top-k FAISS candidates (e.g., retrieving top-20 and reranking to top-5) to improve precision.
- **Streaming LLM Responses:** Stream Gemini tokens to the Copilot UI using FastAPI `StreamingResponse` / Server-Sent Events to reduce perceived latency.
- **Speaker-Aware & Structured Financial Extraction:** Parse speaker roles (CEO, CFO, Analysts) from transcripts rather than using the default `"Multiple speakers"` metadata, and extract structured metric tables.
- **Cross-Quarter Financial Comparison Workflow:** Increase retrieval budget dynamically across selected quarters so multi-period comparisons retrieve balanced chunks from each quarter.
- **RAG Evaluation Pipeline (`evaluation/`):** Implement automated benchmarks measuring Retrieval Recall@K, MRR, and LLM faithfulness/groundedness.
- **Containerization, Automated Tests & Cloud Deployment:** Add `pytest` unit/integration tests, a `Dockerfile`, CI checks, and cloud hosting (e.g., AWS) with structured logging and monitoring.

---

## 12. Interview Preparation Notes

### Why RAG Instead of Fine-Tuning or Raw Prompting?
Earnings call transcripts change every quarter and contain company-specific numbers. Fine-tuning is expensive to re-run for every new PDF and does not guarantee exact numerical recall or page citations. RAG keeps knowledge decoupled in FAISS so new transcripts are immediately searchable upon upload, while minimizing context token usage compared to stuffing entire PDFs into every prompt.

### Why FAISS (`IndexFlatIP`)?
FAISS provides fast, in-process C++ vector search with zero external database infrastructure. Using `IndexFlatIP` on L2-normalized vectors performs exact cosine similarity search, which gives 100% recall without approximation overhead for small-to-medium document collections.

### Why Sentence Transformers (`all-MiniLM-L6-v2`)?
`all-MiniLM-L6-v2` is lightweight (384 dimensions), runs efficiently on CPU, produces strong sentence-level semantic embeddings, and keeps local indexing fast without requiring GPU hardware or paid embedding API calls.

### Why Gemini (`gemini-3.8-flash`)?
`gemini-3.8-flash` offers low-latency synthesis over retrieved multi-chunk contexts, strong instruction adherence for formatting markdown comparison tables, and clean integration via the `google-genai` SDK.

### Key Technical Trade-Offs & Current Limitations
- **Exact Brute-Force Search vs. Approximate Indexing:** `IndexFlatIP` guarantees exact nearest neighbors and is ideal for dozens of transcripts, but scanning separate per-document indices linearly would require switching to a unified IVF/HNSW index or dedicated vector DB at thousands of documents.
- **Fixed Word Chunking vs. Semantic/Speaker Chunking:** Fixed 400-word per-page windows are simple and deterministic, but can split a financial table or Q&A exchange mid-thought; speaker-turn or semantic boundary chunking would improve coherence.
- **Single-Query Top-K (`TOP_K = 5`) Across Multiple Documents:** In multi-document mode (`document_name=None`), returning only 5 global chunks means one transcript can crowd out another during cross-company comparisons.
- **Embedding Model Reload on Upload:** `src/retrieval/search.py` caches the Sentence Transformer model at startup, whereas `embeddings/generate_embeddings.py` instantiates `SentenceTransformer(MODEL_NAME)` inside `generate_embeddings()`, adding model-load overhead on each `/upload` request.
- **Scanned PDFs Not Supported:** `pypdf` extracts embedded text only; image-based PDFs without OCR raise a `400` error.
