
from pathlib import Path
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors

from src.retrieval.search import search_transcript


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")


# Initialize Gemini client
client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.8-flash"


def generate_answer(question):

    # Step 1: Retrieve relevant chunks using FAISS
    print("\nSearching transcript...")

    retrieved_chunks = search_transcript(question)

    if not retrieved_chunks:
        return "No relevant information found in the transcript."

    print(f"Retrieved {len(retrieved_chunks)} relevant chunks.")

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
6. Clearly distinguish calculated values from figures
   explicitly stated in the transcript.

TRANSCRIPT CONTEXT:
{context}

USER QUESTION:
{question}

Provide your answer with source citations.
"""

    # Step 4: Generate answer with automatic retries
    max_attempts = 3

    for attempt in range(max_attempts):

        try:
            print("\nSending request to Gemini...")

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            if not response.text:
                return "Gemini returned an empty response. Please try again."

            return response.text

        except errors.ServerError as error:

            # Retry only temporary server errors (503)
            if error.code != 503 or attempt == max_attempts - 1:
                raise

            wait_time = 2 ** (attempt + 1)

            print(
                f"\nGemini is temporarily busy."
                f"\nRetry attempt: {attempt + 1}/{max_attempts - 1}"
                f"\nWaiting {wait_time} seconds..."
            )

            time.sleep(wait_time)

    return "Gemini is currently unavailable. Please try again later."


if __name__ == "__main__":

    question = input("\nAsk your earnings call question: ")

    try:
        answer = generate_answer(question)

        print("\n========== GEMINI ANSWER ==========")
        print(answer)

    except Exception as error:
        print("\n========== ERROR ==========")
        print(f"Something went wrong: {error}")
