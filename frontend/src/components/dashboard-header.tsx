"use client";

import { useEffect, useRef, useState } from "react";
import { MobileNav } from "@/components/mobile-nav";
import { useLiveData, LiveStatus, formatCatchupLabel } from "@/components/live-data-provider";

export function DashboardHeader() {
  const { status, coverage, lastCollection, lastProcessing } = useLiveData();
  const [open, setOpen] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    function close(event: Event) {
      if (event.target instanceof Node && !panel.current?.contains(event.target)) setOpen(false);
    }
    function escape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        toggle.current?.focus();
      }
    }
    document.addEventListener("pointerdown", close);
    document.addEventListener("focusin", close);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", close);
      document.removeEventListener("focusin", close);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  const statusConfig: Record<LiveStatus, { label: string; color: string }> = {
    live: { label: "Live", color: "bg-emerald-500" },
    processing: { label: "Processing", color: "bg-blue-500" },
    catching_up: { label: "Catching up", color: "bg-indigo-500" },
    delayed: { label: "Delayed", color: "bg-amber-500" },
    offline: { label: "Offline", color: "bg-rose-500" },
  };

  const currentStatus = statusConfig[status] ?? statusConfig.offline;
  const recovering = status === "catching_up";
  const c = coverage;
  const date = (value: string | null) => value ? new Date(value).toLocaleString() : "No record";
  const bars = c ? [
    ["Dates attempted", c.attempted, c.windows_total],
    ["Verified dates", c.windows_done, c.windows_total],
    ["Intelligence completed", c.processed, c.eligible],
  ] as const : [];

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-surface px-6 py-3.5 lg:px-8">
      <div className="mx-auto flex flex-wrap w-full max-w-[1400px] items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <MobileNav />
          <div className="min-w-0">
            <p className="text-[11px] uppercase tracking-[0.16em] text-muted">Near Real-Time Monitoring</p>
            <h1 className="mt-1 truncate text-base font-semibold text-text">Intelligence Command Center</h1>
          </div>
        </div>
        
        <div className="relative max-w-full" ref={panel}>
          <button ref={toggle} type="button" aria-expanded={open} aria-controls="monitoring-details"
            onClick={() => setOpen(!open)}
            className="nova-button flex items-center gap-2 rounded-full border border-border bg-canvas/50 px-3 py-1.5 text-left text-xs font-medium text-text shadow-sm">
            <span className={`h-2 w-2 shrink-0 rounded-full ${currentStatus.color}`} />
            <span role="status">{recovering ? formatCatchupLabel(c) : currentStatus.label}</span>
            <span aria-hidden="true">{open ? "\u2303" : "\u2304"}</span>
          </button>
          <section id="monitoring-details" hidden={!open} aria-label="Monitoring details"
            className="absolute left-0 top-full mt-2 max-h-[65dvh] w-[min(22rem,calc(100vw-3rem))] overflow-auto rounded-2xl border border-border bg-surface p-4 text-xs text-text shadow-xl sm:left-auto sm:right-0">
            <h2 className="mb-3 text-sm font-bold">Monitoring details</h2>
            {c && c.windows_total > 0 ? <>
              {bars.map(([label, value, total]) => (
                <label key={label} className="mb-2 block font-semibold">
                  <span className="flex justify-between gap-3">{label}<span>{value} / {total}</span></span>
                  <progress className="h-1.5 w-full accent-violet-600" max={total || 1} value={value} />
                </label>
              ))}
              <p className="my-2 text-muted">Verified dates require complete source results. Date bars exclude today. Of {c.retrying} retry dates, {c.attempted_retrying} already had a provider request. Attempts overlap the date states. Processing includes older unfinished articles. Partial searches cannot certify a full day.</p>
              <dl className="grid grid-cols-[1fr_auto] gap-x-3 gap-y-1 tabular-nums">
                {Object.entries({
                  Activity: c.activity, "Open day": c.current_day, "Last request": date(c.last_attempt), "Recovery date": c.recovering_date || "None active",
                  "Dates with outcomes": c.outcomes, Partial: c.partial, Pending: c.pending, Failed: c.failed,
                  Retrying: c.retrying, Unavailable: c.unavailable, Discovered: c.discovered,
                  Stored: c.inserted, Duplicates: c.duplicates, Rejected: c.rejected,
                  "Previously collected": c.prior_total, "Previously collected pending": c.prior_pending,
                  "Processing backlog": c.processing_backlog, "Awaiting retry": c.processing_retry,
                  "Processing failures": c.processing_failed, "Skipped processing": c.skipped_processing,
                }).map(([key,value]) => <div className="contents" key={key}><dt>{key}</dt><dd className="text-right font-bold">{value}</dd></div>)}
              </dl>
            </> : <p>Coverage information unavailable</p>}
            <div className="mt-3 space-y-1 border-t border-border pt-2 text-muted">
              <p>Live collection · {date(lastCollection)}</p>
              <p>Archive collection · {date(c?.last_recovery_at ?? null)}</p>
              <p>Risk analysis · {date(lastProcessing)}</p>
              <p>Recovery processing · {date(c?.last_processed_at ?? null)}</p>
            </div>
          </section>
        </div>
      </div>
    </header>
  );
}
