import { useState } from "react";
import { streamChat } from "../lib/api";
import MessageBubble from "./MessageBubble";

export default function ChatWindow({ repositoryId }) {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);

  async function handleAsk(e) {
    e.preventDefault();
    const q = question.trim();
    if (!q || asking) return;

    setAsking(true);
    setQuestion("");
    setMessages((prev) => [
      ...prev,
      { role: "user", text: q },
      { role: "assistant", text: "", citations: [] },
    ]);

    function updateLastAssistant(patch) {
      setMessages((prev) => {
        const next = [...prev];
        const last = next[next.length - 1];
        next[next.length - 1] = { ...last, ...patch(last) };
        return next;
      });
    }

    try {
      await streamChat(repositoryId, q, {
        onToken: (text) => updateLastAssistant((last) => ({ text: last.text + text })),
        onCitations: (citations) => updateLastAssistant(() => ({ citations })),
        onError: (message) => updateLastAssistant((last) => ({ text: last.text + `\n\n[Error: ${message}]` })),
      });
    } catch (err) {
      updateLastAssistant((last) => ({ text: last.text + `\n\n[Error: ${err.message}]` }));
    } finally {
      setAsking(false);
    }
  }

  return (
    <div className="flex w-full max-w-2xl flex-col gap-4">
      <div className="flex flex-col gap-3">
        {messages.length === 0 && (
          <p className="text-sm text-slate-400">Ask something about this repository to get started.</p>
        )}
        {messages.map((m, i) => (
          <MessageBubble key={i} role={m.role} text={m.text} citations={m.citations} />
        ))}
      </div>

      <form onSubmit={handleAsk} className="flex gap-2">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Explain the authentication flow…"
          disabled={asking}
          className="flex-1 rounded-lg border border-slate-300 px-4 py-2 text-slate-800 focus:outline-none focus:ring-2 focus:ring-slate-400 disabled:bg-slate-50"
        />
        <button
          type="submit"
          disabled={asking}
          className="rounded-lg bg-slate-800 px-5 py-2 font-medium text-white hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {asking ? "Asking…" : "Ask"}
        </button>
      </form>
    </div>
  );
}
