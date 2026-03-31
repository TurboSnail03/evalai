import axios from "axios";

const BASE_URL = "http://localhost:8000/api";

export const evaluateAnswerSheet = async (formData) => {
  const response = await axios.post(`${BASE_URL}/evaluate`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 600000,
  });
  return response.data;
};

export const evaluateWithPDF = async (formData) => {
  const response = await axios.post(`${BASE_URL}/evaluate-pdf`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 600000,
  });
  return response.data;
};

export const parseRubric = async (file) => {
  const formData = new FormData();
  formData.append("rubric_file", file);
  const response = await axios.post(`${BASE_URL}/parse-rubric`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 120000,
  });
  return response.data;
};

export const calculateKappa = async (aiScores, humanScores, maxMarks) => {
  const response = await axios.post(`${BASE_URL}/kappa`, {
    ai_scores: aiScores,
    human_scores: humanScores,
    max_marks: maxMarks,
  });
  return response.data;
};

export const getReportUrl = (jobId) => `${BASE_URL}/report/${jobId}`;