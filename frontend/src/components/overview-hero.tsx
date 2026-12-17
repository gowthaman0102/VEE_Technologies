"use client";

import { HeroSignal } from "./hero-signal";

type LiveStatus = "live" | "updating" | "catching_up" | "delayed" | "offline" | "partial" | "failed";

interface OverviewHeroProps {
  companyName: string;
  liveStatus: LiveStatus;
  lastUpdated: Date | null;
  catchupBanner?: string | null;
}

export function OverviewHero({
  companyName,
}: OverviewHeroProps) {
  return (
    <div
      className="page-hero-frame relative mb-6 flex flex-col justify-center border border-primary-border shadow-[0_1px_2px_rgba(28,23,52,0.06)]"
      style={{
        backgroundColor: "var(--color-sidebar)",
      }}
    >
      {/* ── Animated live background ── */}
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

      {/* ── Left copy only — hero image stays unobstructed ── */}
      <div className="relative z-10 px-6 py-6 sm:px-8">
        <div className="max-w-2xl">
          <h1 className="text-3xl lg:text-[38px] font-bold tracking-tight text-white leading-tight">
            Intelligence Command Center
          </h1>
          <p className="mt-2 text-[15px] text-sidebar-text max-w-xl leading-relaxed opacity-90">
            Near real-time media intelligence, risk signals, and actionable insights for <span className="font-semibold text-white">{companyName}</span>.
          </p>
        </div>
      </div>

    </div>
  );
}
