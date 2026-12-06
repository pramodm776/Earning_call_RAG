
from pathlib import Path
import os

from dotenv import load_dotenv
from google import genai

from src.retrieval.search import search_transcript

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.8-flash"


def generate_answer(question):

    # Step 1: Retrieve relevant chunks
    retrieved_chunks = search_transcript(question)

    if not retrieved_chunks:
        return "No relevant information found in the transcript."

    # Step 2: Build context
    context = ""

    for chunk in retrieved_chunks:
        context += f"""
Source: {chunk['source_file']}
Page: {chunk['page_number']}
Content: {chunk['text']}
Similarity: {chunk['similarity_score']}

"""

    # Step 3: Create prompt
    prompt = f"""
You are an earnings call analysis assistant.

Answer the user's question using ONLY the transcript context.

Rules:
1. Do not invent financial figures or facts.
2. If information is unavailable, say so.
3. Cite the source page for factual claims.
4. Keep the answer clear and concise.
5. Do not use outside knowledge.

TRANSCRIPT CONTEXT:
{context}

USER QUESTION:
{question}

Provide your answer with source citations.
"""

    # Step 4: Generate answer using Gemini
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    return response.text


if __name__ == "__main__":

    question = input("\nAsk your earnings call question: ")

    answer = generate_answer(question)

    print("\n========== GEMINI ANSWER ==========")
    print(answer)
