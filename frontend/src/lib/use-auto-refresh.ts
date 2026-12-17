"use client";

import {
  useEffect,
  useRef,
} from "react";
import { useLiveData } from "@/components/live-data-provider";

type AutoRefreshOptions = {
  enabled?: boolean;
  intervalMs?: number;
};

export function useAutoRefresh(
  refresh: () => Promise<void> | void,
  {
    enabled = true,
    intervalMs = 60000,
  }: AutoRefreshOptions = {},
) {
  const refreshRef = useRef(refresh);
  const runningRef = useRef(false);
  const dirty = useRef(false);
  const { dataVersion, status, coverage } = useLiveData();

  useEffect(() => {
    refreshRef.current = refresh;
  }, [refresh]);

  useEffect(() => {
    if (!enabled) {
      return;
    }

    let cancelled = false;

    async function runRefresh() {
      if (runningRef.current) { dirty.current = true; return; }
      if (
        cancelled
        || document.visibilityState !== "visible"
      ) {
        return;
      }

      runningRef.current = true;

      try {
        do {
          dirty.current = false;
          await refreshRef.current();
        } while (dirty.current && document.visibilityState === "visible");
      } finally {
        runningRef.current = false;
      }
    }
    
    const fallback = window.setInterval(runRefresh, Math.max(15000, intervalMs));
    void runRefresh();

    function handleVisibilityChange() {
      if (
        document.visibilityState === "visible"
      ) {
        void runRefresh();
      }
    }

    document.addEventListener(
      "visibilitychange",
      handleVisibilityChange,
    );

    return () => {
      cancelled = true;
      window.clearInterval(fallback);

      document.removeEventListener(
        "visibilitychange",
        handleVisibilityChange,
      );
    };
  }, [
    enabled,
    intervalMs,
    dataVersion,
    status,
    coverage?.windows_done,
  ]);
}
