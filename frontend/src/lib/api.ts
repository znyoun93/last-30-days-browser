const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type HealthResponse = {
  ok: boolean;
  pythonVersion: string;
  engineAvailable: boolean;
  llmConfigured: boolean;
  sourceKeys: Record<string, boolean>;
};

export async function getHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/health`, { cache: "no-store" });
  if (!res.ok) throw new Error("Health check failed");
  return res.json();
}

export async function createSearch(query: string): Promise<{ jobId: string }> {
  const res = await fetch(`${API_BASE}/api/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || "Search failed");
  }
  return res.json();
}

export async function getBrief(briefId: string) {
  const res = await fetch(`${API_BASE}/api/brief/${briefId}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Brief not found");
  return res.json();
}

export function briefHtmlUrl(briefId: string): string {
  return `${API_BASE}/api/brief/${briefId}/html`;
}
