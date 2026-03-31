from app.ollama_client import chat
from app.config import FACTCHECK_MODEL

def verify_facts(student_answer: str, model_answer: str) -> dict:
    prompt = f"""You are a fact-checking system for academic answers.

MODEL ANSWER (ground truth):
{model_answer}

STUDENT ANSWER (to verify):
{student_answer}

Check if the student answer contains any factually incorrect statements compared to the model answer.
Respond in this exact format:
VERDICT: <PASS or FAIL>
ISSUES: <list specific factual errors found, or "None">
CONFIDENCE: <HIGH, MEDIUM, or LOW>"""

    response = chat(FACTCHECK_MODEL, prompt)

    result = {
        "verdict": "PASS",
        "issues": "None",
        "confidence": "LOW",
        "raw_response": response
    }

    for line in response.split("\n"):
        line = line.strip()
        if line.startswith("VERDICT:"):
            result["verdict"] = line.replace("VERDICT:", "").strip()
        elif line.startswith("ISSUES:"):
            result["issues"] = line.replace("ISSUES:", "").strip()
        elif line.startswith("CONFIDENCE:"):
            result["confidence"] = line.replace("CONFIDENCE:", "").strip()

    return result