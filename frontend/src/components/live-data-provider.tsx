"use client";

import { apiFetch } from "#api-fetch";
import React, { createContext, useContext, useEffect, useState } from "react";
import { API_BASE_URL, getActiveCompany, LiveCoverageSummary } from "@/lib/api";

export type LiveStatus = "live" | "processing" | "catching_up" | "delayed" | "offline";

interface LiveDataContextProps {
  status: LiveStatus;
  coverage: LiveCoverageSummary | null;
  dataVersion: number;
  lastArticleInsertedAt: string | null;
  serverTime: string | null;
  lastPollStartedAt: string | null;
  lastPollCompletedAt: string | null;
}

const LiveDataContext = createContext<LiveDataContextProps>({
  status: "offline",
  coverage: null,
  dataVersion: 0,
  lastArticleInsertedAt: null,
  serverTime: null,
  lastPollStartedAt: null,
  lastPollCompletedAt: null,
});

export const useLiveData = () => useContext(LiveDataContext);

export function formatCatchupLabel(
  coverage: LiveCoverageSummary | null,
): string {
  if (!coverage?.windows_total) return "Checking historical coverage";
  const label = coverage.activity === "blocked" ? "Recovery blocked"
    : coverage.activity === "retrying" ? "Retrying" : coverage.activity === "pending" ? "Recovery pending" : "Catching up";
  return `${label} · ${coverage.windows_done} of ${coverage.windows_total} days completed (${coverage.percent}%)`;
}

export function LiveDataProvider({ children }: { children: React.ReactNode }) {
  const [contextVal, setContextVal] = useState<LiveDataContextProps>({
    status: "offline",
    coverage: null,
    dataVersion: 0,
    lastArticleInsertedAt: null,
    serverTime: null,
    lastPollStartedAt: null,
    lastPollCompletedAt: null,
  });

  useEffect(() => {
    let disposed = false;
    let busy = false;
    const poll = async () => {
      if (busy || document.hidden) return;
      busy = true;
      try {
        const company = await getActiveCompany();
        const result = await apiFetch(`${API_BASE_URL}/live/status?company_id=${company.id}`, { cache: "no-store" });
        if (!result.ok) throw new Error("Monitoring unavailable");
        const data = await result.json();
        if (!disposed) setContextVal({
          status: data.status,
          coverage: data.coverage,
          dataVersion: Number(data.data_version),
          lastArticleInsertedAt: data.last_article_inserted_at,
          serverTime: data.server_time,
          lastPollStartedAt: data.last_poll_started_at,
          lastPollCompletedAt: data.last_poll_completed_at,
        });
      } catch {
        if (!disposed) setContextVal(previous => ({ ...previous, status: "offline", coverage: null }));
      } finally {
        busy = false;
      }
    };
    void poll();
    const timer = setInterval(poll, 15000);
    document.addEventListener("visibilitychange", poll);
    return () => {
      disposed = true;
      clearInterval(timer);
      document.removeEventListener("visibilitychange", poll);
    };
  }, []);

  return (
    <LiveDataContext.Provider value={contextVal}>
      {children}
    </LiveDataContext.Provider>
  );
}
