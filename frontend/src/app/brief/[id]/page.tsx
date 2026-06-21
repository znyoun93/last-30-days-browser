"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Layout } from "@/components/Layout";
import { BriefRenderer } from "@/components/BriefRenderer";
import { briefHtmlUrl, getBrief } from "@/lib/api";

export default function BriefPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [brief, setBrief] = useState<{ query: string; markdown: string } | null>(null);

  useEffect(() => {
    getBrief(id).then(setBrief).catch(() => router.push("/"));
  }, [id, router]);

  if (!brief) return <Layout><p className="text-center text-[var(--muted)]">Loading brief…</p></Layout>;

  return (
    <Layout>
      <div className="mx-auto flex max-w-3xl items-center justify-between pb-6">
        <div>
          <p className="text-sm text-[var(--muted)]">Brief</p>
          <h1 className="text-xl font-semibold">{brief.query}</h1>
        </div>
        <div className="flex gap-3">
          <button
            className="rounded-lg border border-[var(--border)] px-3 py-2 text-sm"
            onClick={() => navigator.clipboard.writeText(brief.markdown)}
          >
            Copy
          </button>
          <a className="rounded-lg border border-[var(--border)] px-3 py-2 text-sm" href={briefHtmlUrl(id)} target="_blank" rel="noreferrer">
            Export HTML
          </a>
          <Link className="rounded-lg bg-[var(--accent)] px-3 py-2 text-sm text-white" href="/">
            New search
          </Link>
        </div>
      </div>
      <div className="mx-auto max-w-3xl">
        <BriefRenderer markdown={brief.markdown} />
      </div>
    </Layout>
  );
}
