import { SearchEvent } from "@/hooks/useSearchEvents";

const SOURCE_ORDER = ["reddit", "x", "youtube", "hn", "github", "polymarket", "web"];

function statusForSource(events: SearchEvent[], source: string) {
  const completed = events.find((e) => e.type === "source_completed" && e.source === source);
  if (completed) return { label: "done", count: completed.count ?? 0 };
  if (events.some((e) => e.type === "status" && e.status === "researching")) return { label: "running", count: 0 };
  return { label: "pending", count: 0 };
}

export function SourceProgressList({ events, phase }: { events: SearchEvent[]; phase: string }) {
  return (
    <div className="mx-auto mt-10 max-w-xl space-y-3">
      {SOURCE_ORDER.map((source) => {
        const state = statusForSource(events, source);
        return (
          <div key={source} className="flex items-center justify-between rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-3">
            <span className="capitalize">{source}</span>
            <span className="text-sm text-[var(--muted)]">
              {phase === "synthesizing" ? "waiting" : state.label}
              {state.count ? ` · ${state.count}` : ""}
            </span>
          </div>
        );
      })}
      {phase === "synthesizing" && (
        <p className="pt-4 text-center text-[var(--muted)]">Writing your brief…</p>
      )}
    </div>
  );
}
