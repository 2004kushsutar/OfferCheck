const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch {
      // ignore non-JSON errors
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  getHealth: () => request("/health"),
  getHistory: (limit = 30, offset = 0) =>
    request(`/history?limit=${limit}&offset=${offset}`),
  createSession: () =>
    request("/chat/sessions", { method: "POST" }),
  getSession: (sessionId) =>
    request(`/chat/sessions/${sessionId}`),
  sendMessage: (sessionId, { content, job_url, job_description }) =>
    request(`/chat/sessions/${sessionId}/messages`, {
      method: "POST",
      body: JSON.stringify({
        content,
        job_url: job_url || null,
        job_description: job_description || null,
      }),
    }),
  analyzeJob: ({ job_url, job_description, session_id }) =>
    request("/jobs/analyze", {
      method: "POST",
      body: JSON.stringify({ job_url, job_description, session_id }),
    }),
  getJobStatus: (jobId) => request(`/jobs/${jobId}`),
  getReport: (reportId) => request(`/reports/${reportId}`),
};
