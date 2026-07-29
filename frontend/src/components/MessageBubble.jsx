import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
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
        {isUser ? (
          <p className="whitespace-pre-wrap text-sm">{text}</p>
        ) : (
          <div className="prose prose-sm prose-slate max-w-none prose-pre:bg-slate-800 prose-pre:text-slate-100">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown>
          </div>
        )}
        {!isUser && <CitationList citations={citations} />}
      </div>
    </div>
  );
}
