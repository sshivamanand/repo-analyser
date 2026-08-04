const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function createRepository(url) {
  const res = await fetch(`${API_URL}/api/repositories`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Failed to submit repository");
  return data;
}

export async function getRepository(id) {
  const res = await fetch(`${API_URL}/api/repositories/${id}`);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Failed to fetch repository");
  return data;
}

// Streams a chat answer via SSE-style "data: {...}\n\n" frames.
// callbacks: { onToken(text), onCitations(list), onError(message) }
export async function streamChat(id, question, { onToken, onCitations, onError }) {
  const res = await fetch(`${API_URL}/api/repositories/${id}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    onError?.(data.detail || `Request failed (${res.status})`);
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split("\n\n");
    buffer = frames.pop(); // last piece may be incomplete, keep it for next read

    for (const frame of frames) {
      const line = frame.split("\n").find((l) => l.startsWith("data: "));
      if (!line) continue;
      const event = JSON.parse(line.slice("data: ".length));

      if (event.type === "token") onToken?.(event.data);
      else if (event.type === "citations") onCitations?.(event.data);
      else if (event.type === "error") onError?.(event.data);
    }
  }
}
