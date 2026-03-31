import React, { useState, useCallback, useEffect, useRef } from "react";
import { useDropzone } from "react-dropzone";
import toast, { Toaster } from "react-hot-toast";
import { Upload, Loader, Download, CheckCircle, FileText, Users, BarChart2, Wand2, Plus, Trash2 } from "lucide-react";
import axios from "axios";

const BASE_URL = "http://localhost:8000/api";
const DEFAULT_QUESTION = { question: "", modelAnswer: "", marks: 5, rubric: "" };

export default function BatchPage() {
  const [mode, setMode] = useState("manual");
  const [zipFile, setZipFile] = useState(null);
  const [questionPDF, setQuestionPDF] = useState(null);
  const [questions, setQuestions] = useState([{ ...DEFAULT_QUESTION }]);
  const [totalMarks, setTotalMarks] = useState(100);
  const [loading, setLoading] = useState(false);
  const [batchId, setBatchId] = useState(null);
  const [jobStatus, setJobStatus] = useState(null);
  const [parsingRubric, setParsingRubric] = useState(false);
  const pollRef = useRef(null);

  const onDropZip = useCallback((accepted) => { if (accepted[0]) setZipFile(accepted[0]); }, []);
  const onDropPDF = useCallback((accepted) => { if (accepted[0]) setQuestionPDF(accepted[0]); }, []);

  const { getRootProps: getZipProps, getInputProps: getZipInput, isDragActive: isDragZip } = useDropzone({
    onDrop: onDropZip, accept: { "application/zip": [".zip"], "application/x-zip-compressed": [".zip"] }, maxFiles: 1
  });

  const { getRootProps: getPDFProps, getInputProps: getPDFInput, isDragActive: isDragPDF } = useDropzone({
    onDrop: onDropPDF, accept: { "application/pdf": [".pdf"] }, maxFiles: 1
  });

  const addQuestion = () => setQuestions([...questions, { ...DEFAULT_QUESTION }]);
  const removeQuestion = (i) => setQuestions(questions.filter((_, idx) => idx !== i));
  const updateQuestion = (i, field, value) => {
    const updated = [...questions];
    updated[i][field] = value;
    setQuestions(updated);
  };

  const handleParseRubric = async () => {
    if (!questionPDF) return toast.error("Upload a question paper PDF first");
    setParsingRubric(true);
    try {
      const formData = new FormData();
      formData.append("rubric_file", questionPDF);
      const { data } = await axios.post(`${BASE_URL}/parse-rubric`, formData, { timeout: 120000 });
      if (data.questions?.length > 0) {
        setQuestions(data.questions.map(q => ({
          question: q.question || "",
          modelAnswer: q.model_answer || "",
          marks: q.marks || 5,
          rubric: q.rubric || ""
        })));
        toast.success(`Parsed ${data.questions.length} questions!`);
        setMode("manual");
      } else {
        toast.error("Could not parse questions");
      }
    } catch (err) {
      toast.error("Rubric parsing failed");
    } finally {
      setParsingRubric(false);
    }
  };

  const pollStatus = async (id) => {
    try {
      const { data } = await axios.get(`${BASE_URL}/batch-status/${id}`);
      setJobStatus(data);
      if (data.status === "done") {
        clearInterval(pollRef.current);
        setLoading(false);
        toast.success(`Batch complete! ${data.results.length} students evaluated.`);
      }
    } catch (err) {
      console.error("Poll error:", err);
    }
  };

  useEffect(() => {
    return () => clearInterval(pollRef.current);
  }, []);

  const handleSubmit = async () => {
    if (!zipFile) return toast.error("Please upload a ZIP file of answer sheets");
    if (mode === "manual" && questions.some(q => !q.question.trim() || !q.modelAnswer.trim()))
      return toast.error("Fill in all questions and model answers");

    setLoading(true);
    setJobStatus(null);

    try {
      const formData = new FormData();
      formData.append("answer_sheets_zip", zipFile);
      formData.append("mode", mode);

      if (mode === "manual") {
        formData.append("questions", JSON.stringify(questions.map(q => q.question)));
        formData.append("model_answers", JSON.stringify(questions.map(q => q.modelAnswer)));
        formData.append("marks", JSON.stringify(questions.map(q => parseInt(q.marks))));
        formData.append("rubrics", JSON.stringify(questions.map(q => q.rubric)));
      } else {
        if (!questionPDF) { toast.error("Upload question paper PDF"); setLoading(false); return; }
        const reader = new FileReader();
        const pdfText = await new Promise((res) => {
          reader.onload = () => res("");
          reader.readAsText(questionPDF);
        });
        formData.append("question_paper_text", pdfText);
        formData.append("total_marks", totalMarks.toString());
      }

      const { data } = await axios.post(`${BASE_URL}/batch-evaluate`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
        timeout: 30000
      });

      setBatchId(data.batch_id);
      toast.success(`Started! Evaluating ${data.total_students} students...`);

      pollRef.current = setInterval(() => pollStatus(data.batch_id), 5000);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Batch submission failed");
      setLoading(false);
    }
  };

  const pct = jobStatus ? jobStatus.progress_pct : 0;
  const stats = jobStatus?.class_stats;

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "32px 24px" }}>
      <Toaster position="top-right" />
      <h2 style={{ fontSize: 24, fontWeight: 700, marginBottom: 8 }}>Batch Evaluation</h2>
      <p style={{ color: "#94a3b8", marginBottom: 24 }}>Evaluate an entire class at once — upload a ZIP of answer sheets</p>

      {/* Mode toggle */}
      <div style={{ display: "flex", gap: 8, marginBottom: 24 }}>
        {[
          { id: "manual", icon: "✏️", title: "Manual Mode", desc: "Enter questions and answers" },
          { id: "pdf", icon: "📄", title: "PDF Mode", desc: "Upload question paper PDF" },
        ].map(m => (
          <div key={m.id} onClick={() => setMode(m.id)} style={{
            flex: 1, padding: "14px 18px", borderRadius: 10, cursor: "pointer",
            border: `1px solid ${mode === m.id ? "#3b82f6" : "#2d3748"}`,
            background: mode === m.id ? "#1e3a5f" : "#1a1f2e", transition: "all 0.2s"
          }}>
            <div style={{ fontSize: 14, fontWeight: 600, color: mode === m.id ? "#93c5fd" : "#e2e8f0", marginBottom: 3 }}>
              {m.icon} {m.title}
            </div>
            <div style={{ fontSize: 12, color: "#64748b" }}>{m.desc}</div>
          </div>
        ))}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, alignItems: "start" }}>

        {/* Left column */}
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>

          {/* ZIP upload */}
          <div className="card">
            <div style={{ fontWeight: 600, marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
              <Upload size={16} color="#3b82f6" /> Answer Sheets ZIP
            </div>
            <div {...getZipProps()} style={{
              border: `2px dashed ${isDragZip ? "#3b82f6" : zipFile ? "#22c55e" : "#2d3748"}`,
              borderRadius: 10, cursor: "pointer", transition: "all 0.2s",
              background: isDragZip ? "#1e3a5f" : "transparent",
              display: "flex", flexDirection: "column", alignItems: "center",
              justifyContent: "center", minHeight: 130, padding: 20
            }}>
              <input {...getZipInput()} />
              {zipFile ? (
                <div style={{ textAlign: "center" }}>
                  <CheckCircle size={32} color="#22c55e" style={{ margin: "0 auto 8px" }} />
                  <div style={{ fontSize: 13, color: "#22c55e", fontWeight: 500 }}>{zipFile.name}</div>
                  <div style={{ fontSize: 11, color: "#64748b", marginTop: 3 }}>
                    {(zipFile.size / 1024 / 1024).toFixed(2)} MB · Click to change
                  </div>
                </div>
              ) : (
                <div style={{ textAlign: "center" }}>
                  <Upload size={32} color="#64748b" style={{ margin: "0 auto 8px" }} />
                  <div style={{ fontSize: 13, color: "#94a3b8" }}>Drop ZIP file here</div>
                  <div style={{ fontSize: 11, color: "#64748b", marginTop: 3 }}>
                    Name files as student name/roll number (e.g. John_101.jpg)
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* PDF mode — question paper */}
          {mode === "pdf" && (
            <div className="card">
              <div style={{ fontWeight: 600, marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
                <FileText size={16} color="#8b5cf6" /> Question Paper PDF
              </div>
              <div {...getPDFProps()} style={{
                border: `2px dashed ${isDragPDF ? "#8b5cf6" : questionPDF ? "#8b5cf6" : "#2d3748"}`,
                borderRadius: 10, cursor: "pointer", transition: "all 0.2s",
                background: isDragPDF ? "#1e1a3a" : "transparent",
                display: "flex", flexDirection: "column", alignItems: "center",
                justifyContent: "center", minHeight: 100, padding: 16
              }}>
                <input {...getPDFInput()} />
                {questionPDF ? (
                  <div style={{ textAlign: "center" }}>
                    <FileText size={28} color="#8b5cf6" style={{ margin: "0 auto 8px" }} />
                    <div style={{ fontSize: 13, color: "#8b5cf6", fontWeight: 500 }}>{questionPDF.name}</div>
                  </div>
                ) : (
                  <div style={{ textAlign: "center" }}>
                    <FileText size={28} color="#64748b" style={{ margin: "0 auto 8px" }} />
                    <div style={{ fontSize: 13, color: "#94a3b8" }}>Drop question paper PDF</div>
                  </div>
                )}
              </div>
              <div style={{ marginTop: 12 }}>
                <label>Total Marks</label>
                <input type="number" value={totalMarks} min={1} max={500}
                  onChange={e => setTotalMarks(parseInt(e.target.value) || 100)}
                  style={{ marginTop: 6 }} />
              </div>
            </div>
          )}

          {/* Run button */}
          <button className="btn btn-primary" style={{
            width: "100%", padding: "14px", fontSize: 15,
            display: "flex", alignItems: "center", justifyContent: "center", gap: 8
          }} onClick={handleSubmit} disabled={loading}>
            {loading
              ? <><Loader size={16} style={{ animation: "spin 1s linear infinite" }} /> Processing...</>
              : <><Users size={16} /> Start Batch Evaluation</>}
          </button>

          {/* CSV download */}
          {jobStatus?.status === "done" && (
            <a href={`${BASE_URL}/batch-csv/${batchId}`} target="_blank" rel="noreferrer">
              <button className="btn btn-secondary" style={{
                width: "100%", display: "flex", alignItems: "center", justifyContent: "center", gap: 8
              }}>
                <Download size={15} /> Download Class Results CSV
              </button>
            </a>
          )}
        </div>

        {/* Right column */}
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {mode === "manual" ? (
            <>
              <div style={{ fontWeight: 600, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <span>Questions & Marking Scheme</span>
                <div style={{ display: "flex", gap: 8 }}>
                  {questionPDF && (
                    <button style={{
                      padding: "6px 12px", fontSize: 12, display: "flex", alignItems: "center", gap: 4,
                      background: "#1e1a3a", border: "1px solid #8b5cf6", color: "#a78bfa",
                      borderRadius: 6, cursor: "pointer"
                    }} onClick={handleParseRubric} disabled={parsingRubric}>
                      {parsingRubric ? <Loader size={12} style={{ animation: "spin 1s linear infinite" }} /> : <Wand2 size={12} />}
                      Auto-fill
                    </button>
                  )}
                  <button className="btn btn-secondary"
                    style={{ padding: "6px 12px", fontSize: 12, display: "flex", alignItems: "center", gap: 4 }}
                    onClick={addQuestion}>
                    <Plus size={13} /> Add
                  </button>
                </div>
              </div>
              {!questionPDF && (
                <div style={{ fontSize: 12, color: "#64748b", padding: "8px 12px", background: "#1a1f2e", borderRadius: 8 }}>
                  💡 Tip: Drop a question paper PDF in the left panel to auto-fill questions
                  <div {...getPDFProps()} style={{ display: "inline" }}>
                    <input {...getPDFInput()} />
                  </div>
                </div>
              )}
              {questions.map((q, i) => (
                <div key={i} className="card" style={{ padding: 16 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                    <span style={{ fontSize: 13, fontWeight: 600, color: "#3b82f6" }}>Q{i + 1}</span>
                    {questions.length > 1 && (
                      <button onClick={() => removeQuestion(i)}
                        style={{ background: "none", border: "none", cursor: "pointer", color: "#ef4444" }}>
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    <div><label>Question</label>
                      <input value={q.question} onChange={e => updateQuestion(i, "question", e.target.value)} placeholder="Enter question text" /></div>
                    <div><label>Model Answer</label>
                      <textarea value={q.modelAnswer} onChange={e => updateQuestion(i, "modelAnswer", e.target.value)}
                        placeholder="Enter expected answer" rows={2} style={{ resize: "vertical" }} /></div>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 2fr", gap: 8 }}>
                      <div><label>Max Marks</label>
                        <input type="number" value={q.marks} min={1} max={100}
                          onChange={e => updateQuestion(i, "marks", e.target.value)} /></div>
                      <div><label>Rubric (optional)</label>
                        <input value={q.rubric} onChange={e => updateQuestion(i, "rubric", e.target.value)}
                          placeholder="e.g. 2 marks for definition" /></div>
                    </div>
                  </div>
                </div>
              ))}
            </>
          ) : (
            <div className="card" style={{ padding: 24 }}>
              <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: "#8b5cf6" }}>📄 PDF Mode</div>
              <div style={{ fontSize: 13, color: "#94a3b8", lineHeight: 1.8 }}>
                Upload the question paper PDF and ZIP of answer sheets.<br />
                The AI evaluates each student against the question paper automatically.
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Progress */}
      {jobStatus && (
        <div style={{ marginTop: 24 }}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
            <span style={{ fontSize: 13, fontWeight: 600 }}>
              {jobStatus.status === "done" ? "✓ Complete" : `Evaluating... ${jobStatus.completed}/${jobStatus.total} students`}
            </span>
            <span style={{ fontSize: 13, color: "#64748b" }}>{pct}%</span>
          </div>
          <div style={{ height: 8, background: "#1a1f2e", borderRadius: 4, overflow: "hidden" }}>
            <div style={{
              height: "100%", width: `${pct}%`,
              background: jobStatus.status === "done" ? "#22c55e" : "#3b82f6",
              transition: "width 0.5s", borderRadius: 4
            }} />
          </div>

          {/* Class stats */}
          {stats && jobStatus.status === "done" && (
            <div style={{ marginTop: 20 }}>
              <div style={{ fontWeight: 600, fontSize: 15, marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
                <BarChart2 size={16} color="#3b82f6" /> Class Statistics
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10, marginBottom: 16 }}>
                {[
                  { label: "Students", value: stats.total_students },
                  { label: "Average Score", value: `${stats.average_score}/${stats.total_marks}` },
                  { label: "Average %", value: `${stats.average_percentage}%` },
                  { label: "Highest", value: `${stats.highest_score}/${stats.total_marks}` },
                  { label: "Lowest", value: `${stats.lowest_score}/${stats.total_marks}` },
                  { label: "Pass", value: stats.pass_count, color: "#22c55e" },
                  { label: "Average", value: stats.average_count, color: "#f59e0b" },
                  { label: "Fail", value: stats.fail_count, color: "#ef4444" },
                ].map((s, i) => (
                  <div key={i} className="card" style={{ padding: "12px 14px", textAlign: "center" }}>
                    <div style={{ fontSize: 20, fontWeight: 700, color: s.color || "#e2e8f0" }}>{s.value}</div>
                    <div style={{ fontSize: 11, color: "#64748b", marginTop: 2 }}>{s.label}</div>
                  </div>
                ))}
              </div>

              {/* Student results table */}
              <div style={{ background: "#1a1f2e", borderRadius: 10, overflow: "hidden", border: "1px solid #2d3748" }}>
                <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr 1fr 1fr", padding: "10px 16px", background: "#1e2435", fontSize: 11, color: "#64748b", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  <span>Student</span><span style={{ textAlign: "center" }}>Score</span>
                  <span style={{ textAlign: "center" }}>%</span>
                  <span style={{ textAlign: "center" }}>Grade</span>
                  <span style={{ textAlign: "center" }}>Report</span>
                </div>
                {jobStatus.results.map((r, i) => {
                  const gradeColor = r.grade === "PASS" ? "#22c55e" : r.grade === "AVERAGE" ? "#f59e0b" : "#ef4444";
                  return (
                    <div key={i} style={{
                      display: "grid", gridTemplateColumns: "2fr 1fr 1fr 1fr 1fr",
                      padding: "10px 16px", borderTop: "1px solid #2d3748",
                      fontSize: 13, alignItems: "center",
                      background: i % 2 === 0 ? "transparent" : "#1e2435"
                    }}>
                      <span style={{ fontWeight: 500 }}>{r.student_name}</span>
                      <span style={{ textAlign: "center" }}>{r.total_score}/{r.total_marks}</span>
                      <span style={{ textAlign: "center" }}>{r.percentage}%</span>
                      <span style={{ textAlign: "center", color: gradeColor, fontWeight: 500, fontSize: 11 }}>{r.grade}</span>
                      <span style={{ textAlign: "center" }}>
                        <a href={`${BASE_URL}/report/${r.job_id}`} target="_blank" rel="noreferrer"
                          style={{ color: "#3b82f6", fontSize: 11 }}>PDF</a>
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Errors */}
          {jobStatus.errors?.length > 0 && (
            <div style={{ marginTop: 12, padding: "10px 14px", background: "#1a0a0a", border: "1px solid #7f1d1d", borderRadius: 8 }}>
              <div style={{ fontSize: 12, color: "#ef4444", marginBottom: 6 }}>⚠ Errors ({jobStatus.errors.length})</div>
              {jobStatus.errors.map((e, i) => (
                <div key={i} style={{ fontSize: 11, color: "#94a3b8" }}>{e.student}: {e.error}</div>
              ))}
            </div>
          )}
        </div>
      )}

      <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}