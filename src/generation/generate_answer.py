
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


def generate_answer(question, document_name):

    # Step 1: Retrieve relevant chunks from selected document
    print("\nSearching transcript...")

    retrieved_chunks = search_transcript(
        question,
        document_name
    )

    if not retrieved_chunks:
        return {
            "answer": "No relevant information found in the transcript.",
            "sources": []
        }

    print(f"Retrieved {len(retrieved_chunks)} relevant chunks.")

    # Step 2: Build context
    context = ""

    for chunk in retrieved_chunks:
        context += f"""
Source: {chunk['source_file']}
Company: {chunk['company']}
Quarter: {chunk['quarter']}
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
6. Clearly distinguish calculated values from figures
   explicitly stated in the transcript.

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

    document_name = input(
        "\nEnter document name (example: chunks): "
    ).strip()

    question = input("\nAsk your earnings call question: ")

    try:
        result = generate_answer(question, document_name)

        print("\n========== GEMINI ANSWER ==========")
        print(result["answer"])

        print("\n========== RETRIEVED SOURCES ==========")

        for source in result["sources"]:
            print("\nSource:", source["source_file"])
            print("Page:", source["page_number"])
            print("Similarity:", source["similarity_score"])
            print("Content:", source["text"])

    except Exception as error:
        print("\n========== ERROR ==========")
        print(f"Something went wrong: {error}")
