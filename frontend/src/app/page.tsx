"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Layout } from "@/components/Layout";
import { SearchBar } from "@/components/SearchBar";
import { createSearch, getHealth, type HealthResponse } from "@/lib/api";

const EXAMPLES = ["OpenClaw", "Peter Steinberger", "AI video tools"];

export default function HomePage() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth(null));
  }, []);

  async function handleSubmit(value: string) {
    setLoading(true);
    setError(null);
    try {
      const { jobId } = await createSearch(value);
      router.push(`/search/${jobId}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  if (health && !health.ok) {
    return (
      <Layout>
        <div className="mx-auto max-w-xl rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6">
          <h1 className="text-xl font-semibold">Setup required</h1>
          <ul className="mt-4 space-y-2 text-[var(--muted)]">
            {!health.engineAvailable && <li>Engine submodule missing or invalid.</li>}
            {!health.llmConfigured && <li>Set LAST30DAYS_LLM_API_KEY or OPENAI_API_KEY.</li>}
          </ul>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="flex min-h-[70vh] flex-col items-center justify-center">
        <h1 className="mb-8 text-3xl font-semibold tracking-tight">Last 30 Days</h1>
        <SearchBar value={query} onChange={setQuery} onSubmit={handleSubmit} disabled={loading} />
        {error && <p className="mt-4 text-sm text-red-400">{error}</p>}
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          {EXAMPLES.map((example) => (
            <button
              key={example}
              type="button"
              className="rounded-full border border-[var(--border)] px-3 py-1 text-sm text-[var(--muted)] hover:text-[var(--foreground)]"
              onClick={() => {
                setQuery(example);
                handleSubmit(example);
              }}
            >
              {example}
            </button>
          ))}
        </div>
      </div>
    </Layout>
  );
}
