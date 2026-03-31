from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
import os, uuid, json, shutil, re
from app.config import UPLOAD_DIR, OUTPUT_DIR, REASONING_MODEL
from app.agents.preprocessor import preprocess_image
from app.agents.htr_agent import extract_text
from app.agents.router import evaluate_answer
from app.agents.pdf_processor import pdf_to_images, pdf_to_text, parse_rubric_with_ai
from app.agents.batch_processor import extract_zip, results_to_csv, compute_class_stats
from app.agents.segmenter import segment_for_evaluation
from app.pdf_generator import generate_pdf
from app.ollama_client import chat, unload_model

router = APIRouter()
batch_jobs = {}


@router.get("/health")
def health():
    return {"status": "ok", "message": "EvalAI backend running"}


@router.post("/kappa")
async def calculate_kappa(data: dict):
    from app.agents.kappa import cohen_kappa
    ai_scores = data.get("ai_scores", [])
    human_scores = data.get("human_scores", [])
    max_marks = data.get("max_marks", [])
    if not ai_scores or not human_scores:
        raise HTTPException(status_code=400, detail="Missing scores")
    if len(ai_scores) != len(human_scores):
        raise HTTPException(status_code=400, detail="Score lists must be same length")
    return cohen_kappa(ai_scores, human_scores, max_marks)


@router.post("/parse-rubric")
async def parse_rubric(rubric_file: UploadFile = File(...)):
    if not rubric_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files accepted for rubric")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    job_id = str(uuid.uuid4())[:8]
    pdf_path = os.path.join(UPLOAD_DIR, f"rubric_{job_id}.pdf")
    with open(pdf_path, "wb") as f:
        shutil.copyfileobj(rubric_file.file, f)
    rubric_text = pdf_to_text(pdf_path)
    if not rubric_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from rubric PDF")
    questions = parse_rubric_with_ai(rubric_text)
    if not questions:
        raise HTTPException(status_code=500, detail="AI could not parse rubric structure")
    return {"questions": questions, "raw_text": rubric_text[:500]}


@router.post("/evaluate-pdf")
async def evaluate_pdf(
    answer_sheet: UploadFile = File(...),
    question_paper: UploadFile = File(...),
    total_marks: int = Form(default=100)
):
    is_pdf = answer_sheet.filename.lower().endswith(".pdf")
    is_image = answer_sheet.filename.lower().endswith((".jpg", ".jpeg", ".png"))
    if not is_pdf and not is_image:
        raise HTTPException(status_code=400, detail="Only JPG, PNG or PDF accepted")
    if not question_paper.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Question paper must be a PDF")

    job_id = str(uuid.uuid4())[:8]
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    ext = ".pdf" if is_pdf else os.path.splitext(answer_sheet.filename)[1]
    upload_path = os.path.join(UPLOAD_DIR, f"{job_id}{ext}")
    with open(upload_path, "wb") as f:
        shutil.copyfileobj(answer_sheet.file, f)

    qp_path = os.path.join(UPLOAD_DIR, f"{job_id}_qp.pdf")
    with open(qp_path, "wb") as f:
        shutil.copyfileobj(question_paper.file, f)

    question_paper_text = pdf_to_text(qp_path)
    if not question_paper_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from question paper PDF")

    extracted_text = extract_answer_text(upload_path, is_pdf, job_id)
    if not extracted_text or extracted_text.startswith("ERROR"):
        raise HTTPException(status_code=500, detail="Could not extract text from answer sheet")

    prompt = f"""You are a strict but fair academic examiner evaluating a student answer sheet.

QUESTION PAPER AND MARKING SCHEME:
{question_paper_text[:3000]}

STUDENT ANSWER SHEET (extracted from handwriting):
{extracted_text[:3000]}

TOTAL MARKS AVAILABLE: {total_marks}

Note: The student may have answered questions out of order. Evaluate based on content not order.

You MUST respond using EXACTLY this format:
QUESTIONS_FOUND: list each question briefly
STUDENT_PERFORMANCE: what student got right and what was missing
TOTAL_SCORE: [number]/{total_marks}
JUSTIFICATION: explain marks per question in detail
FEEDBACK: 3-4 sentences of constructive feedback for the student"""

    response = chat(REASONING_MODEL, prompt)
    print(f"[PDF eval] Raw response:\n{response[:500]}")
    unload_model(REASONING_MODEL)

    total_score, justification, performance, feedback, questions_found = parse_eval_response(
        response, total_marks)
    percentage = round((total_score / total_marks) * 100, 1) if total_marks > 0 else 0

    results = [{
        "question_number": 1,
        "question": "Full exam evaluation",
        "student_answer": extracted_text[:600],
        "answer_type": "long",
        "score": total_score,
        "max_marks": total_marks,
        "percentage": percentage,
        "concepts_present": performance,
        "concepts_missing": "",
        "factual_errors": "None",
        "justification": justification,
        "feedback": feedback,
        "method": "chain_of_thought_reasoning",
        "has_diagram": False,
        "factcheck": {"verdict": "N/A", "issues": "N/A", "confidence": "N/A"}
    }]

    pdf_path = os.path.join(OUTPUT_DIR, f"report_{job_id}.pdf")
    generate_pdf(job_id, results, total_score, total_marks, pdf_path)

    return {
        "job_id": job_id,
        "total_score": total_score,
        "total_marks": total_marks,
        "percentage": percentage,
        "extracted_text": extracted_text[:500],
        "questions_found": questions_found,
        "results": results,
        "pdf_report": f"/report/{job_id}"
    }


@router.post("/evaluate")
async def evaluate(
    answer_sheet: UploadFile = File(...),
    questions: str = Form(...),
    model_answers: str = Form(...),
    marks: str = Form(...),
    rubrics: str = Form(default="[]")
):
    is_pdf = answer_sheet.filename.lower().endswith(".pdf")
    is_image = answer_sheet.filename.lower().endswith((".jpg", ".jpeg", ".png"))
    if not is_pdf and not is_image:
        raise HTTPException(status_code=400, detail="Only JPG, PNG, or PDF files accepted")

    job_id = str(uuid.uuid4())[:8]
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    ext = ".pdf" if is_pdf else os.path.splitext(answer_sheet.filename)[1]
    upload_path = os.path.join(UPLOAD_DIR, f"{job_id}{ext}")
    with open(upload_path, "wb") as f:
        shutil.copyfileobj(answer_sheet.file, f)

    try:
        questions_list = json.loads(questions)
        model_answers_list = json.loads(model_answers)
        marks_list = json.loads(marks)
        rubrics_list = json.loads(rubrics)
        if not rubrics_list:
            rubrics_list = [""] * len(questions_list)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in form fields")

    if not (len(questions_list) == len(model_answers_list) == len(marks_list)):
        raise HTTPException(status_code=400,
            detail="questions, model_answers and marks must have same length")

    extracted_text = extract_answer_text(upload_path, is_pdf, job_id)
    if not extracted_text or extracted_text.startswith("ERROR"):
        raise HTTPException(status_code=500, detail="Could not extract text from answer sheet")

    segments = segment_for_evaluation(extracted_text, questions_list)
    results = []
    total_score = 0
    total_marks = sum(marks_list)

    for i, (question, model_answer, max_marks, rubric) in enumerate(
        zip(questions_list, model_answers_list, marks_list, rubrics_list)
    ):
        student_answer = segments[i] if i < len(segments) else ""

        # Parse diagram info from rubric
        has_diagram = False
        diagram_description = ""
        diagram_marks = 0
        clean_rubric = rubric

        if rubric and "diagram:" in rubric.lower():
            has_diagram = True
            dm = re.search(r'diagram_marks:\s*(\d+)', rubric, re.IGNORECASE)
            diagram_marks = int(dm.group(1)) if dm else round(max_marks * 0.3)
            dd = re.search(r'diagram:\s*(.+?)(?:\s+diagram_marks:|$)',
                           rubric, re.IGNORECASE | re.DOTALL)
            diagram_description = dd.group(1).strip() if dd else ""
            clean_rubric = re.sub(r'diagram:.*$', '', rubric,
                                  flags=re.IGNORECASE | re.DOTALL).strip()
            total_marks += diagram_marks

        if not student_answer.strip():
            results.append({
                "question_number": i + 1,
                "question": question,
                "student_answer": "[No answer found]",
                "score": 0,
                "max_marks": max_marks + diagram_marks,
                "percentage": 0,
                "feedback": "No answer was detected for this question.",
                "method": "none",
                "concepts_present": "",
                "concepts_missing": "All concepts missing",
                "factual_errors": "N/A",
                "justification": "No answer provided",
                "has_diagram": False,
                "factcheck": {"verdict": "N/A", "issues": "N/A", "confidence": "N/A"}
            })
            continue

        eval_result = evaluate_answer(
            question, student_answer, model_answer, max_marks, clean_rubric,
            has_diagram=has_diagram,
            diagram_description=diagram_description,
            diagram_marks=diagram_marks,
            image_path=upload_path if has_diagram else None
        )
        eval_result["question_number"] = i + 1
        eval_result["student_answer"] = student_answer
        results.append(eval_result)
        total_score += eval_result["score"]

    pdf_path = os.path.join(OUTPUT_DIR, f"report_{job_id}.pdf")
    generate_pdf(job_id, results, total_score, total_marks, pdf_path)

    return {
        "job_id": job_id,
        "total_score": total_score,
        "total_marks": total_marks,
        "percentage": round((total_score / total_marks) * 100, 1) if total_marks > 0 else 0,
        "extracted_text": extracted_text[:1000],
        "results": results,
        "pdf_report": f"/report/{job_id}"
    }


@router.post("/batch-evaluate")
async def batch_evaluate(
    background_tasks: BackgroundTasks,
    answer_sheets_zip: UploadFile = File(...),
    questions: str = Form(default="[]"),
    model_answers: str = Form(default="[]"),
    marks: str = Form(default="[]"),
    rubrics: str = Form(default="[]"),
    question_paper_text: str = Form(default=""),
    total_marks: int = Form(default=100),
    mode: str = Form(default="manual")
):
    if not answer_sheets_zip.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Please upload a ZIP file")

    batch_id = str(uuid.uuid4())[:8]
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    zip_path = os.path.join(UPLOAD_DIR, f"batch_{batch_id}.zip")
    with open(zip_path, "wb") as f:
        shutil.copyfileobj(answer_sheets_zip.file, f)

    extract_dir = os.path.join(UPLOAD_DIR, f"batch_{batch_id}_files")
    try:
        students = extract_zip(zip_path, extract_dir)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not extract ZIP: {str(e)}")

    if not students:
        raise HTTPException(status_code=400,
            detail="No valid image or PDF files found in ZIP")

    try:
        questions_list = json.loads(questions) if questions else []
        model_answers_list = json.loads(model_answers) if model_answers else []
        marks_list = json.loads(marks) if marks else []
        rubrics_list = json.loads(rubrics) if rubrics else []
        if not rubrics_list:
            rubrics_list = [""] * len(questions_list)
    except:
        questions_list = []
        model_answers_list = []
        marks_list = []
        rubrics_list = []

    batch_jobs[batch_id] = {
        "status": "processing",
        "total": len(students),
        "completed": 0,
        "results": [],
        "errors": []
    }

    background_tasks.add_task(
        run_batch, batch_id, students, mode,
        questions_list, model_answers_list, marks_list, rubrics_list,
        question_paper_text, total_marks
    )

    return {
        "batch_id": batch_id,
        "total_students": len(students),
        "student_names": [s["student_name"] for s in students],
        "message": f"Batch evaluation started for {len(students)} students"
    }


@router.get("/batch-status/{batch_id}")
def batch_status(batch_id: str):
    if batch_id not in batch_jobs:
        raise HTTPException(status_code=404, detail="Batch job not found")
    job = batch_jobs[batch_id]
    return {
        "batch_id": batch_id,
        "status": job["status"],
        "total": job["total"],
        "completed": job["completed"],
        "progress_pct": round((job["completed"] / job["total"]) * 100) if job["total"] > 0 else 0,
        "results": job["results"] if job["status"] == "done" else [],
        "class_stats": job.get("class_stats", {}),
        "errors": job["errors"]
    }


@router.get("/batch-csv/{batch_id}")
def batch_csv(batch_id: str):
    csv_path = os.path.join(OUTPUT_DIR, f"batch_{batch_id}.csv")
    if not os.path.exists(csv_path):
        raise HTTPException(status_code=404, detail="CSV not ready yet")
    return FileResponse(csv_path, media_type="text/csv",
                        filename=f"class_results_{batch_id}.csv")


@router.get("/report/{job_id}")
def get_report(job_id: str):
    pdf_path = os.path.join(OUTPUT_DIR, f"report_{job_id}.pdf")
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(pdf_path, media_type="application/pdf",
                        filename=f"evaluation_{job_id}.pdf")


# ── Background batch runner ─────────────────────────────────────────────────────

def run_batch(batch_id, students, mode, questions_list, model_answers_list,
              marks_list, rubrics_list, question_paper_text, total_marks):
    job = batch_jobs[batch_id]
    all_results = []

    for student in students:
        try:
            student_name = student["student_name"]
            file_path = student["file_path"]
            is_pdf = file_path.lower().endswith(".pdf")
            job_id = str(uuid.uuid4())[:8]

            print(f"[Batch] Evaluating {student_name}...")

            extracted_text = extract_answer_text(
                file_path, is_pdf, f"batch_{batch_id}_{job_id}")

            if not extracted_text or extracted_text.startswith("ERROR"):
                raise Exception("HTR failed")

            if mode == "pdf":
                prompt = f"""You are evaluating a student answer sheet.

QUESTION PAPER AND MARKING SCHEME:
{question_paper_text[:2000]}

STUDENT: {student_name}
STUDENT ANSWER SHEET:
{extracted_text[:2000]}

TOTAL MARKS: {total_marks}

Note: Student may have answered out of order. Evaluate by content not order.

Respond in EXACTLY this format:
STUDENT_PERFORMANCE: what student got right and what was missing
TOTAL_SCORE: [number]/{total_marks}
JUSTIFICATION: explain marks awarded
FEEDBACK: 2-3 sentences of constructive feedback"""

                response = chat(REASONING_MODEL, prompt)
                unload_model(REASONING_MODEL)
                total_score, justification, performance, feedback, _ = parse_eval_response(
                    response, total_marks)
                percentage = round((total_score / total_marks) * 100, 1) if total_marks > 0 else 0

                results = [{
                    "question_number": 1,
                    "question": "Full exam evaluation",
                    "student_answer": extracted_text[:300],
                    "answer_type": "long",
                    "score": total_score,
                    "max_marks": total_marks,
                    "percentage": percentage,
                    "concepts_present": performance,
                    "concepts_missing": "",
                    "factual_errors": "None",
                    "justification": justification,
                    "feedback": feedback,
                    "method": "chain_of_thought_reasoning",
                    "has_diagram": False,
                    "factcheck": {"verdict": "N/A", "issues": "N/A", "confidence": "N/A"}
                }]
                total_score_final = total_score
                total_marks_final = total_marks

            else:
                segments = segment_for_evaluation(extracted_text, questions_list)
                results = []
                total_score_final = 0
                total_marks_final = sum(marks_list) if marks_list else total_marks

                for i, (question, model_answer, max_marks, rubric) in enumerate(
                    zip(questions_list, model_answers_list, marks_list, rubrics_list)
                ):
                    student_answer = segments[i] if i < len(segments) else ""

                    has_diagram = False
                    diagram_description = ""
                    diagram_marks = 0
                    clean_rubric = rubric

                    if rubric and "diagram:" in rubric.lower():
                        has_diagram = True
                        dm = re.search(r'diagram_marks:\s*(\d+)', rubric, re.IGNORECASE)
                        diagram_marks = int(dm.group(1)) if dm else round(max_marks * 0.3)
                        dd = re.search(r'diagram:\s*(.+?)(?:\s+diagram_marks:|$)',
                                       rubric, re.IGNORECASE | re.DOTALL)
                        diagram_description = dd.group(1).strip() if dd else ""
                        clean_rubric = re.sub(r'diagram:.*$', '', rubric,
                                              flags=re.IGNORECASE | re.DOTALL).strip()
                        total_marks_final += diagram_marks

                    if not student_answer.strip():
                        results.append({
                            "question_number": i + 1,
                            "question": question,
                            "student_answer": "[No answer found]",
                            "score": 0,
                            "max_marks": max_marks + diagram_marks,
                            "percentage": 0,
                            "feedback": "No answer detected.",
                            "method": "none",
                            "concepts_present": "",
                            "concepts_missing": "All concepts missing",
                            "factual_errors": "N/A",
                            "justification": "No answer provided",
                            "has_diagram": False,
                            "factcheck": {"verdict": "N/A", "issues": "N/A", "confidence": "N/A"}
                        })
                        continue

                    eval_result = evaluate_answer(
                        question, student_answer, model_answer, max_marks, clean_rubric,
                        has_diagram=has_diagram,
                        diagram_description=diagram_description,
                        diagram_marks=diagram_marks,
                        image_path=file_path if has_diagram else None
                    )
                    eval_result["question_number"] = i + 1
                    eval_result["student_answer"] = student_answer
                    results.append(eval_result)
                    total_score_final += eval_result["score"]

                percentage = round(
                    (total_score_final / total_marks_final) * 100, 1) if total_marks_final > 0 else 0

            pdf_path = os.path.join(OUTPUT_DIR, f"report_{job_id}.pdf")
            generate_pdf(job_id, results, total_score_final, total_marks_final, pdf_path)

            all_results.append({
                "student_name": student_name,
                "job_id": job_id,
                "total_score": total_score_final,
                "total_marks": total_marks_final,
                "percentage": percentage,
                "grade": "PASS" if percentage >= 75 else "AVERAGE" if percentage >= 50 else "NEEDS IMPROVEMENT",
                "results": results
            })

            job["completed"] += 1
            job["results"] = all_results

        except Exception as e:
            print(f"[Batch] Error for {student.get('student_name', '?')}: {e}")
            job["errors"].append({
                "student": student.get("student_name", "?"),
                "error": str(e)
            })
            job["completed"] += 1

    q_labels = questions_list if questions_list else ["Full exam"]
    csv_path = os.path.join(OUTPUT_DIR, f"batch_{batch_id}.csv")
    results_to_csv(all_results, csv_path, q_labels)

    job["status"] = "done"
    job["class_stats"] = compute_class_stats(all_results)
    print(f"[Batch] {batch_id} complete — {len(all_results)} students evaluated")


# ── Shared helpers ──────────────────────────────────────────────────────────────

def parse_eval_response(response: str, total_marks: int):
    def extract_field(label, text, next_labels):
        pattern = label + r'(.*?)(?:' + '|'.join(next_labels) + r'|$)'
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return ""

    questions_found = extract_field("QUESTIONS_FOUND:", response,
        ["STUDENT_PERFORMANCE:", "TOTAL_SCORE:", "JUSTIFICATION:", "FEEDBACK:"])
    performance = extract_field("STUDENT_PERFORMANCE:", response,
        ["TOTAL_SCORE:", "JUSTIFICATION:", "FEEDBACK:"])
    justification = extract_field("JUSTIFICATION:", response,
        ["FEEDBACK:", "TOTAL_SCORE:"])
    feedback = extract_field("FEEDBACK:", response, [])

    total_score = 0
    score_patterns = [
        r'TOTAL_SCORE:\s*(\d+)\s*/\s*\d+',
        r'TOTAL_SCORE:\s*(\d+)',
        r'total score[:\s]+(\d+)',
        r'(\d+)\s*/\s*' + str(total_marks),
        r'scored?\s+(\d+)\s+(?:out\s+of\s+)?' + str(total_marks),
        r'award(?:ed|ing)?\s+(\d+)\s+marks?',
        r'score[:\s]+(\d+)',
    ]
    for pattern in score_patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            found = int(match.group(1))
            if 0 < found <= total_marks:
                total_score = found
                break

    return total_score, justification, performance, feedback, questions_found


def extract_answer_text(upload_path: str, is_pdf: bool, job_id: str) -> str:
    if is_pdf:
        page_dir = os.path.join(UPLOAD_DIR, f"{job_id}_pages")
        os.makedirs(page_dir, exist_ok=True)
        try:
            page_images = pdf_to_images(upload_path, page_dir)
        except Exception as e:
            return f"ERROR: PDF conversion failed: {str(e)}"
        all_text_parts = []
        for i, page_img in enumerate(page_images):
            try:
                preprocessed = preprocess_image(page_img)
            except:
                preprocessed = page_img
            page_text = extract_text(preprocessed)
            if not page_text.startswith("ERROR"):
                all_text_parts.append(page_text)
            print(f"[PDF] Page {i+1}/{len(page_images)} extracted")
        return "\n\n".join(all_text_parts)
    else:
        try:
            preprocessed_path = preprocess_image(upload_path)
        except Exception as e:
            return f"ERROR: Preprocessing failed: {str(e)}"
        return extract_text(preprocessed_path)