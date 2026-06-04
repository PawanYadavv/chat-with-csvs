// The ONLY file that talks to the backend.
// Every component calls these helpers instead of fetch()-ing directly, so the
// API surface lives in one place.

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

// Try to pull a useful error message out of a failed response.
async function errorMessage(res, fallback) {
  try {
    const body = await res.json();
    return body.detail || fallback;
  } catch {
    return fallback;
  }
}

// POST /upload — send one or more CSV files (multipart/form-data).
export async function uploadFiles(files, sessionId) {
  const form = new FormData();
  for (const file of files) form.append("files", file); // field name must be "files"
  if (sessionId) form.append("session_id", sessionId);

  const res = await fetch(`${API_URL}/upload`, { method: "POST", body: form });
  if (!res.ok) throw new Error(await errorMessage(res, "Upload failed"));
  return res.json();
}

// POST /chat — ask a question (JSON body).
export async function sendChat(sessionId, message) {
  const res = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  if (!res.ok) throw new Error(await errorMessage(res, "Chat request failed"));
  return res.json();
}
