import React, { useState } from "react";
import { Download, FileText } from "lucide-react";
import { getReportUrl } from "../api";

export default function StudentPage() {
  const [jobId, setJobId] = useState("");

  const handleDownload = () => {
    if (jobId) {
      window.open(getReportUrl(jobId), "_blank");
    }
  };

  return (
    <div style={{ maxWidth: 600, margin: "60px auto", padding: "0 24px" }}>
      <div style={{ textAlign: "center", marginBottom: 40 }}>
        <div style={{
          width: 56, height: 56, borderRadius: 14, background: "#1e3a5f",
          display: "flex", alignItems: "center", justifyContent: "center",
          margin: "0 auto 16px", color: "#3b82f6"
        }}>
          <FileText size={26} />
        </div>
        <h2 style={{ fontSize: 24, fontWeight: 700, marginBottom: 8 }}>View Your Results</h2>
        <p style={{ color: "#94a3b8" }}>Enter your Job ID to download your evaluation report</p>
      </div>

      <div className="card">
        <label>Job ID</label>
        <div style={{ display: "flex", gap: 10, marginTop: 6 }}>
          <input
            value={jobId}
            onChange={e => setJobId(e.target.value)}
            placeholder="e.g. a1b2c3d4"
            style={{ flex: 1 }}
          />
          <button
            className="btn btn-primary"
            onClick={handleDownload}
            disabled={!jobId}
            style={{ display: "flex", alignItems: "center", gap: 6, whiteSpace: "nowrap" }}
          >
            <Download size={14} /> Get Report
          </button>
        </div>
        <p style={{ fontSize: 12, color: "#64748b", marginTop: 10 }}>
          Your teacher will provide the Job ID after evaluation is complete.
        </p>
      </div>
    </div>
  );
}