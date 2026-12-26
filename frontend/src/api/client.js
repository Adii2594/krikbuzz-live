import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export function getWsBaseUrl() {
  if (import.meta.env.VITE_WS_URL) {
    return import.meta.env.VITE_WS_URL.replace(/\/$/, "");
  }
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const apiUrl = new URL(API_BASE_URL, window.location.origin);
  return `${protocol}//${apiUrl.host}/ws`;
}

export const TOKEN_KEY = "krikbuzz_token";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      "Something went wrong. Please try again.";
    error.userMessage = Array.isArray(message)
      ? message.map((m) => m.msg || JSON.stringify(m)).join(", ")
      : String(message);
    return Promise.reject(error);
  }
);

export const authApi = {
  signup: (data) => api.post("/auth/signup", data).then((r) => r.data),
  login: (data) => api.post("/auth/login", data).then((r) => r.data),
  me: () => api.get("/auth/me").then((r) => r.data),
};

export const matchApi = {
  list: (status) =>
    api.get("/matches", { params: status ? { status } : {} }).then((r) => r.data),
  detail: (matchId) => api.get(`/matches/${matchId}`).then((r) => r.data),
  balls: (matchId, since = 0, limit = 200) =>
    api
      .get(`/matches/${matchId}/balls`, { params: { since, limit } })
      .then((r) => r.data),
  predictions: (matchId) =>
    api.get(`/matches/${matchId}/predictions`).then((r) => r.data),
  submitPrediction: (matchId, payload) =>
    api.post(`/matches/${matchId}/predictions`, payload).then((r) => r.data),
  leaderboard: (matchId) =>
    api.get(`/matches/${matchId}/leaderboard`).then((r) => r.data),
  chatList: (matchId) =>
    api.get(`/matches/${matchId}/chat`).then((r) => r.data),
  sendChat: (matchId, text) =>
    api.post(`/matches/${matchId}/chat`, { text }).then((r) => r.data),
  askMatch: (matchId, question) =>
    api.post(`/matches/${matchId}/ask`, { question }).then((r) => r.data),
};

export const adminApi = {
  overview: () => api.get("/admin/overview").then((r) => r.data),
  users: () => api.get("/admin/users").then((r) => r.data),
  updateRole: (userId, role) =>
    api.patch(`/admin/users/${userId}/role`, { role }).then((r) => r.data),
  createMatch: (payload) =>
    api.post("/admin/matches", payload).then((r) => r.data),
  updateMatch: (matchId, payload) =>
    api.patch(`/admin/matches/${matchId}`, payload).then((r) => r.data),
  simStatus: (matchId) =>
    api.get(`/matches/${matchId}/simulate`).then((r) => r.data),
  simControl: (matchId, payload) =>
    api.post(`/matches/${matchId}/simulate`, payload).then((r) => r.data),
};

export const healthApi = {
  check: () => api.get("/health").then((r) => r.data),
};
