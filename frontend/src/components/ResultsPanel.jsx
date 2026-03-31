import React, { useState } from "react";
import { ChevronDown, ChevronUp, CheckCircle, XCircle, AlertCircle, Users } from "lucide-react";
import { calculateKappa } from "../api";
import toast from "react-hot-toast";

const stripMd = (text) => {
  if (!text) return "";
  return String(text)
    .replace(/\*\*(.*?)\*\*/g, '$1')
    .replace(/\*(.*?)\*/g, '$1')
    .replace(/__(.*?)__/g, '$1')
    .replace(/_(.*?)_/g, '$1')
    .replace(/#{1,6}\s/g, '')
    .replace(/`(.*?)`/g, '$1')
    .replace(/\*\*/g, '')
    .replace(/\*/g, '')
    .replace(/\[(.*?)\]\(.*?\)/g, '$1')
    .trim();
};

function ScoreBadge({ score, max }) {
  const pct = max > 0 ? (score / max) * 100 : 0;
  const cls = pct >= 75 ? "badge-pass" : pct >= 50 ? "badge-avg" : "badge-fail";
  return <span className={`badge ${cls}`}>{score}/{max}</span>;
}

function Detail({ icon, label, value, color }) {
  if (!value || !stripMd(value).trim()) return null;
  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", gap: 5, marginBottom: 3 }}>
        {icon}
        <span style={{ fontSize: 11, color, textTransform: "uppercase", letterSpacing: "0.05em" }}>{label}</span>
      </div>
      <div style={{ fontSize: 13, color: "#cbd5e1", paddingLeft: 18, lineHeight: 1.6, wordBreak: "break-word" }}>
        {stripMd(value)}
      </div>
    </div>
  );
}

function QuestionResult({ r, humanScore, onHumanScoreChange }) {
  const [open, setOpen] = useState(false);
  const pct = r.max_marks > 0 ? (r.score / r.max_marks) * 100 : 0;
  const barColor = pct >= 75 ? "#22c55e" : pct >= 50 ? "#f59e0b" : "#ef4444";

  const confidenceColor = r.score_variance === 0 ? "#22c55e"
    : r.score_variance <= 1 ? "#f59e0b" : "#ef4444";
  const confidenceLabel = r.score_variance === 0 ? "HIGH — all runs agreed"
    : r.score_variance <= 1 ? `MEDIUM — ±${r.score_variance} mark variance`
    : `LOW — ±${r.score_variance} mark variance, review recommended`;

  return (
    <div className="card" style={{ padding: 0, overflow: "hidden" }}>
      <div onClick={() => setOpen(!open)} style={{
        padding: "14px 18px", cursor: "pointer",
        display: "flex", alignItems: "center", gap: 12,
        background: "#1e2435"
      }}>
        <div style={{
          width: 28, height: 28, borderRadius: "50%", background: "#1e3a5f",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 12, fontWeight: 700, color: "#3b82f6", flexShrink: 0
        }}>
          Q{r.question_number}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 13, fontWeight: 500, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
            {stripMd(r.question)}
          </div>
          <div style={{ fontSize: 11, color: "#64748b", marginTop: 2 }}>
            {r.answer_type === "short" ? "Short answer - embedding similarity"
              : r.answer_type === "long" ? "Long answer - CoT reasoning"
              : "No answer detected"}
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexShrink: 0 }}>
          <ScoreBadge score={r.score} max={r.max_marks} />
          {open ? <ChevronUp size={14} color="#64748b" /> : <ChevronDown size={14} color="#64748b" />}
        </div>
      </div>

      <div style={{ height: 3, background: "#0f1117" }}>
        <div style={{ height: "100%", width: `${pct}%`, background: barColor, transition: "width 0.5s" }} />
      </div>

      {open && (
        <div style={{ padding: "16px 18px", display: "flex", flexDirection: "column", gap: 12 }}>

          {/* Student answer — full text, no truncation */}
          {r.student_answer && r.student_answer !== "[No answer found]" && (
            <div>
              <div style={{ fontSize: 11, color: "#64748b", marginBottom: 4, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                Student Answer (extracted)
              </div>
              <div style={{
                fontSize: 13, color: "#cbd5e1", background: "#0f1117",
                padding: "10px 12px", borderRadius: 8, lineHeight: 1.7,
                wordBreak: "break-word", whiteSpace: "pre-wrap"
              }}>
                {stripMd(r.student_answer
                  .replace(/\\\[[\s\S]*?\\\]/g, "[math]")
                  .replace(/\\\([\s\S]*?\\\)/g, "[math]")
                  .replace(/\$[\s\S]*?\$/g, "[math]")
                  .replace(/\bTitle:\s*/gi, '')
                  .replace(/\bSubtitle:\s*/gi, '')
                  .replace(/\bBody Text:\s*/gi, '')
                  .replace(/---+/g, '')
                  .replace(/\n{3,}/g, '\n\n')
                  .trim())}
              </div>
            </div>
          )}

          {/* Short answer */}
          {r.answer_type === "short" && (
            <div style={{ fontSize: 13, color: "#94a3b8" }}>
              Cosine similarity:{" "}
              <span style={{ color: "#e2e8f0", fontWeight: 500 }}>
                {r.similarity ? (r.similarity * 100).toFixed(1) : r.percentage || 0}%
              </span>
            </div>
          )}

          {/* Long answer CoT */}
          {r.answer_type === "long" && (
            <>
              <Detail icon={<CheckCircle size={13} color="#22c55e" />} label="Concepts Present" value={r.concepts_present} color="#22c55e" />
              <Detail icon={<XCircle size={13} color="#ef4444" />} label="Concepts Missing" value={r.concepts_missing} color="#ef4444" />
              {r.factual_errors && r.factual_errors !== "None" && r.factual_errors !== "N/A" && (
                <Detail icon={<AlertCircle size={13} color="#f59e0b" />} label="Factual Errors" value={r.factual_errors} color="#f59e0b" />
              )}
              <Detail icon={<AlertCircle size={13} color="#94a3b8" />} label="Justification" value={r.justification} color="#94a3b8" />
            </>
          )}

          {/* Diagram results */}
          {r.has_diagram && r.diagram_score !== undefined && (
            <div style={{ background: "#1a0d2e", border: "1px solid #4c1d95", borderRadius: 8, padding: "12px 14px" }}>
              <div style={{ fontSize: 11, color: "#8b5cf6", marginBottom: 8, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                Diagram Evaluation — {r.diagram_score}/{r.diagram_max} marks
              </div>
              {r.elements_present && (
                <div style={{ fontSize: 12, color: "#a78bfa", marginBottom: 4 }}>
                  <span style={{ color: "#22c55e" }}>Present: </span>{stripMd(r.elements_present)}
                </div>
              )}
              {r.elements_missing && (
                <div style={{ fontSize: 12, color: "#a78bfa", marginBottom: 4 }}>
                  <span style={{ color: "#ef4444" }}>Missing: </span>{stripMd(r.elements_missing)}
                </div>
              )}
              {r.diagram_feedback && (
                <div style={{ fontSize: 12, color: "#c4b5fd", marginTop: 6, fontStyle: "italic" }}>
                  {stripMd(r.diagram_feedback)}
                </div>
              )}
            </div>
          )}

          {/* AI Feedback */}
          {r.feedback && (
            <div style={{ background: "#0d2137", border: "1px solid #1e3a5f", borderRadius: 8, padding: "12px 14px" }}>
              <div style={{ fontSize: 11, color: "#3b82f6", marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                AI Feedback
              </div>
              <div style={{ fontSize: 13, color: "#93c5fd", lineHeight: 1.7, wordBreak: "break-word" }}>
                {stripMd(r.feedback)}
              </div>
            </div>
          )}

          {/* Fact check */}
          {r.factcheck && r.factcheck.verdict && r.factcheck.verdict !== "N/A" && (
            <div style={{ fontSize: 12, color: "#64748b" }}>
              Fact check:{" "}
              <span style={{ color: r.factcheck.verdict === "PASS" ? "#22c55e" : "#ef4444", fontWeight: 500 }}>
                {r.factcheck.verdict}
              </span>
              {r.factcheck.confidence && ` · Confidence: ${r.factcheck.confidence}`}
            </div>
          )}

          {/* Confidence indicator */}
          {r.score_variance !== undefined && (
            <div style={{
              display: "flex", alignItems: "center", gap: 8,
              padding: "8px 12px", borderRadius: 8,
              background: r.score_variance === 0 ? "#0f1a0f" : r.score_variance <= 1 ? "#1a1a0a" : "#1a0a0a",
              border: `1px solid ${r.score_variance === 0 ? "#166534" : r.score_variance <= 1 ? "#854d0e" : "#7f1d1d"}`
            }}>
              <div style={{
                width: 8, height: 8, borderRadius: "50%", flexShrink: 0,
                background: confidenceColor
              }} />
              <span style={{ fontSize: 12, color: "#94a3b8" }}>
                AI Confidence:{" "}
                <span style={{ fontWeight: 500, color: confidenceColor }}>{confidenceLabel}</span>
              </span>
            </div>
          )}

          {/* Teacher override */}
          <div style={{ background: "#0f1a0f", border: "1px solid #166534", borderRadius: 8, padding: "12px 14px" }}>
            <div style={{ fontSize: 11, color: "#22c55e", marginBottom: 8, textTransform: "uppercase", letterSpacing: "0.05em" }}>
              Teacher Override Score
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <input
                type="number" min={0} max={r.max_marks}
                value={humanScore ?? ""}
                onChange={e => onHumanScoreChange(e.target.value === "" ? null : parseInt(e.target.value))}
                placeholder={`e.g. ${r.score}`}
                style={{ width: 120, background: "#0f1117", border: "1px solid #166534", color: "#e2e8f0" }}
              />
              <span style={{ fontSize: 12, color: "#64748b" }}>/ {r.max_marks} marks</span>
              {humanScore !== null && humanScore !== undefined && (
                <span style={{
                  fontSize: 11, padding: "3px 8px", borderRadius: 4,
                  background: humanScore === r.score ? "#064e3b" : "#1a1a0a",
                  color: humanScore === r.score ? "#34d399" : "#fbbf24"
                }}>
                  {humanScore === r.score ? "Agrees with AI"
                    : `Diff: ${humanScore - r.score > 0 ? "+" : ""}${humanScore - r.score}`}
                </span>
              )}
            </div>
          </div>

        </div>
      )}
    </div>
  );
}

function KappaPanel({ kappaResult }) {
  if (!kappaResult) return null;
  const k = kappaResult.kappa;
  const color = k >= 0.61 ? "#22c55e" : k >= 0.41 ? "#f59e0b" : "#ef4444";

  return (
    <div style={{
      background: "#0d1f2d", border: "1px solid #1e3a5f",
      borderRadius: 12, padding: "20px 24px", marginTop: 16
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 16 }}>
        <Users size={16} color="#3b82f6" />
        <span style={{ fontWeight: 600, fontSize: 14 }}>Human vs AI Agreement Analysis</span>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 16, marginBottom: 16 }}>
        {[
          { label: "Cohen's Kappa", value: k.toFixed(3), color },
          { label: "Interpretation", value: kappaResult.interpretation, color },
          { label: "Observed Agreement", value: kappaResult.observed_agreement },
          { label: "Expected Agreement", value: kappaResult.expected_agreement },
        ].map((s, i) => (
          <div key={i} style={{ textAlign: "center", background: "#1a1f2e", borderRadius: 8, padding: "12px 8px" }}>
            <div style={{ fontSize: i === 0 ? 24 : 14, fontWeight: 700, color: s.color || "#e2e8f0" }}>{s.value}</div>
            <div style={{ fontSize: 11, color: "#64748b", marginTop: 4 }}>{s.label}</div>
          </div>
        ))}
      </div>
      <div style={{ fontSize: 12, color: "#64748b", lineHeight: 1.7 }}>
        <span style={{ color: "#94a3b8" }}>Kappa guide: </span>
        0.81-1.0 = Almost Perfect · 0.61-0.80 = Substantial · 0.41-0.60 = Moderate · 0.21-0.40 = Fair · below 0.20 = Slight
      </div>
    </div>
  );
}

export default function ResultsPanel({ results }) {
  const [humanScores, setHumanScores] = useState({});
  const [kappaResult, setKappaResult] = useState(null);
  const [calculating, setCalculating] = useState(false);

  const pct = results.percentage;
  const grade = pct >= 75 ? "PASS" : pct >= 50 ? "AVERAGE" : "NEEDS IMPROVEMENT";
  const gradeColor = pct >= 75 ? "#22c55e" : pct >= 50 ? "#f59e0b" : "#ef4444";

  const handleHumanScore = (questionNumber, score) => {
    setHumanScores(prev => ({ ...prev, [questionNumber]: score }));
    setKappaResult(null);
  };

  const handleCalculateKappa = async () => {
    const filled = results.results.filter(
      r => humanScores[r.question_number] !== null && humanScores[r.question_number] !== undefined
    );
    if (filled.length === 0) return toast.error("Enter at least one teacher score first");
    setCalculating(true);
    try {
      const result = await calculateKappa(
        filled.map(r => r.score),
        filled.map(r => humanScores[r.question_number]),
        filled.map(r => r.max_marks)
      );
      setKappaResult(result);
      toast.success("Agreement analysis complete!");
    } catch {
      toast.error("Could not calculate agreement");
    } finally {
      setCalculating(false);
    }
  };

  const filledCount = Object.values(humanScores).filter(v => v !== null && v !== undefined).length;

  return (
    <div style={{ marginTop: 32 }}>
      <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 16 }}>Evaluation Results</h3>

      <div className="card" style={{ marginBottom: 16, display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 16 }}>
        {[
          { label: "Total Score", value: `${results.total_score}/${results.total_marks}` },
          { label: "Percentage", value: `${results.percentage}%` },
          { label: "Grade", value: grade, color: gradeColor },
          { label: "Job ID", value: results.job_id, mono: true },
        ].map((s, i) => (
          <div key={i} style={{ textAlign: "center" }}>
            <div style={{ fontSize: 22, fontWeight: 700, color: s.color || "#e2e8f0", fontFamily: s.mono ? "monospace" : undefined }}>
              {s.value}
            </div>
            <div style={{ fontSize: 12, color: "#64748b", marginTop: 2 }}>{s.label}</div>
          </div>
        ))}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {results.results.map((r, i) => (
          <QuestionResult
            key={i} r={r}
            humanScore={humanScores[r.question_number]}
            onHumanScoreChange={(score) => handleHumanScore(r.question_number, score)}
          />
        ))}
      </div>

      <div style={{
        marginTop: 20, padding: "16px 18px",
        background: "#1a1f2e", border: "1px solid #2d3748",
        borderRadius: 12, display: "flex", alignItems: "center",
        justifyContent: "space-between", gap: 16
      }}>
        <div>
          <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 4 }}>Human vs AI Comparison</div>
          <div style={{ fontSize: 12, color: "#64748b" }}>
            {filledCount === 0
              ? "Enter teacher scores above to calculate Cohen's Kappa agreement"
              : `${filledCount} of ${results.results.length} questions have teacher scores`}
          </div>
        </div>
        <button
          className="btn btn-secondary"
          style={{ display: "flex", alignItems: "center", gap: 8, padding: "10px 20px", whiteSpace: "nowrap", opacity: filledCount === 0 ? 0.5 : 1 }}
          onClick={handleCalculateKappa}
          disabled={calculating || filledCount === 0}
        >
          <Users size={14} />
          {calculating ? "Calculating..." : "Calculate Agreement"}
        </button>
      </div>

      <KappaPanel kappaResult={kappaResult} />
    </div>
  );
}