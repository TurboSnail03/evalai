from fpdf import FPDF
import datetime
import unicodedata
import re


def sanitize(text: str, limit: int = 3000) -> str:
    if not text:
        return ""
    text = str(text)
    text = re.sub(r'\\\[.*?\\\]', ' ', text, flags=re.DOTALL)
    text = re.sub(r'\\\(.*?\\\)', ' ', text, flags=re.DOTALL)
    text = re.sub(r'\$\$.*?\$\$', ' ', text, flags=re.DOTALL)
    text = re.sub(r'\$.*?\$', ' ', text, flags=re.DOTALL)
    text = re.sub(r'\\[a-zA-Z]+\{[^}]*\}', ' ', text, flags=re.DOTALL)
    text = re.sub(r'\\[a-zA-Z]+', ' ', text)
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'__(.*?)__', r'\1', text)
    text = re.sub(r'_(.*?)_', r'\1', text)
    text = re.sub(r'#{1,6}\s+', '', text)
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'`(.*?)`', r'\1', text)
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
    text = re.sub(r'\*\*', '', text)
    text = re.sub(r'\*', '', text)
    text = re.sub(r'\bSubtitle:\s*', '', text)
    text = re.sub(r'\bTitle:\s*', '', text)
    text = re.sub(r'\bBody Text:\s*', '', text)
    text = re.sub(r'---+', ' ', text)
    replacements = {
        "\u03a3": "Sigma", "\u2211": "sum", "\u03c0": "pi",
        "\u221e": "infinity", "\u2265": ">=", "\u2264": "<=",
        "\u2260": "!=", "\u00b0": "deg", "\u00b2": "^2", "\u00b3": "^3",
        "\u03b1": "alpha", "\u03b2": "beta", "\u03b3": "gamma",
        "\u221a": "sqrt", "\u222b": "integral",
        "\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u2026": "...",
        "\u2192": "->", "\u2190": "<-", "\u2194": "<->",
        "\u00d7": "x", "\u00f7": "/", "\u00b1": "+/-",
        "\u03a9": "Omega", "\u03bb": "lambda", "\u03bc": "mu",
        "\u03b4": "delta", "\u03b5": "epsilon", "\u0394": "Delta",
        "\u03b8": "theta", "\u03c6": "phi", "\u03a0": "Pi",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    result = []
    for ch in text:
        try:
            ch.encode("latin-1")
            result.append(ch)
        except UnicodeEncodeError:
            norm = unicodedata.normalize("NFKD", ch)
            asc = norm.encode("ascii", "ignore").decode("ascii")
            result.append(asc if asc else " ")
    text = re.sub(r'\s+', ' ', "".join(result)).strip()
    return text[:limit]


class EvalReport(FPDF):
    def __init__(self):
        super().__init__()
        self.set_margins(20, 15, 20)
        self.set_auto_page_break(auto=True, margin=20)

    def header(self):
        self.set_fill_color(30, 80, 160)
        self.rect(0, 0, 210, 14, 'F')
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(255, 255, 255)
        self.set_y(3)
        self.cell(0, 8, "EvalAI  |  Automated Answer Evaluation System", align="C")
        self.set_text_color(0, 0, 0)
        self.ln(14)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(150, 150, 150)
        self.set_fill_color(245, 245, 245)
        self.rect(0, self.get_y() - 2, 210, 14, 'F')
        self.cell(0, 8,
            f"EvalAI Evaluation Report  |  Generated {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}  |  Page {self.page_no()}",
            align="C")
        self.set_text_color(0, 0, 0)

    def section_title(self, text):
        self.set_font("Helvetica", "B", 9)
        self.set_fill_color(240, 244, 255)
        self.set_text_color(30, 80, 160)
        self.set_draw_color(30, 80, 160)
        self.set_line_width(0.3)
        self.cell(0, 7, f"  {text}", border="L", fill=True, ln=True)
        self.set_text_color(0, 0, 0)
        self.set_draw_color(0, 0, 0)
        self.set_line_width(0.2)
        self.ln(2)

    def key_value(self, label, value, label_w=45):
        cw = self.w - self.l_margin - self.r_margin
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(80, 80, 80)
        self.cell(label_w, 6, label, ln=False)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(30, 30, 30)
        self.multi_cell(cw - label_w, 6, value)

    def score_bar(self, score, max_marks):
        pct = (score / max_marks * 100) if max_marks > 0 else 0
        cw = self.w - self.l_margin - self.r_margin
        self.set_fill_color(220, 220, 220)
        self.rect(self.l_margin, self.get_y(), cw, 5, 'F')
        if pct >= 75:
            self.set_fill_color(34, 197, 94)
        elif pct >= 50:
            self.set_fill_color(245, 158, 11)
        else:
            self.set_fill_color(239, 68, 68)
        fill_w = cw * pct / 100
        if fill_w > 0:
            self.rect(self.l_margin, self.get_y(), fill_w, 5, 'F')
        self.set_font("Helvetica", "", 7)
        self.set_text_color(80, 80, 80)
        self.set_xy(self.l_margin, self.get_y())
        self.cell(cw, 5, f"  {round(pct, 1)}%", ln=False)
        self.ln(8)
        self.set_text_color(0, 0, 0)


def generate_pdf(job_id: str, results: list,
                 total_score: int, total_marks: int, output_path: str):
    pdf = EvalReport()
    pdf.add_page()
    cw = pdf.w - pdf.l_margin - pdf.r_margin
    percentage = round((total_score / total_marks) * 100, 1) if total_marks > 0 else 0

    if percentage >= 75:
        grade, grade_rgb = "PASS", (0, 140, 0)
    elif percentage >= 50:
        grade, grade_rgb = "AVERAGE", (180, 100, 0)
    else:
        grade, grade_rgb = "NEEDS IMPROVEMENT", (190, 0, 0)

    # Title
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(30, 80, 160)
    pdf.cell(0, 10, "Evaluation Report", ln=True, align="C")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 6,
        f"Job ID: {job_id}  |  {datetime.datetime.now().strftime('%B %d, %Y  %H:%M')}",
        ln=True, align="C")
    pdf.ln(5)

    # Summary card
    card_h = 30
    pdf.set_fill_color(245, 248, 255)
    pdf.set_draw_color(180, 200, 240)
    pdf.set_line_width(0.3)
    pdf.rect(pdf.l_margin, pdf.get_y(), cw, card_h, 'DF')
    y_card = pdf.get_y() + 5
    col_w = cw / 3

    pdf.set_xy(pdf.l_margin, y_card)
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(30, 80, 160)
    pdf.cell(col_w, 10, f"{total_score}/{total_marks}", align="C", ln=False)
    pdf.set_xy(pdf.l_margin + col_w, y_card)
    pdf.cell(col_w, 10, f"{percentage}%", align="C", ln=False)
    pdf.set_xy(pdf.l_margin + col_w * 2, y_card)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(*grade_rgb)
    pdf.cell(col_w, 10, grade, align="C", ln=False)

    pdf.set_xy(pdf.l_margin, y_card + 13)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(col_w, 6, "Total Score", align="C", ln=False)
    pdf.cell(col_w, 6, "Percentage", align="C", ln=False)
    pdf.cell(col_w, 6, "Grade", align="C", ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(card_h - 4)

    # One score bar under summary only
    pdf.score_bar(total_score, total_marks)

    # Per-question results
    for r in results:
        q_num = r.get("question_number", 1)
        question = sanitize(r.get("question", ""), limit=120)
        score = r.get("score", 0)
        max_m = r.get("max_marks", 0)
        answer_type = r.get("answer_type", "long")
        student_answer = sanitize(r.get("student_answer", ""), limit=3000)
        concepts_present = sanitize(r.get("concepts_present", ""), limit=1000)
        concepts_missing = sanitize(r.get("concepts_missing", ""), limit=1000)
        factual_errors = sanitize(r.get("factual_errors", ""), limit=500)
        justification = sanitize(r.get("justification", ""), limit=1000)
        feedback = sanitize(r.get("feedback", ""), limit=4000)
        factcheck = r.get("factcheck", {})
        similarity = r.get("similarity")

        q_pct = (score / max_m * 100) if max_m > 0 else 0
        q_grade_rgb = (0, 140, 0) if q_pct >= 75 else (180, 100, 0) if q_pct >= 50 else (190, 0, 0)

        # Question header — no score bar here, only in summary
        pdf.set_fill_color(30, 80, 160)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(cw - 25, 8, f"  Q{q_num}:  {question[:90]}", fill=True, ln=False)
        pdf.set_fill_color(*q_grade_rgb)
        pdf.cell(25, 8, f"{score}/{max_m}  ", fill=True, align="R", ln=True)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(3)

        # Method label
        method_label = "Short Answer - Embedding Similarity" if answer_type == "short" else "Long Answer - Chain-of-Thought Reasoning"
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 5, f"  Evaluation method: {method_label}", ln=True)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(3)

        # Student answer
        if student_answer and student_answer != "[No answer found]":
            pdf.section_title("Student Answer (Extracted by HTR)")
            pdf.set_fill_color(250, 250, 252)
            pdf.set_draw_color(200, 210, 230)
            pdf.set_line_width(0.2)
            pdf.set_font("Helvetica", "", 9)
            pdf.multi_cell(cw, 5.5, student_answer, fill=True, border=1)
            pdf.ln(3)

        # Short answer similarity
        if answer_type == "short" and similarity is not None:
            sim_pct = round(float(similarity) * 100, 1)
            pdf.key_value("Similarity:", f"{sim_pct}% (cosine similarity against model answer)")
            pdf.ln(2)

        # Long answer CoT fields
        if answer_type == "long":
            # Student performance / concepts present
            cp = concepts_present
            if not cp or cp in ("N/A", ""):
                cp = sanitize(r.get("student_performance", ""), limit=1000)
            if cp and cp not in ("N/A", ""):
                pdf.section_title("Student Performance Summary")
                pdf.set_fill_color(240, 255, 245)
                pdf.set_draw_color(34, 197, 94)
                pdf.set_line_width(0.3)
                pdf.set_font("Helvetica", "", 9)
                pdf.set_text_color(20, 100, 50)
                pdf.multi_cell(cw, 5.5, cp, fill=True, border="L")
                pdf.set_text_color(0, 0, 0)
                pdf.ln(3)

            if concepts_missing and concepts_missing not in ("N/A", "", "All concepts missing"):
                pdf.section_title("Concepts Missing")
                pdf.set_fill_color(255, 245, 245)
                pdf.set_draw_color(239, 68, 68)
                pdf.set_line_width(0.3)
                pdf.set_font("Helvetica", "", 9)
                pdf.set_text_color(150, 30, 30)
                pdf.multi_cell(cw, 5.5, concepts_missing, fill=True, border="L")
                pdf.set_text_color(0, 0, 0)
                pdf.ln(3)

            if factual_errors and factual_errors not in ("None", "N/A", ""):
                pdf.section_title("Factual Errors Detected")
                pdf.set_fill_color(255, 248, 235)
                pdf.set_draw_color(245, 158, 11)
                pdf.set_line_width(0.3)
                pdf.set_font("Helvetica", "", 9)
                pdf.set_text_color(120, 70, 0)
                pdf.multi_cell(cw, 5.5, factual_errors, fill=True, border="L")
                pdf.set_text_color(0, 0, 0)
                pdf.ln(3)

            if justification and justification not in ("N/A", ""):
                pdf.section_title("Grading Justification (AI Reasoning Trace)")
                pdf.set_font("Helvetica", "", 9)
                pdf.set_text_color(50, 50, 50)
                pdf.multi_cell(cw, 5.5, justification)
                pdf.set_text_color(0, 0, 0)
                pdf.ln(3)

        # Feedback
        if feedback and feedback not in ("N/A", ""):
            pdf.section_title("AI-Generated Student Feedback")
            pdf.set_fill_color(235, 245, 255)
            pdf.set_draw_color(30, 80, 160)
            pdf.set_line_width(0.3)
            pdf.set_font("Helvetica", "I", 9)
            pdf.set_text_color(20, 60, 140)
            pdf.multi_cell(cw, 5.5, f'"{feedback}"', fill=True, border="L")
            pdf.set_text_color(0, 0, 0)
            pdf.ln(3)

        # Fact check
        if factcheck.get("verdict") not in (None, "N/A", ""):
            verdict = sanitize(factcheck.get("verdict", ""))
            confidence = sanitize(factcheck.get("confidence", ""))
            fc_color = (0, 120, 0) if verdict == "PASS" else (180, 0, 0)
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*fc_color)
            pdf.cell(0, 5, f"Fact Verification: {verdict}  |  Confidence: {confidence}", ln=True)
            pdf.set_text_color(0, 0, 0)

        pdf.ln(5)
        pdf.set_draw_color(200, 200, 200)
        pdf.set_line_width(0.3)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(5)

    # Disclaimer
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(150, 150, 150)
    pdf.multi_cell(0, 5,
        "This report was generated automatically by EvalAI using a multi-agent AI evaluation pipeline. "
        "Scores are based on semantic similarity and chain-of-thought reasoning. "
        "Results should be reviewed by a qualified educator before use in formal assessment.",
        align="C")

    pdf.output(output_path)