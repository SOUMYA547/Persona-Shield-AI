import axios from "axios";

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  timeout: 30_000,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export type AnalyzeRequest  = { prompt: string; context?: string[]; model_id?: string };
export type AnalyzeResponse = {
  allowed: boolean; risk_score: number; risk_level: string;
  confidence: number; recommended_action: string; explanation: string;
  breakdown: Record<string, number>; latency_ms: number;
  layer_stopped: number; sanitized_prompt: string | null;
};

export const defenseApi = {
  analyze:      (req: AnalyzeRequest) =>
    api.post<AnalyzeResponse>("/api/v1/defense/analyze", req).then(r => r.data),
  analyzeBatch: (prompts: string[]) =>
    api.post("/api/v1/defense/analyze/batch", { prompts }).then(r => r.data),
};
