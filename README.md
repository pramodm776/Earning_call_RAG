# Earnings-Call-Analyzer

A Retrieval-Augmented Generation (RAG) system for ingesting, processing, indexing, and analyzing earnings call transcripts.

## Project Structure

```text
Earning_Call_RAG/
├── AGENTS.md
├── data/
│   ├── raw/
│   └── processed/
├── embeddings/
├── notebooks/
├── src/
│   ├── ingestion/
│   ├── preprocessing/
│   ├── retrieval/
│   └── generation/
├── backend/
├── frontend/
├── evaluation/
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup

1. Activate the virtual environment (Windows PowerShell):
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Configure environment variables in `.env`.
