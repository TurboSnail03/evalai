from app.agents.similarity_agent import evaluate_short_answer
from app.agents.reasoning_agent import evaluate_long_answer
from app.agents.factcheck_agent import verify_facts
from app.agents.feedback_agent import generate_feedback
from app.agents.diagram_agent import evaluate_diagram

def detect_answer_type(answer: str) -> str:
    word_count = len(answer.split())
    if word_count <= 30:
        return "short"
    else:
        return "long"

def evaluate_answer(question: str, student_answer: str,
                    model_answer: str, max_marks: int,
                    rubric: str = "", has_diagram: bool = False,
                    diagram_description: str = "",
                    diagram_marks: int = 0,
                    image_path: str = None) -> dict:

    answer_type = detect_answer_type(student_answer)

    # Step 1: Evaluate text answer
    if answer_type == "short":
        eval_result = evaluate_short_answer(student_answer, model_answer, max_marks)
        concepts_present = "Semantically similar to model answer" if eval_result.get("similarity", 0) > 0.65 else "Limited similarity"
        concepts_missing = "N/A for short answer"
        factual_errors = "N/A for short answer"
        justification = f"Cosine similarity: {eval_result.get('similarity', 0)}"
    else:
        eval_result = evaluate_long_answer(student_answer, model_answer, max_marks, rubric)
        concepts_present = eval_result.get("concepts_present", "")
        concepts_missing = eval_result.get("concepts_missing", "")
        factual_errors = eval_result.get("factual_errors", "None")
        justification = eval_result.get("justification", "")

    text_score = eval_result["score"]

    # Step 2: Fact check for long answers
    factcheck = {"verdict": "PASS", "issues": "None", "confidence": "N/A"}
    if answer_type == "long":
        factcheck = verify_facts(student_answer, model_answer)
        if factcheck["verdict"] == "FAIL" and text_score > max_marks * 0.5:
            text_score = round(text_score * 0.85)

    # Step 3: Diagram evaluation if expected
    diagram_result = None
    diagram_score = 0
    if has_diagram and diagram_description and image_path and diagram_marks > 0:
        diagram_result = evaluate_diagram(
            image_path, question, diagram_description, diagram_marks)
        diagram_score = diagram_result["diagram_score"]
        total_score = text_score + diagram_score
        total_max = max_marks + diagram_marks
    else:
        total_score = text_score
        total_max = max_marks

    # Step 4: Generate feedback
    feedback = generate_feedback(
        question, student_answer,
        total_score, total_max,
        concepts_present, concepts_missing, factual_errors
    )

    result = {
        "question": question,
        "answer_type": answer_type,
        "score": total_score,
        "max_marks": total_max,
        "text_score": text_score,
        "text_max": max_marks,
        "percentage": round((total_score / total_max) * 100, 1) if total_max > 0 else 0,
        "concepts_present": concepts_present,
        "concepts_missing": concepts_missing,
        "factual_errors": factual_errors,
        "justification": justification,
        "factcheck": factcheck,
        "feedback": feedback,
        "method": eval_result.get("method", "unknown"),
        "has_diagram": False
    }

    if diagram_result:
        result["has_diagram"] = True
        result["diagram_score"] = diagram_score
        result["diagram_max"] = diagram_marks
        result["elements_present"] = diagram_result.get("elements_present", "")
        result["elements_missing"] = diagram_result.get("elements_missing", "")
        result["diagram_errors"] = diagram_result.get("diagram_errors", "None")
        result["diagram_feedback"] = diagram_result.get("diagram_feedback", "")

    return result