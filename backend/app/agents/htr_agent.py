import requests
import base64
from app.config import OLLAMA_BASE_URL

PRIMARY_HTR = "minicpm-v:latest"
FALLBACK_HTR = "richardyoung/olmocr2:7b-q8"

HTR_PROMPT = """You are an expert at reading handwritten text from exam answer sheets.

IMPORTANT INSTRUCTIONS:
- Read ALL text carefully including every column, row, and section
- If the page has TWO COLUMNS, read LEFT column first then RIGHT column
- If the page has a TABLE FORMAT, read each cell completely
- Preserve question numbers (Q1, Q2, 1., 2. etc) and section headings
- Preserve numbered points (i, ii, iii or 1, 2, 3) under each section
- Do NOT skip any text even if handwriting is messy
- Output the complete extracted text preserving the structure

For two-column layouts, format output as:
[LEFT COLUMN - heading]
point 1
point 2
[RIGHT COLUMN - heading]
point 1
point 2

Output only the extracted text. No commentary."""


def extract_text(image_path: str) -> str:
    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")

    for model in [PRIMARY_HTR, FALLBACK_HTR]:
        payload = {
            "model": model,
            "prompt": HTR_PROMPT,
            "images": [encoded],
            "stream": False,
            "options": {"temperature": 0.1, "num_predict": 2048}
        }
        try:
            response = requests.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json=payload,
                timeout=300
            )
            response.raise_for_status()
            result = response.json().get("response", "").strip()
            if result and len(result) > 10:
                print(f"[HTR] Success with {model} — {len(result)} chars extracted")
                return result
            else:
                print(f"[HTR] {model} returned empty, trying fallback...")
        except Exception as e:
            print(f"[HTR] {model} failed: {e}, trying fallback...")

    return "ERROR: All HTR models failed"