from app.ollama_client import embed
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

def evaluate_short_answer(student_answer: str, model_answer: str, max_marks: int) -> dict:
    student_vec = embed(student_answer)
    model_vec = embed(model_answer)

    if not student_vec or not model_vec:
        return {"score": 0, "max": max_marks, "similarity": 0.0,
                "method": "embedding_similarity", "error": "Embedding failed"}

    sim = cosine_similarity(
        np.array(student_vec).reshape(1, -1),
        np.array(model_vec).reshape(1, -1)
    )[0][0]

    # Map similarity to marks
    # 0.85+ = full marks, 0.65-0.85 = partial, below 0.65 = low
    if sim >= 0.85:
        score = max_marks
    elif sim >= 0.65:
        score = round(max_marks * ((sim - 0.65) / 0.20) * 0.8 + max_marks * 0.2)
    else:
        score = round(max_marks * (sim / 0.65) * 0.2)

    score = max(0, min(score, max_marks))

    return {
        "score": score,
        "max": max_marks,
        "similarity": round(float(sim), 4),
        "method": "embedding_similarity"
    }