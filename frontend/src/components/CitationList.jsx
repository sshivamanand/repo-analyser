export default function CitationList({ citations }) {
  if (!citations || citations.length === 0) return null;

  return (
    <div className="mt-2 flex flex-wrap gap-2">
      {citations.map((c, i) => (
        <span
          key={i}
          className="rounded-full bg-slate-100 px-3 py-1 text-xs font-mono text-slate-600"
        >
          {c.file_path} · lines {c.start_line}–{c.end_line}
        </span>
      ))}
    </div>
  );
}
