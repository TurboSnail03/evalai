def cohen_kappa(ai_scores: list, human_scores: list, max_marks: list) -> dict:
    if len(ai_scores) != len(human_scores):
        return {"kappa": 0, "agreement": "N/A", "interpretation": "Mismatched scores"}

    n = len(ai_scores)
    if n == 0:
        return {"kappa": 0, "agreement": "0%", "interpretation": "No scores"}

    # Normalize scores to categories: low / mid / high
    def categorize(score, max_mark):
        pct = (score / max_mark * 100) if max_mark > 0 else 0
        if pct >= 75:
            return 2  # high
        elif pct >= 50:
            return 1  # mid
        else:
            return 0  # low

    ai_cats = [categorize(ai_scores[i], max_marks[i]) for i in range(n)]
    hu_cats = [categorize(human_scores[i], max_marks[i]) for i in range(n)]

    # Observed agreement
    agree = sum(1 for a, b in zip(ai_cats, hu_cats) if a == b)
    po = agree / n

    # Expected agreement
    categories = [0, 1, 2]
    pe = sum(
        (ai_cats.count(c) / n) * (hu_cats.count(c) / n)
        for c in categories
    )

    # Kappa
    if pe == 1:
        kappa = 1.0
    else:
        kappa = (po - pe) / (1 - pe)

    kappa = round(kappa, 3)

    # Interpretation
    if kappa >= 0.81:
        interpretation = "Almost Perfect Agreement"
    elif kappa >= 0.61:
        interpretation = "Substantial Agreement"
    elif kappa >= 0.41:
        interpretation = "Moderate Agreement"
    elif kappa >= 0.21:
        interpretation = "Fair Agreement"
    elif kappa >= 0.0:
        interpretation = "Slight Agreement"
    else:
        interpretation = "Poor Agreement (less than chance)"

    return {
        "kappa": kappa,
        "observed_agreement": f"{round(po * 100, 1)}%",
        "expected_agreement": f"{round(pe * 100, 1)}%",
        "interpretation": interpretation,
        "n_questions": n
    }