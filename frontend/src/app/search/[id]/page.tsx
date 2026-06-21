"use client";

import { use, useState } from "react";
import { useRouter } from "next/navigation";
import { Layout } from "@/components/Layout";
import { SearchBar } from "@/components/SearchBar";
import { SourceProgressList } from "@/components/SourceProgressList";
import { useSearchEvents } from "@/hooks/useSearchEvents";
import { createSearch } from "@/lib/api";

export default function SearchProgressPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [query, setQuery] = useState("");
  const { events, status, error } = useSearchEvents(id, (briefId) => router.push(`/brief/${briefId}`));

  async function handleSubmit(value: string) {
    const { jobId } = await createSearch(value);
    router.push(`/search/${jobId}`);
  }

  return (
    <Layout>
      <div className="sticky top-0 z-10 bg-[var(--background)] pb-4 pt-2">
        <SearchBar compact value={query} onChange={setQuery} onSubmit={handleSubmit} />
      </div>
      <SourceProgressList events={events} phase={status} />
      {error && <p className="mt-6 text-center text-red-400">{error}</p>}
    </Layout>
  );
}
