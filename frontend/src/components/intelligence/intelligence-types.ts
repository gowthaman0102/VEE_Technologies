import type { DashboardIntelligenceItem } from "@/lib/api";

export const RISK_FILTERS = ["All", "Critical Risk", "High Risk", "Medium Risk", "Low Risk"] as const;
export const TOPIC_FILTERS = ["All", "Regulatory Action", "Fraud Security", "OpenAI", "Other"] as const;
export const SENTIMENT_FILTERS = ["All", "Positive", "Neutral", "Negative"] as const;

export function getRiskMatchKey(risk: string | null | undefined): string {
  const normalized = (risk ?? "").toLowerCase();
  if (normalized.includes("critical")) return "Critical";
  if (normalized.includes("high")) return "High";
  if (normalized.includes("medium") || normalized.includes("moderate")) return "Medium";
  if (normalized.includes("low")) return "Low";
  return "Other";
}

export function getSeverityBadgeClass(risk: string | null | undefined): string {
  const key = getRiskMatchKey(risk);
  if (key === "Critical") return "border-critical-border bg-critical-bg text-critical";
  if (key === "High") return "border-orange-200 bg-orange-50 text-orange-700";
  if (key === "Medium") return "border-amber-200 bg-amber-50 text-amber-800";
  if (key === "Low") return "border-emerald-200 bg-emerald-50 text-emerald-700";
  return "border-border bg-surface-raised text-muted";
}

export function getUrgencyDotClass(urgency: string | null | undefined): string {
  const normalized = (urgency ?? "").toLowerCase();
  if (normalized.includes("critical")) return "bg-critical";
  if (normalized.includes("high")) return "bg-orange-500";
  if (normalized.includes("medium")) return "bg-amber-500";
  return "bg-emerald-500";
}

export type IntelligenceViewProps = {
  items: DashboardIntelligenceItem[];
  filteredItems: DashboardIntelligenceItem[];
  paginatedItems: DashboardIntelligenceItem[];
  featuredItem: DashboardIntelligenceItem | null;
  search: string;
  riskFilter: string;
  topicFilter: string;
  sentimentFilter: string;
  impactFilter: string;
  sortOrder: string;
  page: number;
  pageSize: number;
  businessImpactFilters: string[];
  arrived: Set<number>;
  refreshed: Date | null;
  error: string | null;
  exportState: "idle" | "generating" | "generated" | "error";
  onFilterChange: (
    nextSearch?: string,
    nextRiskFilter?: string,
    nextTopicFilter?: string,
    nextSentimentFilter?: string,
    nextImpactFilter?: string,
    nextSort?: string,
    nextPageSize?: number,
  ) => void;
  onResetFilters: () => void;
  onPageChange: (nextPage: number) => void;
  onLoadMoreInline: () => void;
  onSelectFeatured: (articleId: number) => void;
  onOpenArticleReader: (articleId: number) => void;
  onOpenViewAll: () => void;
  onExportFeed: () => void;
  onRetry: () => void;
};
