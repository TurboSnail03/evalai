import requests
import base64
import re
from app.config import OLLAMA_BASE_URL

VISION_MODEL = "minicpm-v:latest"

def evaluate_diagram(image_path: str, question: str,
                     expected_diagram: str, max_marks: int) -> dict:
    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")

    prompt = f"""You are an academic examiner evaluating a student's hand-drawn diagram.

QUESTION: {question}

EXPECTED DIAGRAM DESCRIPTION:
{expected_diagram}

MARKS AVAILABLE FOR DIAGRAM: {max_marks}

Look carefully at the diagram in this image and evaluate it against the expected description.
Check for:
1. Correct structure and layout
2. Proper labels and annotations
3. Accurate representation of the concept
4. Completeness — are all required elements present?
5. Any errors or missing components

Respond in EXACTLY this format:
ELEMENTS_PRESENT: <list diagram elements correctly drawn>
ELEMENTS_MISSING: <list required elements that are missing or wrong>
DIAGRAM_ERRORS: <specific errors found, or "None">
DIAGRAM_SCORE: <number>/{max_marks}
DIAGRAM_FEEDBACK: <2-3 sentences about the diagram quality>"""

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": VISION_MODEL,
                "prompt": prompt,
                "images": [encoded],
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 1024}
            },
            timeout=300
        )
        response.raise_for_status()
        raw = response.json().get("response", "").strip()
    except Exception as e:
        return {
            "diagram_score": 0,
            "max_marks": max_marks,
            "elements_present": "",
            "elements_missing": "Could not analyze diagram",
            "diagram_errors": str(e),
            "diagram_feedback": "Diagram analysis failed.",
            "method": "vision_analysis"
        }

    result = {
        "diagram_score": 0,
        "max_marks": max_marks,
        "elements_present": "",
        "elements_missing": "",
        "diagram_errors": "None",
        "diagram_feedback": "",
        "method": "vision_analysis",
        "raw_response": raw
    }

    for line in raw.split("\n"):
        line = line.strip()
        if line.startswith("ELEMENTS_PRESENT:"):
            result["elements_present"] = line.replace("ELEMENTS_PRESENT:", "").strip()
        elif line.startswith("ELEMENTS_MISSING:"):
            result["elements_missing"] = line.replace("ELEMENTS_MISSING:", "").strip()
        elif line.startswith("DIAGRAM_ERRORS:"):
            result["diagram_errors"] = line.replace("DIAGRAM_ERRORS:", "").strip()
        elif line.startswith("DIAGRAM_SCORE:"):
            try:
                nums = re.findall(r'\d+', line.replace("DIAGRAM_SCORE:", "").strip().split("/")[0])
                if nums:
                    result["diagram_score"] = min(int(nums[0]), max_marks)
            except:
                pass
        elif line.startswith("DIAGRAM_FEEDBACK:"):
            result["diagram_feedback"] = line.replace("DIAGRAM_FEEDBACK:", "").strip()

    if result["diagram_score"] == 0:
        match = re.search(r'(\d+)\s*/\s*' + str(max_marks), raw)
        if match:
            found = int(match.group(1))
            if 0 < found <= max_marks:
                result["diagram_score"] = found

    print(f"[Diagram] Score: {result['diagram_score']}/{max_marks}")
    return result