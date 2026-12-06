
from pathlib import Path
import os

from dotenv import load_dotenv
from openai import OpenAI

from src.retrieval.search import search_transcript

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError("OPENAI_API_KEY not found in .env file")

client = OpenAI(api_key=api_key)


def generate_answer(question):

    # Retrieve relevant transcript chunks
    retrieved_chunks = search_transcript(question)

    if not retrieved_chunks:
        return "I could not find relevant information in the transcript."

    # Build context from retrieved chunks
    context = ""

    for chunk in retrieved_chunks:
        context += f"""
        Source: {chunk['source_file']}
        Page: {chunk['page_number']}
        Content: {chunk['text']}

        """

    prompt = f"""
    You are an earnings call analysis assistant.

    Answer the user's question using ONLY the provided transcript context.

    Rules:
    1. Do not invent financial figures or facts.
    2. If the answer is not available in the context, say so.
    3. Cite the source page number for factual claims.
    4. Keep the answer clear and concise.

    Transcript Context:
    {context}

    User Question:
    {question}

    Provide your answer with source citations.
    """

    # Send prompt to the LLM
    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt
    )

    return response.output_text


if __name__ == "__main__":

    question = input("\nAsk your earnings call question: ")

    answer = generate_answer(question)

    print("\n========== GENERATED ANSWER ==========")
    print(answer)
