import React from "react";
import { Link } from "react-router-dom";
import { Brain, Zap, Shield, FileText } from "lucide-react";

export default function LandingPage() {
  const features = [
    { icon: <Brain size={24} />, title: "AI-Powered Grading", desc: "6 specialized AI models evaluate handwriting, reasoning, and diagrams" },
    { icon: <Zap size={24} />, title: "Chain-of-Thought", desc: "DeepSeek-R1 explains every mark awarded with transparent reasoning" },
    { icon: <Shield size={24} />, title: "Fact Verified", desc: "Granite Guardian audits every evaluation to prevent AI hallucinations" },
    { icon: <FileText size={24} />, title: "PDF Reports", desc: "Instant downloadable evaluation reports with per-question feedback" },
  ];

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "60px 24px" }}>
      {/* Hero */}
      <div style={{ textAlign: "center", marginBottom: 64 }}>
        <div style={{
          display: "inline-flex", alignItems: "center", gap: 8,
          background: "#1e3a5f", border: "1px solid #3b82f6",
          borderRadius: 20, padding: "6px 16px", marginBottom: 24
        }}>
          <div style={{ width: 6, height: 6, borderRadius: "50%", background: "#3b82f6" }} />
          <span style={{ fontSize: 13, color: "#93c5fd" }}>Local-first · Privacy-preserving · SaaS-ready</span>
        </div>

        <h1 style={{ fontSize: 48, fontWeight: 800, lineHeight: 1.2, marginBottom: 20 }}>
          Automated Handwritten<br />
          <span style={{ background: "linear-gradient(90deg, #3b82f6, #8b5cf6)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
            Answer Evaluation
          </span>
        </h1>

        <p style={{ fontSize: 18, color: "#94a3b8", maxWidth: 560, margin: "0 auto 36px" }}>
          Upload scanned answer sheets. Get AI-generated scores, CoT reasoning traces, and student feedback in minutes.
        </p>

        <div style={{ display: "flex", gap: 12, justifyContent: "center" }}>
          <Link to="/teacher">
            <button className="btn btn-primary" style={{ fontSize: 16, padding: "12px 32px" }}>
              Start Evaluating
            </button>
          </Link>
          <Link to="/student">
            <button className="btn btn-secondary" style={{ fontSize: 16, padding: "12px 32px" }}>
              View Results
            </button>
          </Link>
        </div>
      </div>

      {/* Features */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        {features.map((f, i) => (
          <div key={i} className="card" style={{ display: "flex", gap: 16 }}>
            <div style={{
              width: 44, height: 44, borderRadius: 10, flexShrink: 0,
              background: "#1e3a5f", display: "flex", alignItems: "center",
              justifyContent: "center", color: "#3b82f6"
            }}>
              {f.icon}
            </div>
            <div>
              <div style={{ fontWeight: 600, marginBottom: 6 }}>{f.title}</div>
              <div style={{ fontSize: 14, color: "#94a3b8", lineHeight: 1.6 }}>{f.desc}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}