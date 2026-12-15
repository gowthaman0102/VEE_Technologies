"use client";

import { MobileNav } from "@/components/mobile-nav";

export function DashboardHeader() {
  return (
    <header className="sticky top-0 z-30 border-b border-border bg-surface px-6 py-3.5 lg:px-8">
      <div className="mx-auto flex w-full max-w-[1400px] items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <MobileNav />
          <div className="min-w-0">
            <h1 className="mt-1 truncate text-base font-semibold text-text">Intelligence Command Center</h1>
          </div>
        </div>
      </div>
    </header>
  );
}
