"use client";

import { apiFetch } from "#api-fetch";
import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from "react";
import { useRouter } from "next/navigation";
import { API_BASE_URL, LiveCoverageSummary } from "@/lib/api";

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
  serverTime?: string | null,
): string {
  const fmt = new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
  const filledLabel = coverage?.covered_through
    ? fmt.format(new Date(coverage.covered_through))
    : "starting";
  const todayLabel = fmt.format(serverTime ? new Date(serverTime) : new Date());
  const pct =
    coverage && coverage.windows_total > 0
      ? Math.min(100, Math.round((coverage.windows_done / coverage.windows_total) * 100))
      : 0;
  return `Catching up: filled through ${filledLabel} of ${todayLabel} (${pct}%)`;
}

export function LiveDataProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [contextVal, setContextVal] = useState<LiveDataContextProps>({
    status: "offline",
    coverage: null,
    dataVersion: 0,
    lastArticleInsertedAt: null,
    serverTime: null,
    lastPollStartedAt: null,
    lastPollCompletedAt: null,
  });

  const lastRefreshRequestAtRef = useRef(0);
  const lastDataVersionRef = useRef<number | null>(null);

  const requestLiveRefresh = useCallback(async () => {
    if (Date.now() - lastRefreshRequestAtRef.current < 60_000) {
      return;
    }

    lastRefreshRequestAtRef.current = Date.now();
    const res = await apiFetch(`${API_BASE_URL}/live/refresh`, {
      method: "POST",
      cache: "no-store",
    });

    if (!res.ok) {
      lastRefreshRequestAtRef.current = 0;
      throw new Error(`Live ingestion request failed with status ${res.status}`);
    }
  }, []);

  const fetchStatus = useCallback(async () => {
    try {
      const res = await apiFetch(`${API_BASE_URL}/live/status`, { cache: "no-store" });
      if (res.ok) {
        const data = await res.json();
        const dataVersion = Number(data.data_version);
        if (
          lastDataVersionRef.current !== null
          && dataVersion !== lastDataVersionRef.current
        ) {
          router.refresh();
        }
        lastDataVersionRef.current = dataVersion;

        const nextCoverage: LiveCoverageSummary | null = data.coverage ?? null;
        setContextVal(prev => {
          if (
            prev.dataVersion !== dataVersion
            || prev.status !== data.status
            || prev.lastArticleInsertedAt !== data.last_article_inserted_at
            || prev.lastPollStartedAt !== data.last_poll_started_at
            || prev.lastPollCompletedAt !== data.last_poll_completed_at
            || prev.coverage?.covered_through !== nextCoverage?.covered_through
            || prev.coverage?.windows_done !== nextCoverage?.windows_done
            || prev.coverage?.windows_total !== nextCoverage?.windows_total
          ) {
            return {
              status: data.status,
              coverage: nextCoverage,
              dataVersion,
              lastArticleInsertedAt: data.last_article_inserted_at,
              serverTime: data.server_time,
              lastPollStartedAt: data.last_poll_started_at,
              lastPollCompletedAt: data.last_poll_completed_at,
            };
          }
          return prev;
        });
      } else {
        console.error(`Live status request failed with status ${res.status}`);
        setContextVal(prev => prev.status !== "offline" ? { ...prev, status: "offline" } : prev);
      }
    } catch (error) {
      console.error("Could not load live ingestion status", error);
      setContextVal(prev => prev.status !== "offline" ? { ...prev, status: "offline" } : prev);
    }
  }, [router]);

  useEffect(() => {
    if (contextVal.status !== "catching_up") {
      return;
    }
    const id = setInterval(() => {
      void fetchStatus();
    }, 10_000);
    return () => clearInterval(id);
  }, [contextVal.status, fetchStatus]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void fetchStatus();
    void requestLiveRefresh().catch(error => {
      console.error("Could not request an immediate live ingestion run", error);
    });

    let sseSource: EventSource | null = null;
    let fallbackInterval: NodeJS.Timeout | null = null;
    const handleLiveEvent = () => {
      void fetchStatus();
    };

    const setupSSE = () => {
      sseSource = new EventSource(`${API_BASE_URL}/live/stream`);

      for (const eventName of [
        "ingestion_started",
        "article_inserted",
        "ingestion_completed",
        "processing_completed",
        "backfill_progress",
        "backfill_completed",
      ]) {
        sseSource.addEventListener(eventName, handleLiveEvent);
      }

      sseSource.onerror = () => {
        sseSource?.close();
        if (!fallbackInterval) {
          fallbackInterval = setInterval(fetchStatus, 15_000);
        }
      };

      sseSource.onopen = () => {
        if (fallbackInterval) {
          clearInterval(fallbackInterval);
          fallbackInterval = null;
        }
      };
    };

    setupSSE();

    const handleVisibilityChange = () => {
      if (document.visibilityState === "visible") {
        void requestLiveRefresh().catch(error => {
          console.error("Could not request a live refresh after returning to the app", error);
        });
        void fetchStatus();
      }
    };

    document.addEventListener("visibilitychange", handleVisibilityChange);

    return () => {
      if (sseSource) sseSource.close();
      if (fallbackInterval) clearInterval(fallbackInterval);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
  }, [fetchStatus, requestLiveRefresh]);

  return (
    <LiveDataContext.Provider value={contextVal}>
      {children}
    </LiveDataContext.Provider>
  );
}
