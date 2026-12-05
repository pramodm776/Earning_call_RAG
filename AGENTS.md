# AGENTS.md

Guidelines and project conventions for **Earnings-Call-Analyzer** (`Earning_Call_RAG`).
Always read and follow this file at the start of any task.

## Project Structure

```text
Earning_Call_RAG/
├── AGENTS.md              # Agent instructions and project conventions
├── data/
│   ├── raw/               # Raw earnings call transcripts / source documents
│   └── processed/         # Cleaned, chunked, and structured datasets
├── embeddings/            # Persisted vector indices and embedding artifacts
├── notebooks/             # Exploratory analysis and prototyping notebooks
├── src/
│   ├── ingestion/         # Document loading and data ingestion pipelines
│   ├── preprocessing/     # Text cleaning, metadata extraction, and chunking
│   ├── retrieval/         # Vector store indexing, search, and reranking
│   └── generation/        # Prompting, LLM orchestration, and answer synthesis
├── backend/               # API server and backend services
├── frontend/              # User interface
├── evaluation/            # RAG evaluation datasets, metrics, and benchmarks
├── .env                   # Local environment variables / API keys (never commit)
├── .gitignore             # Git ignore rules
├── requirements.txt       # Python dependencies
└── README.md              # Project overview and setup instructions
```

## Working Conventions

1. **Start with `AGENTS.md`:** Check this file before beginning any new task in this workspace. Update it when architecture, tooling, or conventions evolve.
2. **Python Environment:** Use the local virtual environment in `venv/` (`.\venv\Scripts\Activate.ps1` on Windows PowerShell) when running scripts, installing packages, or executing tests.
3. **Secrets & Data:** Keep API keys and credentials in `.env` (never hardcode secrets or commit `.env` or large raw/processed artifacts if excluded by `.gitignore`).
4. **Modularity:** Keep core RAG pipeline logic inside `src/` separated by stage (`ingestion`, `preprocessing`, `retrieval`, `generation`), and keep `backend/`, `frontend/`, and `evaluation/` decoupled from internal implementation details via clean interfaces.
5. **Dependencies:** Record newly installed Python packages in `requirements.txt`.
