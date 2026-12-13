
from pathlib import Path
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors

from src.retrieval.search import search_transcript


# 1. Project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")


# 2. Initialize Gemini client
client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.8-flash"


def generate_answer(question, company=None, quarter=None, document_name=None):

    # Step 1: Retrieve relevant chunks
    print("\nSearching across earnings call documents...")

    retrieved_chunks = search_transcript(
        question,
        company=company,
        quarter=quarter,
        document_name=document_name
    )

    if not retrieved_chunks:
        return {
            "answer": "No relevant information found in the available transcripts.",
            "sources": []
        }

    print(f"Retrieved {len(retrieved_chunks)} relevant chunks.")

    # Step 2: Build context
    context = ""

    for chunk in retrieved_chunks:
        context += f"""
Document: {chunk.get('document_name', 'Unknown')}
Source: {chunk.get('source_file', 'Unknown')}
Company: {chunk.get('company', 'Not specified')}
Quarter: {chunk.get('quarter', 'Not specified')}
Page: {chunk.get('page_number', 'Unknown')}
Content: {chunk.get('text', '')}
Similarity: {chunk.get('similarity_score', 0)}
"""

    # Step 3: Create prompt
    prompt = f"""
You are an earnings call analysis assistant.

Answer the user's question using ONLY the transcript context.

Rules:
1. Do not invent financial figures or facts.
2. If information is unavailable, say so.
3. Cite the company, quarter and source page for factual claims.
4. Keep the answer clear and concise.
5. Do not use outside knowledge.
6. Clearly distinguish calculated values from figures
   explicitly stated in the transcript.
7. When comparing companies or quarters, clearly identify
   which figures belong to which company and quarter.

TRANSCRIPT CONTEXT:
{context}

USER QUESTION:
{question}

Provide your answer with source citations.
"""

    # Step 4: Generate answer with retries
    max_attempts = 3

    for attempt in range(max_attempts):

        try:
            print("\nSending request to Gemini...")

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            answer = (
                response.text
                if response.text
                else "Gemini returned an empty response."
            )

            # Step 5: Return answer and sources
            return {
                "answer": answer,
                "sources": retrieved_chunks
            }

        except errors.ServerError as error:

            if error.code != 503 or attempt == max_attempts - 1:
                raise

            wait_time = 2 ** (attempt + 1)

            print(
                f"\nGemini is temporarily busy."
                f"\nRetry attempt: {attempt + 1}/{max_attempts - 1}"
                f"\nWaiting {wait_time} seconds..."
            )

            time.sleep(wait_time)

    return {
        "answer": "Gemini is currently unavailable. Please try again later.",
        "sources": retrieved_chunks
    }


if __name__ == "__main__":

    question = input(
        "\nAsk your earnings call question: "
    ).strip()

    company = input(
        "Enter company name (or press Enter for all): "
    ).strip() or None

    quarter = input(
        "Enter quarter (or press Enter for all): "
    ).strip() or None

    try:
        result = generate_answer(
            question,
            company=company,
            quarter=quarter
        )

        print("\n========== GEMINI ANSWER ==========")
        print(result["answer"])

        print("\n========== RETRIEVED SOURCES ==========")

        for source in result["sources"]:
            print("\nCompany:", source.get("company"))
            print("Quarter:", source.get("quarter"))
            print("Document:", source.get("document_name"))
            print("Page:", source.get("page_number"))
            print("Similarity:", source.get("similarity_score"))
            print("Content:", source.get("text"))

    except Exception as error:
        print("\n========== ERROR ==========")
        print(f"Something went wrong: {error}")
