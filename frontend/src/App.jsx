import React from "react";
import { Routes, Route, Link, useLocation } from "react-router-dom";
import { FileText, Upload, Home, Users } from "lucide-react";
import TeacherPage from "./pages/TeacherPage";
import StudentPage from "./pages/StudentPage";
import LandingPage from "./pages/LandingPage";
import BatchPage from "./pages/BatchPage";

export default function App() {
  const location = useLocation();

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <nav style={{
        background: "#1a1f2e", borderBottom: "1px solid #2d3748",
        padding: "0 32px", height: "60px",
        display: "flex", alignItems: "center", justifyContent: "space-between",
        position: "sticky", top: 0, zIndex: 100
      }}>
        <Link to="/" style={{ textDecoration: "none", display: "flex", alignItems: "center", gap: "10px" }}>
          <div style={{
            width: 32, height: 32, borderRadius: 8,
            background: "linear-gradient(135deg, #3b82f6, #8b5cf6)",
            display: "flex", alignItems: "center", justifyContent: "center"
          }}>
            <FileText size={16} color="white" />
          </div>
          <span style={{ fontWeight: 700, fontSize: 18, color: "#e2e8f0" }}>EvalAI</span>
        </Link>

        <div style={{ display: "flex", gap: "8px" }}>
          {[
            { to: "/", icon: <Home size={15} />, label: "Home" },
            { to: "/teacher", icon: <Upload size={15} />, label: "Teacher" },
            { to: "/batch", icon: <Users size={15} />, label: "Batch" },
            { to: "/student", icon: <FileText size={15} />, label: "Student" },
          ].map(({ to, icon, label }) => (
            <Link key={to} to={to} style={{ textDecoration: "none" }}>
              <button className="btn btn-secondary" style={{
                display: "flex", alignItems: "center", gap: "6px", padding: "7px 16px",
                background: location.pathname === to ? "#2d3748" : undefined,
                color: location.pathname === to ? "#e2e8f0" : undefined
              }}>
                {icon} {label}
              </button>
            </Link>
          ))}
        </div>
      </nav>

      <main style={{ flex: 1 }}>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/teacher" element={<TeacherPage />} />
          <Route path="/batch" element={<BatchPage />} />
          <Route path="/student" element={<StudentPage />} />
        </Routes>
      </main>
    </div>
  );
}