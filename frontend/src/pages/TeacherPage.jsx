import React, { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import toast, { Toaster } from "react-hot-toast";
import { Upload, Plus, Trash2, Loader, Download, CheckCircle, FileText, Wand2 } from "lucide-react";
import { evaluateAnswerSheet, evaluateWithPDF, parseRubric, getReportUrl } from "../api";
import ResultsPanel from "../components/ResultsPanel";

const DEFAULT_QUESTION = {
  question: "", modelAnswer: "", marks: 5, rubric: "",
  hasDiagram: false, diagramDescription: "", diagramMarks: 3
};

export default function TeacherPage() {
  const [mode, setMode] = useState("manual");
  const [file, setFile] = useState(null);
  const [questionPDF, setQuestionPDF] = useState(null);
  const [questions, setQuestions] = useState([{ ...DEFAULT_QUESTION }]);
  const [totalMarks, setTotalMarks] = useState(100);
  const [loading, setLoading] = useState(false);
  const [parsingRubric, setParsingRubric] = useState(false);
  const [results, setResults] = useState(null);
  const [stage, setStage] = useState("");

  const onDropAnswer = useCallback((accepted) => { if (accepted[0]) setFile(accepted[0]); }, []);
  const onDropQP = useCallback((accepted) => { if (accepted[0]) setQuestionPDF(accepted[0]); }, []);

  const { getRootProps: getAnswerProps, getInputProps: getAnswerInput, isDragActive: isDragAnswer } = useDropzone({
    onDrop: onDropAnswer,
    accept: { "image/*": [".jpg", ".jpeg", ".png"], "application/pdf": [".pdf"] },
    maxFiles: 1
  });

  const { getRootProps: getQPProps, getInputProps: getQPInput, isDragActive: isDragQP } = useDropzone({
    onDrop: onDropQP, accept: { "application/pdf": [".pdf"] }, maxFiles: 1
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
      const data = await parseRubric(questionPDF);
      if (data.questions?.length > 0) {
        setQuestions(data.questions.map(q => ({
          ...DEFAULT_QUESTION,
          question: q.question || "",
          modelAnswer: q.model_answer || "",
          marks: q.marks || 5,
          rubric: q.rubric || ""
        })));
        toast.success(`Auto-filled ${data.questions.length} questions from PDF!`);
      } else {
        toast.error("Could not parse questions from PDF");
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || "PDF parsing failed");
    } finally {
      setParsingRubric(false);
    }
  };

  const handleSubmit = async () => {
    if (!file) return toast.error("Please upload an answer sheet");
    if (mode === "pdf") {
      if (!questionPDF) return toast.error("Please upload the question paper PDF");
    } else {
      if (questions.some(q => !q.question.trim() || !q.modelAnswer.trim()))
        return toast.error("Fill in all questions and model answers");
    }

    setLoading(true);
    setResults(null);

    const stages = [
      "Preprocessing answer sheet...",
      "Extracting handwritten text (HTR)...",
      "Segmenting answers by question...",
      "Evaluating with AI agents...",
      "Analysing diagrams...",
      "Generating feedback...",
      "Creating PDF report...",
    ];

    let si = 0;
    setStage(stages[0]);
    const interval = setInterval(() => {
      si = Math.min(si + 1, stages.length - 1);
      setStage(stages[si]);
    }, 12000);

    try {
      let data;
      if (mode === "pdf") {
        const formData = new FormData();
        formData.append("answer_sheet", file);
        formData.append("question_paper", questionPDF);
        formData.append("total_marks", totalMarks.toString());
        data = await evaluateWithPDF(formData);
      } else {
        const formData = new FormData();
        formData.append("answer_sheet", file);
        formData.append("questions", JSON.stringify(questions.map(q => q.question)));
        formData.append("model_answers", JSON.stringify(questions.map(q => q.modelAnswer)));
        formData.append("marks", JSON.stringify(questions.map(q => parseInt(q.marks))));
        formData.append("rubrics", JSON.stringify(questions.map(q => {
          let rubric = q.rubric || "";
          if (q.hasDiagram && q.diagramDescription) {
            rubric += ` diagram: ${q.diagramDescription} diagram_marks: ${q.diagramMarks || 3}`;
          }
          return rubric;
        })));
        data = await evaluateAnswerSheet(formData);
      }
      setResults(data);
      toast.success("Evaluation complete!");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Evaluation failed. Check backend.");
    } finally {
      clearInterval(interval);
      setLoading(false);
      setStage("");
    }
  };

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "32px 24px" }}>
      <Toaster position="top-right" />
      <h2 style={{ fontSize: 24, fontWeight: 700, marginBottom: 8 }}>Teacher Dashboard</h2>
      <p style={{ color: "#94a3b8", marginBottom: 24 }}>Upload answer sheet and configure marking scheme</p>

      {/* Mode toggle */}
      <div style={{ display: "flex", gap: 8, marginBottom: 24 }}>
        {[
          { id: "manual", icon: "✏️", title: "Manual Mode", desc: "Type questions and answers yourself" },
          { id: "pdf", icon: "📄", title: "PDF Mode", desc: "Upload question paper — no form filling" },
        ].map(m => (
          <div key={m.id} onClick={() => { setMode(m.id); setResults(null); }} style={{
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

          {/* Answer sheet upload */}
          <div className="card" style={{ display: "flex", flexDirection: "column" }}>
            <div style={{ fontWeight: 600, marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
              <Upload size={16} color="#3b82f6" /> Answer Sheet
            </div>
            <div {...getAnswerProps()} style={{
              border: `2px dashed ${isDragAnswer ? "#3b82f6" : file ? "#22c55e" : "#2d3748"}`,
              borderRadius: 10, cursor: "pointer", transition: "all 0.2s",
              background: isDragAnswer ? "#1e3a5f" : "transparent",
              display: "flex", flexDirection: "column", alignItems: "center",
              justifyContent: "center", minHeight: 140, padding: 20
            }}>
              <input {...getAnswerInput()} />
              {file ? (
                <div style={{ textAlign: "center" }}>
                  {file.name.endsWith(".pdf")
                    ? <FileText size={36} color="#22c55e" style={{ margin: "0 auto 10px" }} />
                    : <CheckCircle size={36} color="#22c55e" style={{ margin: "0 auto 10px" }} />}
                  <div style={{ fontSize: 13, color: "#22c55e", fontWeight: 500 }}>{file.name}</div>
                  <div style={{ fontSize: 11, color: "#64748b", marginTop: 3 }}>
                    {(file.size / 1024 / 1024).toFixed(2)} MB · Click to change
                  </div>
                </div>
              ) : (
                <div style={{ textAlign: "center" }}>
                  <Upload size={32} color="#64748b" style={{ margin: "0 auto 8px" }} />
                  <div style={{ fontSize: 13, color: "#94a3b8" }}>Drop answer sheet here</div>
                  <div style={{ fontSize: 11, color: "#64748b", marginTop: 3 }}>JPG, PNG or PDF · Max 20MB</div>
                </div>
              )}
            </div>
          </div>

          {/* PDF mode question paper */}
          {mode === "pdf" && (
            <div className="card" style={{ display: "flex", flexDirection: "column" }}>
              <div style={{ fontWeight: 600, marginBottom: 12, display: "flex", alignItems: "center", gap: 8 }}>
                <FileText size={16} color="#8b5cf6" /> Question Paper PDF
              </div>
              <div {...getQPProps()} style={{
                border: `2px dashed ${isDragQP ? "#8b5cf6" : questionPDF ? "#8b5cf6" : "#2d3748"}`,
                borderRadius: 10, cursor: "pointer", transition: "all 0.2s",
                background: isDragQP ? "#1e1a3a" : "transparent",
                display: "flex", flexDirection: "column", alignItems: "center",
                justifyContent: "center", minHeight: 120, padding: 20
              }}>
                <input {...getQPInput()} />
                {questionPDF ? (
                  <div style={{ textAlign: "center" }}>
                    <FileText size={32} color="#8b5cf6" style={{ margin: "0 auto 8px" }} />
                    <div style={{ fontSize: 13, color: "#8b5cf6", fontWeight: 500 }}>{questionPDF.name}</div>
                    <div style={{ fontSize: 11, color: "#64748b", marginTop: 3 }}>Click to change</div>
                  </div>
                ) : (
                  <div style={{ textAlign: "center" }}>
                    <FileText size={32} color="#64748b" style={{ margin: "0 auto 8px" }} />
                    <div style={{ fontSize: 13, color: "#94a3b8" }}>Drop question paper PDF here</div>
                    <div style={{ fontSize: 11, color: "#64748b", marginTop: 3 }}>
                      Full exam paper with questions, answers and marks
                    </div>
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
              ? <><Loader size={16} style={{ animation: "spin 1s linear infinite" }} />{stage}</>
              : "Run Evaluation"}
          </button>

          {results && (
            <a href={getReportUrl(results.job_id)} target="_blank" rel="noreferrer">
              <button className="btn btn-secondary" style={{
                width: "100%", display: "flex", alignItems: "center",
                justifyContent: "center", gap: 8
              }}>
                <Download size={15} /> Download PDF Report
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
                      {parsingRubric
                        ? <Loader size={12} style={{ animation: "spin 1s linear infinite" }} />
                        : <Wand2 size={12} />}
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
                    <div>
                      <label>Question</label>
                      <input value={q.question} onChange={e => updateQuestion(i, "question", e.target.value)}
                        placeholder="Enter question text" />
                    </div>
                    <div>
                      <label>Model Answer</label>
                      <textarea value={q.modelAnswer} onChange={e => updateQuestion(i, "modelAnswer", e.target.value)}
                        placeholder="Enter expected answer" rows={3} style={{ resize: "vertical" }} />
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 2fr", gap: 8 }}>
                      <div>
                        <label>Max Marks</label>
                        <input type="number" value={q.marks} min={1} max={100}
                          onChange={e => updateQuestion(i, "marks", e.target.value)} />
                      </div>
                      <div>
                        <label>Rubric (optional)</label>
                        <input value={q.rubric} onChange={e => updateQuestion(i, "rubric", e.target.value)}
                          placeholder="e.g. Award 2 marks for definition" />
                      </div>
                    </div>

                    {/* Diagram checkbox */}
                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 4 }}>
                      <input
                        type="checkbox"
                        id={`diagram-${i}`}
                        checked={q.hasDiagram || false}
                        onChange={e => updateQuestion(i, "hasDiagram", e.target.checked)}
                        style={{ width: "auto", cursor: "pointer" }}
                      />
                      <label htmlFor={`diagram-${i}`} style={{
                        margin: 0, cursor: "pointer", fontSize: 12,
                        color: q.hasDiagram ? "#8b5cf6" : "#64748b"
                      }}>
                        This question expects a diagram
                      </label>
                    </div>

                    {q.hasDiagram && (
                      <div style={{
                        background: "#1e1a3a", border: "1px solid #4c1d95",
                        borderRadius: 8, padding: 12,
                        display: "flex", flexDirection: "column", gap: 8
                      }}>
                        <div>
                          <label style={{ color: "#a78bfa" }}>Expected diagram description</label>
                          <textarea
                            value={q.diagramDescription || ""}
                            onChange={e => updateQuestion(i, "diagramDescription", e.target.value)}
                            placeholder="e.g. Draw a circuit diagram showing a full adder with correct gates and connections labeled"
                            rows={2}
                            style={{ resize: "vertical", borderColor: "#4c1d95" }}
                          />
                        </div>
                        <div>
                          <label style={{ color: "#a78bfa" }}>Marks for diagram</label>
                          <input
                            type="number"
                            value={q.diagramMarks || 3}
                            min={1} max={50}
                            onChange={e => updateQuestion(i, "diagramMarks", parseInt(e.target.value))}
                            style={{ borderColor: "#4c1d95" }}
                          />
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </>
          ) : (
            <div className="card" style={{ padding: 24 }}>
              <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: "#8b5cf6" }}>
                📄 PDF Mode Active
              </div>
              <div style={{ fontSize: 13, color: "#94a3b8", lineHeight: 1.8 }}>
                <span style={{ color: "#e2e8f0" }}>1.</span> Upload the student answer sheet (left)<br />
                <span style={{ color: "#e2e8f0" }}>2.</span> Upload the question paper PDF (left)<br />
                <span style={{ color: "#e2e8f0" }}>3.</span> Set total marks<br />
                <span style={{ color: "#e2e8f0" }}>4.</span> Click Run Evaluation
              </div>
              <div style={{
                marginTop: 16, padding: "10px 14px", background: "#1e1a3a",
                borderRadius: 8, border: "1px solid #4c1d95",
                fontSize: 12, color: "#a78bfa", lineHeight: 1.6
              }}>
                The AI reads both documents and evaluates answers directly against the question paper.
              </div>
            </div>
          )}
        </div>
      </div>

      {results && <ResultsPanel results={results} />}

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}