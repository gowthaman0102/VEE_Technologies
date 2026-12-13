"use client";

import { useArrival } from "./use-arrival";
import { HeroSignal } from "./hero-signal";
import { Building2 } from "lucide-react";
import { formatRelativeTime } from "@/lib/format";

type LiveStatus = "live" | "updating" | "catching_up" | "delayed" | "offline" | "partial" | "failed";

interface OverviewHeroProps {
  companyName: string;
  liveStatus: LiveStatus;
  lastUpdated: Date | null;
  catchupBanner?: string | null;
}

export function OverviewHero({
  companyName,
  liveStatus,
  lastUpdated,
  catchupBanner = null,
}: OverviewHeroProps) {
  const badge = useArrival<HTMLSpanElement>(liveStatus);
  const updatedLabel = lastUpdated
    ? `Updated ${formatRelativeTime(lastUpdated)}`
    : "Initial snapshot";

  const dateStr = new Intl.DateTimeFormat(undefined, {
    weekday: "long",
    day: "numeric",
    month: "short",
    year: "numeric"
  }).format(new Date());

  return (
    <div
      className="page-hero-frame relative mb-6 flex flex-col justify-between border border-primary-border shadow-[0_1px_2px_rgba(28,23,52,0.06)]"
      style={{
        backgroundColor: "var(--color-sidebar)",
      }}
    >
      {/* â”€â”€ Animated live background â”€â”€ */}
      <div
        aria-hidden="true"
        className="hero-art hero-bg-anim pointer-events-none absolute inset-0 z-0"
        style={{
          backgroundImage: "url('/overview-hero.png')",
          backgroundSize: "cover",
          backgroundPosition: "center right",
          backgroundRepeat: "no-repeat",
        }}
      />

      <HeroSignal kind="overview" />
      <div className="page-hero-split pointer-events-none absolute inset-0 z-0" />

      {/* â”€â”€ Top row: eyebrow only â”€â”€ */}
      <div className="relative z-10 flex items-center px-6 pt-6 pb-2">
        <p className="text-[10px] sm:text-[11px] font-bold tracking-[0.15em] text-primary-border uppercase">
          NEAR REAL-TIME MONITORING
        </p>
      </div>

      {/* â”€â”€ Main content â”€â”€ */}
      <div className="relative z-10 flex flex-col lg:flex-row lg:items-end justify-between px-6 pb-6 pt-2 gap-6">
        <div className="max-w-2xl">
          <h1 className="text-3xl lg:text-[38px] font-bold tracking-tight text-white leading-tight">
            Intelligence Command Center
          </h1>
          <p className="mt-2 text-[15px] text-sidebar-text max-w-xl leading-relaxed opacity-90">
            Near real-time media intelligence, risk signals, and actionable insights for <span className="font-semibold text-white">{companyName}</span>.
          </p>

          <div className="mt-5 flex flex-wrap items-center gap-4">
            <div className="inline-flex items-center gap-1.5 rounded-full border border-low-border bg-low-bg/20 px-2.5 py-1 text-xs font-semibold text-low-bg">
              <span role="status" ref={badge} className="nova-status inline-flex items-center gap-1.5"><span
                className={`h-1.5 w-1.5 rounded-full ${
                  liveStatus === "catching_up"
                    ? "bg-primary-border"
                    : liveStatus === "delayed"
                      ? "bg-amber-400"
                      : liveStatus === "live"
                        ? "bg-low"
                        : "bg-low"
                }`}
              />
              {catchupBanner
                ? catchupBanner
                : liveStatus === "partial" ? "Partially refreshed"
                : liveStatus === "failed" ? "Refresh failed"
                : liveStatus === "offline" ? "Offline"
                : liveStatus === "delayed"
                  ? "Delayed"
                  : liveStatus === "updating"
                    ? "Updating"
                    : "Live Monitoring"}</span>
            </div>
            <div className="flex items-center gap-1.5 text-xs text-sidebar-text font-medium opacity-80">
              <svg className="w-3.5 h-3.5 opacity-70" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              {updatedLabel}
            </div>
          </div>
        </div>

        <div className="shrink-0 flex flex-col items-start lg:items-end text-left lg:text-right mt-4 lg:mt-0">
          <p suppressHydrationWarning className="text-[13px] text-sidebar-text font-medium mb-1 opacity-80">
            {dateStr}
          </p>
          <div className="flex items-center gap-2 mt-1">
            <Building2 size={16} className="text-primary-border" />
            <h3 className="text-[17px] font-bold text-white tracking-wide">{companyName}</h3>
          </div>
        </div>
      </div>

    </div>
  );
}
