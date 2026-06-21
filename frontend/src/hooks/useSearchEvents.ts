"use client";

import { useEffect, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type SearchEvent = {
  id?: number;
  type: string;
  source?: string;
  count?: number;
  status?: string;
  message?: string;
  briefId?: string;
};

export function useSearchEvents(searchId: string, onComplete?: (briefId: string) => void) {
  const [events, setEvents] = useState<SearchEvent[]>([]);
  const [status, setStatus] = useState<string>("queued");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let lastEventId = 0;
    let source: EventSource | null = new EventSource(
      `${API_BASE}/api/search/${searchId}/events`
    );

    source.onmessage = (message) => {
      const event: SearchEvent = JSON.parse(message.data);
      if (message.lastEventId) lastEventId = Number(message.lastEventId);
      setEvents((prev) => [...prev, event]);
      if (event.type === "status" && event.status) setStatus(event.status);
      if (event.type === "error") setError(event.message ?? "Search failed");
      if (event.type === "complete" && event.briefId) onComplete?.(event.briefId);
    };

    source.onerror = () => {
      source?.close();
      source = new EventSource(
        `${API_BASE}/api/search/${searchId}/events?last_event_id=${lastEventId}`
      );
    };

    return () => source?.close();
  }, [searchId, onComplete]);

  return { events, status, error };
}
