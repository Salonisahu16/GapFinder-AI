import json
import re
from gemini_service import generate_answer


def generate_quiz(context, number_of_questions=5):

    prompt = f"""
    You are an educational quiz generator.

    Generate exactly {number_of_questions} multiple-choice questions
    using ONLY the study material provided below.

    Rules:
    1. Questions must be based only on the given material.
    2. Each question must have exactly four options.
    3. Only one option must be correct.
    4. Give a short explanation for each answer.
    5. Assign a topic to each question.
    6. Do not include information from outside the material.
    7. Return valid JSON only. No markdown or extra text.

    Required JSON format:

    {{
        "questions": [
            {{
                "question": "Question text",
                "options": {{
                    "A": "Option A",
                    "B": "Option B",
                    "C": "Option C",
                    "D": "Option D"
                }},
                "correct_answer": "A",
                "explanation": "Explanation",
                "topic": "DBMS"
            }}
        ]
    }}

    STUDY MATERIAL:
    {context}
    """

    response = generate_answer(
        question=prompt,
        context=context
    )

    try:
        text = response.strip()

        # Remove markdown formatting if Gemini adds it
        text = re.sub(r"```json|```", "", text).strip()

        # Extract JSON
        start = text.find("{")
        end = text.rfind("}") + 1

        data = json.loads(text[start:end])

        questions = data.get("questions", [])

        if not questions:
            raise ValueError("No questions generated")

        return questions

    except Exception as error:
        raise ValueError(
            f"Quiz generation failed: {str(error)}"
        )