"use client";

import { useEffect, useRef, useState } from "react";
import { ArticleTrendPoint } from "@/lib/api";

// ── Types ──────────────────────────────────────────────────────────────────

export type SentimentSnapshot = {
  positive: number;
  neutral: number;
  negative: number;
};

// ── Constants ─────────────────────────────────────────────────────────────

const DONUT_R = 44;
const DONUT_CIRC = 2 * Math.PI * DONUT_R; // ≈ 276.46

// ── Helpers ────────────────────────────────────────────────────────────────

function parseBucketCalendarDate(isoString: string | null): Date | null {
  if (!isoString) return null;
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(isoString);
  if (match) {
    const [, y, m, d] = match;
    return new Date(Date.UTC(Number(y), Number(m) - 1, Number(d)));
  }
  const parsed = new Date(isoString);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function shortDayLabel(isoString: string | null): string {
  const dt = parseBucketCalendarDate(isoString);
  if (!dt) return "";
  return dt.toLocaleDateString("en-US", {
    weekday: "short",
    timeZone: "UTC",
  });
}

function shortDateLabel(isoString: string | null): string {
  const dt = parseBucketCalendarDate(isoString);
  if (!dt) return "";
  return dt.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

function toLocalDateKey(dt: Date): string {
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, "0");
  const d = String(dt.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function normalizeSevenDayPoints(points: ArticleTrendPoint[]): ArticleTrendPoint[] {
  if (points.length === 7) {
    return points;
  }
  if (points.length > 7) {
    return points.slice(-7);
  }

  const byDay = new Map<string, number>();
  for (const point of points) {
    if (!point.bucket) continue;
    const key = point.bucket.slice(0, 10);
    byDay.set(key, (byDay.get(key) ?? 0) + Number(point.article_count ?? 0));
  }

  const now = new Date();
  const filled: ArticleTrendPoint[] = [];
  for (let offset = 6; offset >= 0; offset--) {
    const dt = new Date(now.getFullYear(), now.getMonth(), now.getDate() - offset);
    const key = toLocalDateKey(dt);
    filled.push({
      bucket: `${key}T00:00:00`,
      article_count: byDay.get(key) ?? 0,
    });
  }
  return filled;
}

function buildCoords(
  points: ArticleTrendPoint[],
  W: number,
  H: number,
  padTop: number,
  padBottom: number,
) {
  if (points.length === 0) return { xs: [] as number[], ys: [] as number[] };
  const iH = H - padTop - padBottom;
  const xs = points.map((_, i) => ((i + 0.5) / points.length) * W);

  const counts = points.map((p) => p.article_count);
  const maxC = Math.max(...counts, 0);
  if (maxC === 0) {
    return {
      xs,
      ys: points.map(() => padTop + iH),
    };
  }
  const ys = points.map((p) => padTop + iH - (p.article_count / maxC) * iH);
  return { xs, ys };
}

// Live "Xs ago" ticker
function useAgoLabel(ts: number | null) {
  const [label, setLabel] = useState("just now");
  useEffect(() => {
    if (ts === null) return;
    const tick = () => {
      const sec = Math.floor((Date.now() - ts) / 1000);
      if (sec < 10) setLabel("just now");
      else if (sec < 60) setLabel(`${sec}s ago`);
      else setLabel(`${Math.floor(sec / 60)}m ago`);
    };
    tick();
    const id = setInterval(tick, 5000);
    return () => clearInterval(id);
  }, [ts]);
  return label;
}

// ── Animated Sparkline ──────────────────────────────────────────────────────

function AnimatedSparkline({
  points,
  refreshError,
  lastSyncTimestamp,
}: {
  points: ArticleTrendPoint[];
  refreshError: boolean;
  lastSyncTimestamp: number | null;
}) {
  const normalizedPoints = normalizeSevenDayPoints(points);
  const containerRef = useRef<HTMLDivElement>(null);
  const [chartWidth, setChartWidth] = useState(720);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const updateWidth = () => {
      const w = el.getBoundingClientRect().width;
      if (w > 0) setChartWidth(Math.round(w));
    };
    updateWidth();
    const observer = new ResizeObserver(updateWidth);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const W = Math.max(chartWidth, 320);
  const H = 120;
  const PAD_TOP = 20;
  const PAD_BOTTOM = 14;
  const { xs, ys } = buildCoords(normalizedPoints, W, H, PAD_TOP, PAD_BOTTOM);
  const hasData = xs.length >= 1;
  const hasLine = xs.length >= 2;

  const linePoints = xs.map((x, i) => `${x.toFixed(1)},${ys[i].toFixed(1)}`).join(" ");
  const firstX = (xs[0] ?? 0).toFixed(1);
  const lastX = (xs[xs.length - 1] ?? W).toFixed(1);
  const bottom = (H - PAD_BOTTOM).toFixed(1);
  const areaPoints = `${firstX},${bottom} ${linePoints} ${lastX},${bottom}`;

  const totalWeekArticles = normalizedPoints.reduce(
    (sum, pt) => sum + Number(pt.article_count ?? 0),
    0,
  );
  const todayCount = normalizedPoints[normalizedPoints.length - 1]?.article_count ?? 0;

  // Use animKey to remount SVG on data change → re-triggers CSS animations
  const animKey = normalizedPoints.map((p) => `${p.bucket?.slice(0, 10) ?? ""}:${p.article_count}`).join(",");
  const agoLabel = useAgoLabel(lastSyncTimestamp);

  const [inspected, setInspected] = useState<number | null>(null);
  const active = inspected === null ? null : normalizedPoints[inspected];

  return (
    <div className="flex-1 min-w-0 rounded-xl border border-border bg-surface p-5 shadow-[0_1px_2px_rgba(28,23,52,0.06)]">
      <div className="flex flex-wrap items-start justify-between gap-2 mb-3">
        <div>
          <h3 className="text-sm font-semibold text-text">Article volume · last 7 days</h3>
          <p className="mt-0.5 text-xs text-muted">Daily article intake across all monitored sources</p>
        </div>
        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-surface-raised px-2.5 py-0.5 text-[11px] font-medium text-text-body tabular-nums">
            Today: <strong className="font-bold text-primary">{todayCount.toLocaleString()}</strong>
            <span className="text-muted">·</span>
            7d: <strong className="font-semibold text-text">{totalWeekArticles.toLocaleString()}</strong>
          </span>
          {refreshError ? (
            <span className="rounded-full bg-critical-bg px-2 py-0.5 text-[11px] font-medium text-critical">couldn&apos;t refresh</span>
          ) : (
            <span className="text-[11px] text-muted">Updated {agoLabel}</span>
          )}
        </div>
      </div>

      <div ref={containerRef} className="mt-1 w-full overflow-hidden">
        {!hasData ? (
          <div className="flex h-[120px] items-center justify-center text-xs text-muted">No article data for this period</div>
        ) : (
          <svg
            key={animKey}
            viewBox={`0 0 ${W} ${H}`}
            width="100%"
            height={H}
            className="block w-full"
            aria-label="Article volume sparkline"
            role="img"
          >
            <defs>
              <linearGradient id="sparkAreaGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="var(--color-primary)" stopOpacity="0.22" />
                <stop offset="100%" stopColor="var(--color-primary)" stopOpacity="0" />
              </linearGradient>
              <filter id="dotGlow" x="-100%" y="-100%" width="300%" height="300%">
                <feGaussianBlur stdDeviation="2" result="blur" />
                <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
              </filter>
            </defs>

            {/* Baseline guide */}
            <line
              x1={xs[0]?.toFixed(1) ?? "0"}
              x2={xs[xs.length - 1]?.toFixed(1) ?? String(W)}
              y1={bottom}
              y2={bottom}
              stroke="var(--color-border)"
              strokeDasharray="2 3"
            />

            {/* Filled area — CSS opacity transition */}
            {hasLine && (
              <polygon
                points={areaPoints}
                fill="url(#sparkAreaGrad)"
                opacity=".85"
              />
            )}

            {/* Line — CSS stroke-dashoffset transition */}
            {hasLine && (
              <polyline
                pathLength="1"
                className="volume-line"
                points={linePoints}
                fill="none"
                stroke="var(--color-primary)"
                strokeWidth="2.5"
                strokeLinejoin="round"
                strokeLinecap="round"
                strokeDasharray="1"
                strokeDashoffset="0"
                style={{ transition: "stroke-dashoffset 1.3s cubic-bezier(0.25, 0.46, 0.45, 0.94)" }}
              />
            )}

            {/* Data dots */}
            {xs.map((x, i) => {
              const pt = normalizedPoints[i];
              const isZero = (pt?.article_count ?? 0) === 0;
              const dayName = shortDayLabel(pt?.bucket ?? null);
              const dateText = shortDateLabel(pt?.bucket ?? null);
              return (
                <circle
                  key={i}
                  cx={x.toFixed(1)}
                  cy={ys[i].toFixed(1)}
                  r={isZero ? 3.5 : 4.25}
                  fill={isZero ? "var(--color-surface)" : "var(--color-primary)"}
                  stroke={isZero ? "var(--color-primary)" : undefined}
                  strokeWidth={isZero ? 1.5 : undefined}
                  filter={isZero ? undefined : "url(#dotGlow)"}
                  tabIndex={0}
                  onFocus={() => setInspected(i)}
                  onBlur={() => setInspected(null)}
                  onPointerEnter={() => setInspected(i)}
                  onPointerLeave={() => setInspected(null)}
                  aria-label={`${dayName} ${dateText}: ${pt.article_count.toLocaleString()} articles`}
                  className="cursor-pointer"
                >
                  <title>{`${dayName}, ${dateText}: ${pt?.article_count.toLocaleString() ?? 0} articles`}</title>
                </circle>
              );
            })}

            {/* Pulse ring on today's (last) point */}
            {xs.length > 0 && (
              <circle
                cx={xs[xs.length - 1].toFixed(1)}
                cy={ys[ys.length - 1].toFixed(1)}
                r={7.5}
                className="volume-endpoint pointer-events-none"
                fill="none"
                stroke="var(--color-primary)"
                strokeWidth="1.5"
                opacity=".65"
              />
            )}

            {active && inspected !== null && (
              <g pointerEvents="none">
                <line
                  x1={xs[inspected]}
                  x2={xs[inspected]}
                  y1={PAD_TOP}
                  y2={H - PAD_BOTTOM}
                  stroke="var(--color-primary)"
                  strokeOpacity="0.35"
                  strokeDasharray="3 3"
                />
                <text
                  x={Math.max(46, Math.min(W - 46, xs[inspected]))}
                  y={13}
                  textAnchor="middle"
                  fill="var(--color-primary)"
                  fontSize="11"
                  fontWeight="700"
                >
                  {`${shortDateLabel(active.bucket)} · ${active.article_count.toLocaleString()}`}
                </text>
              </g>
            )}
          </svg>
        )}
      </div>

      {hasData && (
        <div
          className="mt-1.5 grid"
          style={{ gridTemplateColumns: `repeat(${normalizedPoints.length}, minmax(0, 1fr))` }}
        >
          {normalizedPoints.map((p, i) => {
            const isToday = i === normalizedPoints.length - 1;
            return (
              <div key={p.bucket ?? i} className="flex flex-col items-center text-center">
                <span className={`text-[11px] select-none ${isToday ? "font-semibold text-primary" : "text-muted"}`}>
                  {shortDayLabel(p.bucket)}
                </span>
                <span className="hidden text-[10px] text-muted/80 select-none sm:inline">
                  {shortDateLabel(p.bucket)}
                </span>
                <span className={`mt-0.5 text-[11px] tabular-nums select-none ${isToday ? "font-bold text-primary" : "font-medium text-body"}`}>
                  {p.article_count.toLocaleString()}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

// ── Animated Donut ──────────────────────────────────────────────────────────

// Single circle segment using stroke-dasharray + stroke-dashoffset
function DonutSegment({
  pct,
  color,
  offsetPct,   // cumulative pct of previous segments
  animDelay,
}: {
  pct: number;
  color: string;
  offsetPct: number;
  animDelay: number;
}) {
  const [animated, setAnimated] = useState(false);

  useEffect(() => {
    const id = setTimeout(() => setAnimated(true), animDelay);
    return () => clearTimeout(id);
  }, [animDelay, pct]);

  const segLen = (pct / 100) * DONUT_CIRC;
  const gap = DONUT_CIRC - segLen;
  // dashoffset positions the stroke: start at top (-90°) minus cumulative segments
  const dashOffset = DONUT_CIRC / 4 - (offsetPct / 100) * DONUT_CIRC;

  return (
    <circle
      cx="60"
      cy="60"
      r={DONUT_R}
      fill="none"
      stroke={color}
      strokeWidth="14"
      strokeLinecap="butt"
      strokeDasharray={animated ? `${segLen.toFixed(2)} ${gap.toFixed(2)}` : `0 ${DONUT_CIRC.toFixed(2)}`}
      strokeDashoffset={dashOffset}
      style={{
        transition: `stroke-dasharray 0.9s cubic-bezier(0.34, 1.56, 0.64, 1)`,
        transformOrigin: "60px 60px",
        transform: "rotate(0deg)",
      }}
    />
  );
}

function AnimatedDonut({
  sentiment,
  refreshError,
  lastSyncTimestamp,
}: {
  sentiment: SentimentSnapshot;
  refreshError: boolean;
  lastSyncTimestamp: number | null;
}) {
  const total = sentiment.positive + sentiment.neutral + sentiment.negative;
  const pct = (n: number) => (total > 0 ? Math.round((n / total) * 100) : 0);
  const negPct = pct(sentiment.negative);
  const neuPct = pct(sentiment.neutral);
  const posPct = pct(sentiment.positive);

  const segs = [
    { label: "Negative", pct: negPct, color: "var(--color-critical)", offsetPct: 0,                  delay: 80  },
    { label: "Neutral",  pct: neuPct, color: "#6366f1",               offsetPct: negPct,              delay: 350 },
    { label: "Positive", pct: posPct, color: "#22c55e",               offsetPct: negPct + neuPct,     delay: 620 },
  ];

  const dominant = segs.reduce((a, b) => (a.pct >= b.pct ? a : b));
  const animKey = `${negPct}-${neuPct}-${posPct}`;
  const agoLabel = useAgoLabel(lastSyncTimestamp);

  // Count-up for dominant percentage
  const [displayPct, setDisplayPct] = useState(0);
  const rafRef = useRef<number>(0);
  useEffect(() => {
    cancelAnimationFrame(rafRef.current);
    const target = dominant.pct;
    let start: number | null = null;
    const dur = 900;
    const step = (ts: number) => {
      if (!start) start = ts;
      const p = Math.min((ts - start) / dur, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      setDisplayPct(Math.round(eased * target));
      if (p < 1) rafRef.current = requestAnimationFrame(step);
    };
    rafRef.current = requestAnimationFrame(step);
    return () => cancelAnimationFrame(rafRef.current);
  }, [animKey, dominant.pct]);

  return (
    <div className="w-full sm:w-[270px] shrink-0 rounded-xl border border-border bg-surface p-5 shadow-[0_1px_2px_rgba(28,23,52,0.06)]">
      <div className="flex items-start justify-between gap-2 mb-1">
        <div>
          <h3 className="text-sm font-semibold text-text">Sentiment snapshot</h3>
          <p className="mt-0.5 text-xs text-muted">Current mix, today</p>
        </div>
        {refreshError ? (
          <span className="shrink-0 rounded-full bg-critical-bg px-2 py-0.5 text-[11px] font-medium text-critical">couldn&apos;t refresh</span>
        ) : (
          <span className="text-[11px] text-muted shrink-0">{agoLabel}</span>
        )}
      </div>

      <div className="mt-3 flex items-center gap-4">
        {/* SVG Donut — pure CSS transitions */}
        <div className="relative shrink-0" style={{ width: 120, height: 120 }}>
          <svg
            key={animKey}
            width="120"
            height="120"
            viewBox="0 0 120 120"
            aria-label="Sentiment donut"
            role="img"
          >
            {/* Grey track */}
            <circle cx="60" cy="60" r={DONUT_R} fill="none" stroke="#e5e7eb" strokeWidth="14" />
            {/* Segments */}
            {total > 0 && segs.map((s) =>
              s.pct > 0 ? (
                <DonutSegment
                  key={`${s.label}-${animKey}`}
                  pct={s.pct}
                  color={s.color}
                  offsetPct={s.offsetPct}
                  animDelay={s.delay}
                />
              ) : null
            )}
          </svg>

          {/* Count-up label in center */}
          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
            <span
              className="text-xl font-bold leading-none tabular-nums"
              style={{
                color:
                  total === 0
                    ? "var(--color-muted)"
                    : dominant.color === "var(--color-critical)"
                      ? "var(--color-critical)"
                      : dominant.color,
              }}
            >
              {total === 0 ? "0" : `${displayPct}%`}
            </span>
            <span className="mt-0.5 text-[10px] font-medium text-muted leading-none">
              {total === 0 ? "no data" : dominant.label.toLowerCase()}
            </span>
          </div>
        </div>

        {/* Legend with animated progress bars */}
        <div className="flex flex-col gap-2.5 flex-1">
          {segs.map(({ label, pct: p, color }) => (
            <div key={label} className="flex flex-col gap-0.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5">
                  <span className="inline-block h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: color }} />
                  <span className="text-xs text-muted">{label}</span>
                </div>
                <span className="text-xs font-bold text-text tabular-nums">{p}%</span>
              </div>
              <div className="h-1 w-full rounded-full bg-border overflow-hidden">
                <div
                  className="h-full rounded-full"
                  style={{
                    width: `${p}%`,
                    backgroundColor: color,
                    transition: "width 1s cubic-bezier(0.34, 1.56, 0.64, 1)",
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ── Section wrapper ─────────────────────────────────────────────────────────

export function SignalTrendsSection({
  trendPoints,
  sentiment,
  isRefreshing,
  trendError,
  sentimentError,
  lastSyncTimestamp,
}: {
  trendPoints: ArticleTrendPoint[];
  sentiment: SentimentSnapshot;
  isRefreshing: boolean;
  trendError: boolean;
  sentimentError: boolean;
  lastSyncTimestamp: number | null;
}) {
  const stale = trendError || sentimentError;
  const state = isRefreshing ? "Refreshing..." : stale ? "Refresh failed" : lastSyncTimestamp ? "Updated" : "Initial snapshot";
  return (
    <section className="mt-8">
      <div className="mb-4 flex items-center gap-2">
        <h2 className="text-base font-semibold text-text">Signal trends</h2>
        <span
          className={`inline-block h-2 w-2 rounded-full ${stale ? "bg-amber-600" : "bg-green-500"} ${isRefreshing ? "animate-ping" : "animate-pulse"}`}
          aria-hidden="true"
        />
        <span key={state} className="nova-detail text-xs text-text">{state}</span>
      </div>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-stretch">
        <AnimatedSparkline points={trendPoints} refreshError={trendError} lastSyncTimestamp={lastSyncTimestamp} />
        <AnimatedDonut sentiment={sentiment} refreshError={sentimentError} lastSyncTimestamp={lastSyncTimestamp} />
      </div>
    </section>
  );
}
