import {
  BarChart3,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  Layers,
  Search,
  ShieldAlert,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { ReportBatchHistoryItem } from "@/lib/api";

export type ReportScopeKey =
  | "all"
  | "standard"
  | "analytics"
  | "search"
  | "intelligence"
  | "impact";

export type ReportTypeOption = "daily" | "weekly" | "monthly" | "custom";
export type TimeModeOption = "media" | "ingestion";
export type StatusFilter = "all" | "success" | "processing" | "failed";
export type SortOption = "newest" | "oldest" | "period_newest";

export const FORMAT_LABELS: Record<string, string> = {
  pdf: "PDF",
  xlsx: "Excel",
  csv: "CSV",
  png: "PNG",
};

export const FORMAT_KEYS = ["pdf", "xlsx", "csv", "png"] as const;

export const BUSINESS_IMPACT_CATEGORIES = [
  "financial",
  "operational",
  "legal",
  "regulatory",
  "cybersecurity",
  "reputation",
  "customer",
  "product",
  "market",
  "competitive",
] as const;

export type ScopeMeta = {
  scopeKey: Exclude<ReportScopeKey, "all">;
  scopeLabel: string;
  title: string;
  subtitle: string;
  detailLine: string;
  chips: string[];
  visibleFormats: readonly string[];
  canCompare: boolean;
  Icon: LucideIcon;
  accentClass: string;
  badgeClass: string;
  searchCorpus: string;
};

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function formatCompactDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function formatShortDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(date);
}

export function formatReportType(value: string): string {
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function formatTemplateLabel(template?: string | null): string {
  if (!template) return "Detailed";
  if (template === "executive") return "Brief summary";
  if (template === "board_ready") return "Board summary";
  if (template === "detailed") return "Full report";
  if (template === "snapshot") return "Snapshot";
  return formatReportType(template);
}

export function formatStatusLabel(status: string | null | undefined): string {
  const safe = (status ?? "").toLowerCase();
  if (safe.includes("pending")) return "Pending";
  if (safe.includes("processing")) return "Processing";
  if (safe.includes("failed") || safe.includes("error")) return "Failed";
  if (safe.includes("success")) return "Success";
  return safe ? safe.charAt(0).toUpperCase() + safe.slice(1) : "Unknown";
}

export function getStatusPillClass(status: string | null | undefined): string {
  const safe = (status ?? "").toLowerCase();
  if (safe.includes("success") || safe.includes("deliver") || safe.includes("active")) {
    return "border-emerald-200 bg-emerald-50 text-emerald-700";
  }
  if (safe.includes("fail") || safe.includes("error")) {
    return "border-critical-border bg-critical-bg text-critical";
  }
  if (safe.includes("pending") || safe.includes("processing") || safe.includes("retry")) {
    return "border-amber-200 bg-amber-50 text-amber-800";
  }
  return "border-border bg-surface-raised text-muted";
}

export function getStatusDotClass(status: string | null | undefined): string {
  const safe = (status ?? "").toLowerCase();
  if (safe.includes("success") || safe.includes("deliver") || safe.includes("active")) {
    return "bg-emerald-500";
  }
  if (safe.includes("fail") || safe.includes("error")) {
    return "bg-critical";
  }
  if (safe.includes("pending") || safe.includes("processing") || safe.includes("retry")) {
    return "bg-amber-500";
  }
  return "bg-muted";
}

export function percentageChange(previous: number, current: number): string {
  if (previous === 0) return current === 0 ? "0.0%" : "—";
  const change = ((current - previous) / previous) * 100;
  return `${change > 0 ? "+" : ""}${change.toFixed(1)}%`;
}

export function getBatchScopeKey(batch: ReportBatchHistoryItem): Exclude<ReportScopeKey, "all"> {
  if (batch.report_scope === "analytics_snapshot") return "analytics";
  if (batch.report_scope === "search_results") return "search";
  if (batch.report_scope === "intelligence_export") return "intelligence";
  if (batch.report_scope === "business_impact") return "impact";
  return "standard";
}

export function formatFilterEntries(filters: unknown): string[] {
  if (!filters || typeof filters !== "object") return [];
  return Object.entries(filters as Record<string, unknown>)
    .filter(([, value]) => value !== null && value !== undefined && value !== "" && value !== "All")
    .map(([key, value]) => `${formatReportType(key)}: ${String(value)}`);
}

export function describeBatch(batch: ReportBatchHistoryItem): ScopeMeta {
  const scopeKey = getBatchScopeKey(batch);
  const meta = (batch.scope_metadata ?? {}) as Record<string, unknown>;
  const canCompare = scopeKey === "standard" && batch.status === "success";

  if (scopeKey === "analytics") {
    const preset = typeof meta.preset === "string" ? meta.preset.toUpperCase() : "Custom";
    return {
      scopeKey,
      scopeLabel: "Analytics Snapshot",
      title: `Analytics Snapshot · ${preset}`,
      subtitle: "Visual dashboard capture",
      detailLine: `Range preset: ${preset} · PNG snapshot`,
      chips: [`Preset: ${preset}`, "PNG Snapshot"],
      visibleFormats: ["png"],
      canCompare: false,
      Icon: BarChart3,
      accentClass: "border-indigo-200 bg-indigo-50 text-indigo-700",
      badgeClass: "border-indigo-200 bg-indigo-50/80 text-indigo-700",
      searchCorpus: `analytics snapshot ${preset} ${batch.batch_id}`.toLowerCase(),
    };
  }

  if (scopeKey === "search") {
    const mode = typeof meta.mode === "string" ? formatReportType(meta.mode) : "Search";
    const query = typeof meta.query === "string" && meta.query.trim() ? meta.query.trim() : "";
    const count = typeof meta.article_count === "number"
      ? meta.article_count
      : typeof meta.article_ids_count === "number"
        ? meta.article_ids_count
        : null;
    const filterChips = formatFilterEntries(meta.filters);
    const chips = [
      `${mode} search`,
      ...(count !== null ? [`${count} ${count === 1 ? "article" : "articles"}`] : []),
      ...filterChips.slice(0, 2),
    ];
    return {
      scopeKey,
      scopeLabel: "Search Report",
      title: query ? `Search · “${query}”` : `${mode} Search Report`,
      subtitle: `${mode} search results export`,
      detailLine: `${mode}${count !== null ? ` · ${count} articles` : ""}`,
      chips,
      visibleFormats: ["pdf", "xlsx", "csv"],
      canCompare: false,
      Icon: Search,
      accentClass: "border-violet-200 bg-violet-50 text-violet-700",
      badgeClass: "border-violet-200 bg-violet-50/80 text-violet-700",
      searchCorpus: `search report ${mode} ${query} ${filterChips.join(" ")} ${batch.batch_id}`.toLowerCase(),
    };
  }

  if (scopeKey === "intelligence") {
    const matchingTotal = typeof meta.matching_total === "number" ? meta.matching_total : null;
    const inlineFilters = {
      search: meta.search_filter,
      risk: meta.risk_filter,
      topic: meta.topic_filter,
      sentiment: meta.sentiment_filter,
      impact: meta.impact_filter,
    };
    const filterChips = formatFilterEntries(meta.filters ?? inlineFilters);
    const chips = [
      ...(matchingTotal !== null ? [`${matchingTotal} matching articles`] : []),
      ...(filterChips.length > 0 ? filterChips.slice(0, 2) : ["All analyzed articles"]),
    ];
    return {
      scopeKey,
      scopeLabel: "Intelligence Export",
      title: "Intelligence Feed Export",
      subtitle: filterChips.length > 0 ? filterChips.slice(0, 2).join(" · ") : "All analyzed intelligence articles",
      detailLine: matchingTotal !== null ? `${matchingTotal} matching articles` : "Filtered intelligence feed",
      chips,
      visibleFormats: ["pdf", "xlsx", "csv"],
      canCompare: false,
      Icon: Layers,
      accentClass: "border-sky-200 bg-sky-50 text-sky-700",
      badgeClass: "border-sky-200 bg-sky-50/80 text-sky-700",
      searchCorpus: `intelligence export ${filterChips.join(" ")} ${batch.batch_id}`.toLowerCase(),
    };
  }

  if (scopeKey === "impact") {
    const rawCat = typeof meta.category === "string" ? meta.category : "Business impact";
    const category = formatReportType(rawCat);
    const count = typeof meta.article_count === "number"
      ? meta.article_count
      : typeof meta.article_ids_count === "number"
        ? meta.article_ids_count
        : null;
    const chips = [
      category,
      ...(count !== null ? [`${count} ${count === 1 ? "article" : "articles"}`] : []),
    ];
    return {
      scopeKey,
      scopeLabel: "Business Impact",
      title: `Business Impact · ${category}`,
      subtitle: "Category impact briefing",
      detailLine: count !== null ? `${category} · ${count} articles` : category,
      chips,
      visibleFormats: ["pdf", "xlsx", "csv"],
      canCompare: false,
      Icon: ShieldAlert,
      accentClass: "border-emerald-200 bg-emerald-50 text-emerald-700",
      badgeClass: "border-emerald-200 bg-emerald-50/80 text-emerald-700",
      searchCorpus: `business impact ${category} ${batch.batch_id}`.toLowerCase(),
    };
  }

  const cadence = formatReportType(batch.report_type);
  const templateLabel = formatTemplateLabel(batch.report_template);
  const dateBasis = meta.time_mode === "ingestion" ? "Added to Nova Cops" : "Published date";
  const chips = [
    templateLabel,
    dateBasis,
    ...(typeof meta.article_ids_count === "number" ? [`${meta.article_ids_count} articles`] : []),
  ];

  return {
    scopeKey: "standard",
    scopeLabel: "Standard Report",
    title: `${cadence} Executive Report`,
    subtitle: `${templateLabel} · ${dateBasis}`,
    detailLine: `${templateLabel} · ${dateBasis}`,
    chips,
    visibleFormats: ["pdf", "xlsx", "csv"],
    canCompare,
    Icon: FileText,
    accentClass: "border-primary-border bg-primary-soft text-primary",
    badgeClass: "border-primary-border bg-primary-soft/80 text-primary",
    searchCorpus: `standard ${cadence} ${templateLabel} ${dateBasis} ${batch.batch_id}`.toLowerCase(),
  };
}

export function getFormatIcon(formatKey: string): LucideIcon {
  if (formatKey === "xlsx" || formatKey === "csv") return FileSpreadsheet;
  if (formatKey === "png") return ImageIcon;
  return FileText;
}
