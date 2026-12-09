import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# Load API key
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing in .env file")

# Gemini client
client = genai.Client(api_key=API_KEY)


# Generate AI Answer
def generate_answer(question, context):

    prompt = f"""
    You are GapFinder AI, an educational study assistant.

    Answer the student's question using ONLY the
    provided study material.

    Rules:
    1. Do not use outside knowledge.
    2. If information is unavailable, clearly mention it.
    3. Explain in simple student-friendly language.
    4. Give accurate answers.

    STUDY MATERIAL:
    {context}

    STUDENT QUESTION:
    {question}

    ANSWER:
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return response.text