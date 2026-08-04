import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getRepository } from "../lib/api";
import ChatWindow from "../components/ChatWindow";

const STAGES = ["pending", "cloning", "parsing", "chunking", "embedding", "ready"];

export default function RepoPage() {
  const { id } = useParams();
  const [repo, setRepo] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    let timer;

    async function poll() {
      try {
        const data = await getRepository(id);
        if (cancelled) return;
        setRepo(data);
        if (data.status !== "ready" && data.status !== "failed") {
          timer = setTimeout(poll, 2000);
        }
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
    }

    poll();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [id]);

  if (error) {
    return (
      <Centered>
        <p className="text-red-600">{error}</p>
      </Centered>
    );
  }

  if (!repo) {
    return (
      <Centered>
        <p className="text-slate-500">Loading…</p>
      </Centered>
    );
  }

  if (repo.status === "failed") {
    return (
      <Centered>
        <p className="font-medium text-red-600">Indexing failed</p>
        <p className="mt-1 text-sm text-slate-500">{repo.error_message}</p>
        <Link to="/" className="mt-4 text-sm text-slate-600 underline">
          Try another repo
        </Link>
      </Centered>
    );
  }

  if (repo.status !== "ready") {
    const stageIndex = STAGES.indexOf(repo.status);
    return (
      <Centered>
        <p className="font-medium text-slate-800">Indexing {repo.url}</p>
        <div className="mt-3 flex gap-2">
          {STAGES.slice(0, -1).map((stage, i) => (
            <span
              key={stage}
              className={`rounded-full px-3 py-1 text-xs ${
                i <= stageIndex ? "bg-slate-800 text-white" : "bg-slate-200 text-slate-500"
              }`}
            >
              {stage}
            </span>
          ))}
        </div>
      </Centered>
    );
  }

  return (
    <div className="flex min-h-screen flex-col items-center gap-6 bg-slate-50 px-4 py-10">
      <div className="text-center">
        <h1 className="text-xl font-semibold text-slate-800">{repo.url}</h1>
        <Link to="/" className="text-sm text-slate-500 underline">
          Analyze another repo
        </Link>
      </div>
      <ChatWindow repositoryId={repo.id} />
    </div>
  );
}

function Centered({ children }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-2 bg-slate-50 px-4 text-center">
      {children}
    </div>
  );
}
