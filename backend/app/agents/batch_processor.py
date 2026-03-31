import zipfile
import os
import csv
import json

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}

def extract_zip(zip_path: str, output_dir: str) -> list:
    os.makedirs(output_dir, exist_ok=True)
    extracted = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for name in zf.namelist():
            ext = os.path.splitext(name)[1].lower()
            if ext in ALLOWED_EXTENSIONS and not name.startswith("__"):
                zf.extract(name, output_dir)
                full_path = os.path.join(output_dir, name)
                student_name = os.path.splitext(os.path.basename(name))[0]
                extracted.append({
                    "student_name": student_name,
                    "file_path": full_path,
                    "filename": name
                })
    return sorted(extracted, key=lambda x: x["student_name"])

def results_to_csv(batch_results: list, output_path: str, questions: list):
    if not batch_results:
        return
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        # Header
        header = ["Student Name", "Total Score", "Total Marks", "Percentage", "Grade"]
        for i, q in enumerate(questions):
            short_q = q[:30] + "..." if len(q) > 30 else q
            header.append(f"Q{i+1}: {short_q}")
        header.append("Job ID")
        writer.writerow(header)
        # Rows
        for r in batch_results:
            pct = r.get("percentage", 0)
            grade = "PASS" if pct >= 75 else "AVERAGE" if pct >= 50 else "NEEDS IMPROVEMENT"
            row = [
                r.get("student_name", "Unknown"),
                r.get("total_score", 0),
                r.get("total_marks", 0),
                f"{pct}%",
                grade
            ]
            for qr in r.get("results", []):
                row.append(f"{qr.get('score', 0)}/{qr.get('max_marks', 0)}")
            row.append(r.get("job_id", ""))
            writer.writerow(row)

def compute_class_stats(batch_results: list) -> dict:
    if not batch_results:
        return {}
    percentages = [r.get("percentage", 0) for r in batch_results]
    scores = [r.get("total_score", 0) for r in batch_results]
    total_marks = batch_results[0].get("total_marks", 0) if batch_results else 0
    pass_count = sum(1 for p in percentages if p >= 75)
    avg_count = sum(1 for p in percentages if 50 <= p < 75)
    fail_count = sum(1 for p in percentages if p < 50)
    return {
        "total_students": len(batch_results),
        "average_score": round(sum(scores) / len(scores), 1),
        "average_percentage": round(sum(percentages) / len(percentages), 1),
        "highest_score": max(scores),
        "lowest_score": min(scores),
        "pass_count": pass_count,
        "average_count": avg_count,
        "fail_count": fail_count,
        "total_marks": total_marks,
    }