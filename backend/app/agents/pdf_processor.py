import fitz
import os
import base64
import requests
import re
import json
from app.config import OLLAMA_BASE_URL

def pdf_to_images(pdf_path: str, output_dir: str, dpi: int = 200) -> list:
    doc = fitz.open(pdf_path)
    image_paths = []
    for i, page in enumerate(doc):
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csGRAY)
        img_path = os.path.join(output_dir, f"page_{i+1}.png")
        pix.save(img_path)
        image_paths.append(img_path)
    doc.close()
    return image_paths

def pdf_to_text(pdf_path: str) -> str:
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text.strip()

def parse_rubric_with_ai(rubric_text: str) -> list:
    prompt = f"""You are parsing an exam question paper or marking scheme PDF.
Extract ALL questions with their model answers, marks, and marking criteria.

The document may be formatted as:
- "Q1. [question] [X marks]" with model answers below
- A table with questions and answers
- A structured marking scheme
- Any other exam format

DOCUMENT TEXT:
{rubric_text[:4000]}

Return ONLY a valid JSON array, no other text, no markdown, no explanation:
[
  {{
    "question": "Full question text here",
    "model_answer": "Complete expected answer here",
    "marks": 5,
    "rubric": "Specific marking criteria, or empty string if not specified"
  }}
]

Rules:
- Extract every question you find
- If marks not specified, use 5 as default
- If model answer not in document, write a brief expected answer based on the question
- If rubric not specified, leave as empty string
- Return valid JSON only"""

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": "llama3.1:8b",
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1}
            },
            timeout=120
        )
        response.raise_for_status()
        raw = response.json().get("response", "").strip()
        match = re.search(r'\[.*\]', raw, re.DOTALL)
        if match:
            return json.loads(match.group())
        return []
    except Exception as e:
        print(f"[rubric parser] Error: {e}")
        return []