"use client";

import { useLayoutEffect, useRef } from "react";
import { useArrival } from "./use-arrival";

export function OverviewMetricCard({
  label,
  value,
  icon: Icon,
  iconColorClass = "bg-primary-soft text-primary",
  sparklineColor = "var(--color-primary)",
  bgClass,
  borderClass,
  valueColorClass,
  trend,
  trendLabel = "LAST 1 HOUR",
  trendColorClass,
  onOpen,
}: {
  label: string;
  value: string | number;
  icon: React.ElementType;
  iconColorClass?: string;
  sparklineColor?: string;
  bgClass?: string;
  borderClass?: string;
  valueColorClass?: string;
  /** e.g. "+42 in 1h" — real live count from last hour */
  trend?: string;
  /** Sub-label under trend number, defaults to "LAST 1 HOUR" */
  trendLabel?: string;
  trendColorClass?: string;
  onOpen?: () => void;
}) {
  const number = useRef<HTMLSpanElement>(null);
  useLayoutEffect(() => {
    const node = number.current;
    if (!node || typeof value !== "number") return;
    const previous = Number(node.dataset.displayed ?? value);
    node.dataset.displayed = String(value);
    if (previous === value || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    node.textContent = String(previous);
    node.dataset.displayed = String(previous);
    const start = performance.now();
    let frame = 0;
    const step = (time: number) => {
      const t = Math.max(0, Math.min(1, (time-start)/340));
      const next = Math.round(previous + (value-previous)*(1-(1-t)**3));
      node.textContent = String(next);
      node.dataset.displayed = String(next);
      if (t < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [value]);
  const tint = useArrival<HTMLSpanElement>(value);
  const resolvedTrendColor = trendColorClass ?? "text-low";
  const Component = onOpen ? "button" : "div";
  const buttonProps = onOpen
    ? { onClick: onOpen, type: "button" as const }
    : {};

  return (
    <Component
      {...buttonProps}
      data-kpi-card={onOpen ? "true" : undefined}
      style={{ boxShadow: `0 2px 10px ${sparklineColor}12` }}
      className={[
        "nova-spotlight isolate relative flex h-full w-full flex-col justify-between overflow-hidden rounded-xl border text-left transition-colors duration-150",
        bgClass || "bg-surface",
        borderClass || "border-border",
        onOpen
          ? "cursor-pointer hover:border-border-strong hover:shadow-[0_2px_8px_rgba(28,23,52,0.10)]"
          : "",
      ].join(" ")}
    >
      <span ref={tint} aria-hidden="true" className="nova-tint pointer-events-none absolute inset-0 -z-10 rounded-[inherit] bg-primary-soft opacity-0" />
      {/* Top row: icon + trend badge */}
      <div className="flex items-start justify-between px-5 pt-5 pb-0">
        {/* Icon block */}
        <div
          data-risk={label === "High Risk" ? "high" : label === "Critical Risk" ? "critical" : undefined}
          className={`nova-kpi-icon-wrapper flex h-[50px] w-[50px] shrink-0 items-center justify-center rounded-lg p-[10px] ${iconColorClass}`}
        >
          <Icon className="nova-kpi-icon w-full h-full" />
        </div>

        {/* Trend top-right */}
        {trend !== undefined && (
          <div className="flex flex-col items-end mt-0.5">
            <div className={`flex items-center gap-1 text-[13px] font-bold leading-none ${resolvedTrendColor}`}>
              {/* Up arrow */}
              <svg
                width="10"
                height="10"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <line x1="7" y1="17" x2="17" y2="7" />
                <polyline points="7 7 17 7 17 17" />
              </svg>
              {trend}
            </div>
            <span className="text-[10px] font-medium text-muted uppercase tracking-widest mt-1">
              {trendLabel}
            </span>
          </div>
        )}
      </div>

      {/* Label */}
      <p className="px-5 mt-3 text-[13px] font-semibold text-muted leading-none">{label}</p>

      {/* Big number */}
      <p
        className={[
          "px-5 mt-2 pb-6 text-[38px] font-semibold leading-none tracking-tight tabular-nums",
          valueColorClass || "text-text",
        ].join(" ")}
      >
        <span ref={number} className="metric-digit tabular-nums">{value}</span>
      </p>

    </Component>
  );
}
