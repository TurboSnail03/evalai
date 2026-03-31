from app.ollama_client import chat
from app.config import REASONING_MODEL
import re

def evaluate_long_answer(student_answer: str, model_answer: str,
                          max_marks: int, rubric: str = "",
                          runs: int = 5) -> dict:
    """
    Runs evaluation multiple times and averages scores for consistency.
    runs=5 gives best stability on borderline answers.
    """
    prompt = f"""You are a strict but fair academic examiner. Grade the student answer below.

QUESTION RUBRIC / MODEL ANSWER:
{model_answer}

MARKING CRITERIA:
{rubric if rubric else "Award marks based on conceptual accuracy, completeness, and clarity."}

STUDENT ANSWER:
{student_answer}

TOTAL MARKS AVAILABLE: {max_marks}

Instructions:
1. Identify key concepts present in the student answer
2. Identify key concepts missing from the student answer
3. Note any factual errors
4. Award a score out of {max_marks}

Important rules:
- Be consistent and objective
- Award marks strictly based on concepts present vs missing
- Do not be influenced by writing style or length
- Partial credit is allowed for partially correct answers

Respond in this exact format:
CONCEPTS_PRESENT: <list the concepts the student correctly mentioned>
CONCEPTS_MISSING: <list the concepts the student missed>
FACTUAL_ERRORS: <list any factual errors, or "None">
SCORE: <integer between 0 and {max_marks}>/{max_marks}
JUSTIFICATION: <2-3 sentence explanation of the score>"""

    all_scores = []
    all_results = []

    for run in range(runs):
        response = chat(REASONING_MODEL, prompt)

        result = {
            "score": 0,
            "max": max_marks,
            "method": "chain_of_thought_reasoning",
            "concepts_present": "",
            "concepts_missing": "",
            "factual_errors": "",
            "justification": "",
            "raw_response": response
        }

        for line in response.split("\n"):
            line = line.strip()
            if line.startswith("CONCEPTS_PRESENT:"):
                result["concepts_present"] = line.replace("CONCEPTS_PRESENT:", "").strip()
            elif line.startswith("CONCEPTS_MISSING:"):
                result["concepts_missing"] = line.replace("CONCEPTS_MISSING:", "").strip()
            elif line.startswith("FACTUAL_ERRORS:"):
                result["factual_errors"] = line.replace("FACTUAL_ERRORS:", "").strip()
            elif line.startswith("SCORE:"):
                try:
                    score_str = line.replace("SCORE:", "").strip().split("/")[0]
                    nums = re.findall(r'\d+', score_str)
                    if nums:
                        result["score"] = min(int(nums[0]), max_marks)
                except:
                    result["score"] = 0
            elif line.startswith("JUSTIFICATION:"):
                result["justification"] = line.replace("JUSTIFICATION:", "").strip()

        # Fallback score extraction
        if result["score"] == 0:
            patterns = [
                r'SCORE:\s*(\d+)',
                r'(\d+)\s*/\s*' + str(max_marks),
                r'score.*?(\d+)\s*out\s*of',
                r'award.*?(\d+)\s*mark',
            ]
            for pattern in patterns:
                match = re.search(pattern, response, re.IGNORECASE)
                if match:
                    found = int(match.group(1))
                    if 0 < found <= max_marks:
                        result["score"] = found
                        break

        all_scores.append(result["score"])
        all_results.append(result)
        print(f"[Reasoning] Run {run+1}/{runs} — score: {result['score']}/{max_marks}")

    # Average and round
    avg_score = round(sum(all_scores) / len(all_scores))
    avg_score = max(0, min(avg_score, max_marks))

    print(f"[Reasoning] Scores: {all_scores} — averaged: {avg_score}/{max_marks}")

    # Pick result closest to average for concepts/justification
    best_result = min(all_results, key=lambda r: abs(r["score"] - avg_score))
    best_result["score"] = avg_score
    best_result["all_run_scores"] = all_scores
    best_result["score_variance"] = max(all_scores) - min(all_scores)

    # Unload model after all runs
    from app.ollama_client import unload_model
    unload_model(REASONING_MODEL)

    return best_result