import re
from app.ollama_client import chat

def smart_segment(extracted_text: str, questions: list) -> dict:
    """
    Robustly segments extracted text into per-question answers.
    Handles:
    - Out of order answers
    - Multi-page answers
    - Partial answers spanning pages
    - Missing questions
    Returns dict: {question_index: answer_text}
    """
    n = len(questions)

    # Step 1: Try rule-based segmentation first
    rule_based = rule_segment(extracted_text, n)
    if rule_based and all(v.strip() for v in rule_based.values()):
        print(f"[Segmenter] Rule-based succeeded — {len(rule_based)} segments")
        return rule_based

    # Step 2: Try number-aware matching
    number_aware = number_aware_segment(extracted_text, n)
    if number_aware and any(v.strip() for v in number_aware.values()):
        print(f"[Segmenter] Number-aware succeeded — {len(number_aware)} segments")
        return number_aware

    # Step 3: Fall back to AI segmentation for complex cases
    print("[Segmenter] Falling back to AI segmentation")
    return ai_segment(extracted_text, questions)


def rule_segment(text: str, num_questions: int) -> dict:
    """Split by Q1/Q2 or 1./2. markers."""
    patterns = [
        r'(?:Q|Question|Ans|Answer)\s*[.:]?\s*(\d+)\s*[.:\)]\s*',
        r'^\s*(\d+)\s*[.:\)]\s+',
    ]
    for pattern in patterns:
        parts = re.split(pattern, text, flags=re.MULTILINE | re.IGNORECASE)
        if len(parts) < 3:
            continue
        segments = {}
        for j in range(1, len(parts), 2):
            if j + 1 < len(parts):
                try:
                    q_num = int(parts[j].strip())
                    content = parts[j + 1].strip()
                    if 1 <= q_num <= num_questions and content:
                        # Merge if already exists (multi-page continuation)
                        if q_num in segments:
                            segments[q_num] = segments[q_num] + " " + content
                        else:
                            segments[q_num] = content
                except:
                    continue
        if segments:
            # Fill missing questions with empty string
            return {i: segments.get(i, "") for i in range(1, num_questions + 1)}
    return {}


def number_aware_segment(text: str, num_questions: int) -> dict:
    """
    Find question number markers anywhere in text and extract content between them.
    Handles out-of-order answers by matching to question numbers explicitly.
    """
    # Find all question markers and their positions
    pattern = r'(?:Q\.?\s*|Question\s*|Ans\.?\s*)?(\d+)\s*[.:\)]\s*'
    matches = []
    for m in re.finditer(pattern, text, re.MULTILINE | re.IGNORECASE):
        try:
            num = int(m.group(1))
            if 1 <= num <= num_questions:
                matches.append((num, m.start(), m.end()))
        except:
            continue

    if not matches:
        return {}

    # Sort by position in text (not by question number — handles out of order)
    matches.sort(key=lambda x: x[1])

    segments = {}
    for i, (q_num, start, end) in enumerate(matches):
        # Content goes from end of this marker to start of next marker
        if i + 1 < len(matches):
            content = text[end:matches[i + 1][1]].strip()
        else:
            content = text[end:].strip()

        # Merge if question appears multiple times (continuation across pages)
        if q_num in segments:
            segments[q_num] = segments[q_num] + "\n" + content
        else:
            segments[q_num] = content

    return {i: segments.get(i, "") for i in range(1, num_questions + 1)}


def ai_segment(text: str, questions: list) -> dict:
    """
    Use llama3.1 to intelligently assign text to questions.
    Used when rule-based methods fail.
    """
    questions_formatted = "\n".join([f"Q{i+1}: {q[:100]}" for i, q in enumerate(questions)])

    prompt = f"""You are helping segment a student's handwritten answer sheet.
The student may have answered questions out of order, and answers may span multiple pages.

QUESTIONS:
{questions_formatted}

EXTRACTED TEXT FROM ANSWER SHEET:
{text[:3000]}

Task: Match each section of the student's text to the correct question number.
Some questions may have no answer. Answers may be partial or span page breaks.

Respond ONLY with this JSON format, nothing else:
{{
  "1": "full text of student's answer to Q1, or empty string if not found",
  "2": "full text of student's answer to Q2, or empty string if not found"
}}
Include all {len(questions)} question numbers."""

    try:
        response = chat("llama3.1:8b", prompt)
        # Extract JSON
        import json
        match = re.search(r'\{.*\}', response, re.DOTALL)
        if match:
            parsed = json.loads(match.group())
            result = {}
            for i in range(1, len(questions) + 1):
                result[i] = parsed.get(str(i), "").strip()
            print(f"[Segmenter] AI segmentation found {sum(1 for v in result.values() if v)} answers")
            return result
    except Exception as e:
        print(f"[Segmenter] AI segmentation failed: {e}")

    # Last resort: equal split
    words = text.split()
    chunk = max(1, len(words) // len(questions))
    return {
        i + 1: " ".join(words[i * chunk:(i + 1) * chunk])
        for i in range(len(questions))
    }


def segment_for_evaluation(extracted_text: str, questions: list) -> list:
    """
    Main entry point. Returns list of answer strings in question order.
    """
    if len(questions) == 1:
        return [extracted_text.strip()]

    segments_dict = smart_segment(extracted_text, questions)
    return [segments_dict.get(i, "") for i in range(1, len(questions) + 1)]