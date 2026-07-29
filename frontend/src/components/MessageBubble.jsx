import CitationList from "./CitationList";

export default function MessageBubble({ role, text, citations }) {
  const isUser = role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-2xl rounded-lg px-4 py-2 ${
          isUser ? "bg-slate-800 text-white" : "bg-slate-100 text-slate-800"
        }`}
      >
        <p className="whitespace-pre-wrap text-sm">{text}</p>
        {!isUser && <CitationList citations={citations} />}
      </div>
    </div>
  );
}
