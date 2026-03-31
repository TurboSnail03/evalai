from app.ollama_client import chat
from app.config import FEEDBACK_MODEL

def generate_feedback(question: str, student_answer: str,
                      score: int, max_marks: int,
                      concepts_present: str, concepts_missing: str,
                      factual_errors: str) -> str:
    prompt = f"""You are a helpful and encouraging teacher giving feedback to a student.

QUESTION: {question}
STUDENT SCORED: {score}/{max_marks}
CONCEPTS CORRECTLY COVERED: {concepts_present}
CONCEPTS MISSING: {concepts_missing}
FACTUAL ERRORS: {factual_errors}

Write 3-4 sentences of constructive, specific feedback for this student.
- Start by acknowledging what they got right
- Point out what was missing clearly but kindly
- End with one actionable suggestion for improvement
- Do NOT mention the score in the feedback"""

    return chat(FEEDBACK_MODEL, prompt)