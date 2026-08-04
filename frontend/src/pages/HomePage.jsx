import { useState } from "react";
import { useNavigate } from "react-router-dom";
import RepoForm from "../components/RepoForm";
import { createRepository } from "../lib/api";

export default function HomePage() {
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(url) {
    setSubmitting(true);
    setError("");
    try {
      const repo = await createRepository(url);
      navigate(`/repo/${repo.id}`);
    } catch (err) {
      setError(err.message);
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-slate-50 px-4">
      <div className="text-center">
        <h1 className="text-3xl font-semibold text-slate-800">CodeLens AI</h1>
        <p className="mt-2 text-slate-500">Paste a GitHub repo URL, then ask questions about it.</p>
      </div>
      <RepoForm onSubmit={handleSubmit} submitting={submitting} />
      {error && <p className="text-sm text-red-600">{error}</p>}
    </div>
  );
}
