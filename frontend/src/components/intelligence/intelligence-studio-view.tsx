"use client";

import { useEffect, useRef } from "react";
import {
  Activity,
  ArrowRight,
  Download,
  Eye,
  Maximize2,
  RotateCcw,
  Search,
  ShieldAlert,
  X,
} from "lucide-react";
import { formatArticleTimestamp, formatLabel } from "@/lib/format";
import { PublisherLogo } from "@/components/publisher-logo";
import { Badge, toneForSentiment } from "@/components/ui/badge";
import { PageAmbient } from "@/components/page-ambient";
import { CosmicPageHero } from "@/components/cosmic-page-hero";
import { focusRing, inputClasses, primaryButton, secondaryButton } from "@/components/ui/button-styles";
import { PaginationFooter } from "@/components/ui/pagination-footer";
import {
  getSeverityBadgeClass,
  getUrgencyDotClass,
  SENTIMENT_FILTERS,
  TOPIC_FILTERS,
  type IntelligenceViewProps,
} from "./intelligence-types";

export function IntelligenceStudioView({
  items,
  filteredItems,
  paginatedItems,
  featuredItem,
  search,
  riskFilter,
  topicFilter,
  sentimentFilter,
  impactFilter,
  sortOrder,
  page,
  pageSize,
  businessImpactFilters,
  arrived,
  refreshed,
  error,
  exportState,
  onFilterChange,
  onResetFilters,
  onPageChange,
  onLoadMoreInline,
  onSelectFeatured,
  onOpenArticleReader,
  onOpenViewAll,
  onExportFeed,
  onRetry,
}: IntelligenceViewProps) {
  const totalPages = Math.max(1, Math.ceil(filteredItems.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const inspectorBodyRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    inspectorBodyRef.current?.scrollTo({ top: 0 });
  }, [featuredItem?.article_id]);

  const hasActiveFilters =
    Boolean(search.trim()) ||
    riskFilter !== "All" ||
    topicFilter !== "All" ||
    sentimentFilter !== "All" ||
    impactFilter !== "All";

  const canContinueInline =
    safePage === 1 && paginatedItems.length < filteredItems.length && pageSize < 500;

  const SEVERITY_TABS = [
    { id: "All", label: "All Signals", count: items.length },
    { id: "Critical Risk", label: "Critical" },
    { id: "High Risk", label: "High" },
    { id: "Medium Risk", label: "Medium" },
    { id: "Low Risk", label: "Low" },
  ] as const;

  return (
    <div className="relative min-h-[calc(100vh-74px)] overflow-x-clip bg-canvas px-4 pt-6 pb-10 sm:px-6 lg:px-8">
      <PageAmbient kind="intelligence" />
      <div className="relative z-10 mx-auto w-full max-w-[1440px]">
        <CosmicPageHero
          variant="intelligence"
          eyebrow="INTELLIGENCE STUDIO"
          imageSrc="/intelligence-hero.png"
          title="Live Intelligence Feed"
          description="Real-time AI-triaged articles with deterministic risk scoring, sentiment signals, competitor tracking, and recommended analyst actions."
        />

        {/* Compact Analyst Command & Filter Bar */}
        <section className="mt-5 rounded-2xl border border-border bg-surface p-4 shadow-[0_1px_2px_rgba(28,23,52,0.06)]">
          {/* Quick Severity Triage Tabs + Live Timing & Queue Actions */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
            <div role="tablist" aria-label="Filter by risk severity" className="flex flex-wrap gap-1.5">
              {SEVERITY_TABS.map((tab) => {
                const active = riskFilter === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    aria-selected={active}
                    onClick={() =>
                      onFilterChange(search, tab.id, topicFilter, sentimentFilter, impactFilter, sortOrder, pageSize)
                    }
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${focusRing} ${
                      active
                        ? "border-primary bg-primary text-white shadow-2xs"
                        : "border-transparent bg-surface-raised text-muted hover:border-border hover:text-text"
                    }`}
                  >
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <span
                suppressHydrationWarning
                aria-live="polite"
                className="inline-flex items-center gap-2 rounded-lg border border-border bg-surface-raised px-3 py-1.5 text-xs font-semibold text-text-body"
              >
                <span
                  className={`h-2 w-2 rounded-full ${error ? "bg-amber-500" : "bg-emerald-500 animate-pulse"}`}
                  aria-hidden="true"
                />
                <span>
                  {error
                    ? "Refresh failed"
                    : refreshed
                      ? `Live · Updated ${refreshed.toLocaleTimeString()}`
                      : `Live · ${items.length.toLocaleString()} Articles`}
                </span>
              </span>
              {hasActiveFilters && (
                <button
                  type="button"
                  onClick={onResetFilters}
                  className={`inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface-raised px-3 py-1.5 text-xs font-semibold text-primary hover:border-primary-border ${focusRing}`}
                >
                  <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                  Reset Filters
                </button>
              )}
              <button
                type="button"
                onClick={onOpenViewAll}
                className={`${secondaryButton} min-h-8 px-3 py-1.5 text-xs`}
              >
                <Maximize2 className="h-3.5 w-3.5" aria-hidden="true" />
                Full Queue Modal
              </button>
              <button
                type="button"
                onClick={onExportFeed}
                disabled={exportState === "generating" || filteredItems.length === 0}
                className={`${primaryButton} min-h-8 px-3.5 py-1.5 text-xs`}
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                {exportState === "generating"
                  ? "Exporting..."
                  : exportState === "generated"
                    ? "Exported!"
                    : exportState === "error"
                      ? "Export Failed"
                      : "Export Filtered Feed"}
              </button>
            </div>
          </div>

          {/* Search + Dropdown Controls */}
          <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-[1.8fr_repeat(4,minmax(0,1fr))]">
            <div className="relative sm:col-span-2 lg:col-span-1">
              <Search
                className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-muted"
                aria-hidden="true"
              />
              <input
                type="search"
                value={search}
                onChange={(event) =>
                  onFilterChange(
                    event.target.value,
                    riskFilter,
                    topicFilter,
                    sentimentFilter,
                    impactFilter,
                    sortOrder,
                    pageSize,
                  )
                }
                placeholder="Search headlines, publishers, topics..."
                aria-label="Search intelligence articles"
                className={`${inputClasses} h-9 pl-9 pr-8 py-1.5 text-xs`}
              />
              {search && (
                <button
                  type="button"
                  onClick={() =>
                    onFilterChange("", riskFilter, topicFilter, sentimentFilter, impactFilter, sortOrder, pageSize)
                  }
                  aria-label="Clear search"
                  className="absolute top-1/2 right-2.5 -translate-y-1/2 text-muted hover:text-text"
                >
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              )}
            </div>

            <select
              aria-label="Filter by sentiment"
              value={sentimentFilter}
              onChange={(event) =>
                onFilterChange(search, riskFilter, topicFilter, event.target.value, impactFilter, sortOrder, pageSize)
              }
              className="h-9 rounded-lg border border-border bg-surface-raised px-2.5 text-xs font-medium text-text focus:border-primary focus:outline-none"
            >
              {SENTIMENT_FILTERS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt === "All" ? "All Sentiments" : `Sentiment: ${opt}`}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by topic or event"
              value={topicFilter}
              onChange={(event) =>
                onFilterChange(search, riskFilter, event.target.value, sentimentFilter, impactFilter, sortOrder, pageSize)
              }
              className="h-9 rounded-lg border border-border bg-surface-raised px-2.5 text-xs font-medium text-text focus:border-primary focus:outline-none"
            >
              {TOPIC_FILTERS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt === "All" ? "All Topics" : opt}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by business impact"
              value={impactFilter}
              onChange={(event) =>
                onFilterChange(search, riskFilter, topicFilter, sentimentFilter, event.target.value, sortOrder, pageSize)
              }
              className="h-9 rounded-lg border border-border bg-surface-raised px-2.5 text-xs font-medium text-text focus:border-primary focus:outline-none"
            >
              {businessImpactFilters.map((opt) => (
                <option key={opt} value={opt}>
                  {opt === "All" ? "All Impact Areas" : formatLabel(opt)}
                </option>
              ))}
            </select>

            <select
              aria-label="Sort intelligence articles"
              value={sortOrder}
              onChange={(event) =>
                onFilterChange(search, riskFilter, topicFilter, sentimentFilter, impactFilter, event.target.value, pageSize)
              }
              className="h-9 rounded-lg border border-border bg-surface-raised px-2.5 text-xs font-medium text-text focus:border-primary focus:outline-none"
            >
              <option>Latest first</option>
              <option>Oldest first</option>
              <option>Highest risk first</option>
            </select>
          </div>
        </section>

        {/* Master-Detail Intelligence Workspace */}
        <div className="mt-5 grid items-start gap-5 xl:grid-cols-[1.35fr_1fr]">
          {/* LEFT: Filled Live Intelligence Queue (Natural Page Flow) */}
          <section className="overflow-hidden rounded-2xl border border-border bg-surface shadow-[0_1px_2px_rgba(28,23,52,0.06)]">
            <header className="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-surface-raised/60 px-5 py-3.5">
              <div className="flex items-center gap-2.5">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-primary-border bg-primary-soft text-primary">
                  <Activity className="h-4 w-4" aria-hidden="true" />
                </span>
                <div>
                  <h2 className="text-sm font-bold text-text">Live Intelligence Queue</h2>
                  <p className="text-[11px] text-muted">
                    Showing {paginatedItems.length} of {filteredItems.length.toLocaleString()} signals · Click a row to inspect brief
                  </p>
                </div>
              </div>
              <span className="rounded-full border border-border bg-surface px-2.5 py-0.5 text-[11px] font-semibold text-muted tabular-nums">
                Page {safePage} / {totalPages}
              </span>
            </header>

            {error ? (
              <div className="p-8 text-center">
                <p className="text-sm font-semibold text-text">{error}</p>
                <button type="button" onClick={onRetry} className={`${secondaryButton} mt-3 text-xs`}>
                  Retry Refresh
                </button>
              </div>
            ) : paginatedItems.length === 0 ? (
              <div className="px-6 py-12 text-center">
                <ShieldAlert className="mx-auto mb-3 h-7 w-7 text-muted" aria-hidden="true" />
                <p className="text-sm font-semibold text-text">No intelligence matches the current filters</p>
                <button type="button" onClick={onResetFilters} className={`${secondaryButton} mt-3 text-xs`}>
                  Clear Active Filters
                </button>
              </div>
            ) : (
              <div>
                <div className="divide-y divide-border">
                  {paginatedItems.map((item, index) => {
                    const isFocused = featuredItem?.article_id === item.article_id;
                    const tags = [item.monitoring_topic, item.event_type].filter(Boolean).slice(0, 2);
                    const rowNumber = (safePage - 1) * pageSize + index + 1;

                    return (
                      <div
                        key={item.article_id}
                        data-new={arrived.has(item.article_id) || undefined}
                        onClick={() => onSelectFeatured(item.article_id)}
                        className={`nova-article group cursor-pointer border-l-[3px] px-4 py-3.5 transition-colors sm:px-5 ${
                          isFocused
                            ? "border-l-primary bg-primary-soft/25"
                            : "border-l-transparent hover:bg-surface-raised/85"
                        }`}
                      >
                        <div className="flex items-start gap-3">
                          <span className="mt-1.5 w-6 shrink-0 text-right text-[11px] font-semibold tabular-nums text-muted">
                            {rowNumber}
                          </span>

                          <PublisherLogo
                            publisherName={item.publisher_name || item.source_name || "Nova Cops"}
                            size={38}
                            className="mt-0.5 shrink-0 rounded-[9px]"
                          />

                          <div className="min-w-0 flex-1">
                            <div className="flex items-start justify-between gap-3">
                              <h3 className="line-clamp-2 text-[14px] font-bold leading-snug text-text group-hover:text-primary">
                                {item.headline || item.title}
                              </h3>
                              <button
                                type="button"
                                onClick={(event) => {
                                  event.stopPropagation();
                                  onSelectFeatured(item.article_id);
                                  onOpenArticleReader(item.article_id);
                                }}
                                aria-label={`Read article ${item.headline || item.title}`}
                                className={`inline-flex shrink-0 items-center gap-1 rounded-lg border border-border bg-surface px-2.5 py-1.5 text-[11px] font-semibold text-body transition-colors hover:border-primary-border hover:bg-primary-soft/60 hover:text-primary ${focusRing}`}
                              >
                                <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                                View
                              </button>
                            </div>

                            <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11px] text-muted">
                              <span className="font-medium text-text-body">
                                {item.publisher_name || item.source_name}
                              </span>
                              <span>·</span>
                              <time>
                                {item.published_at ? formatArticleTimestamp(item.published_at) : "Unknown date"}
                              </time>
                              <span className="hidden sm:inline">·</span>
                              <span className="hidden sm:inline">
                                Added {formatArticleTimestamp(item.collected_at)}
                              </span>
                            </div>

                            <div className="mt-2 flex flex-wrap items-center gap-1.5">
                              <span
                                className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.06em] ${getSeverityBadgeClass(item.risk_level)}`}
                              >
                                {formatLabel(item.risk_level)} {item.risk_score.toFixed(1)}
                              </span>

                              {item.sentiment && (
                                <Badge tone={toneForSentiment(item.sentiment)} className="px-2 py-0.5 text-[10px]">
                                  {formatLabel(item.sentiment)}
                                </Badge>
                              )}

                              {tags.map((tag, tagIdx) => (
                                <span
                                  key={`${item.article_id}-${tag}-${tagIdx}`}
                                  className="inline-flex items-center rounded-full border border-border bg-surface-raised px-2 py-0.5 text-[10px] font-medium text-text-body"
                                >
                                  {formatLabel(tag ?? "Other")}
                                </span>
                              ))}

                              <span className="ml-auto inline-flex items-center gap-1 text-[11px] text-muted">
                                <span
                                  className={`h-1.5 w-1.5 rounded-full ${getUrgencyDotClass(item.urgency)}`}
                                  aria-hidden="true"
                                />
                                <span>{item.urgency.toLowerCase()}</span>
                              </span>
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Inline List Continuation Control */}
                {canContinueInline && (
                  <div className="flex flex-wrap items-center justify-center gap-2 border-t border-border bg-surface px-4 py-3">
                    <button
                      type="button"
                      onClick={onLoadMoreInline}
                      className={`inline-flex items-center gap-1.5 rounded-lg border border-primary-border bg-primary-soft/60 px-4 py-1.5 text-xs font-semibold text-primary transition-colors hover:bg-primary hover:text-white ${focusRing}`}
                    >
                      Continue list (+{Math.min(10, filteredItems.length - paginatedItems.length)} more articles)
                    </button>
                    <button
                      type="button"
                      onClick={onOpenViewAll}
                      className={`${secondaryButton} min-h-8 px-3 py-1.5 text-xs`}
                    >
                      Open Full Queue Modal
                    </button>
                  </div>
                )}

                <PaginationFooter
                  totalItems={filteredItems.length}
                  page={safePage}
                  pageSize={pageSize}
                  onPageChange={onPageChange}
                  onPageSizeChange={(nextSize) =>
                    onFilterChange(search, riskFilter, topicFilter, sentimentFilter, impactFilter, sortOrder, nextSize)
                  }
                  itemLabel="articles"
                  pageSizeOptions={[10, 20, 50, 100]}
                  maxPageSize={500}
                />
              </div>
            )}
          </section>

          {/* RIGHT: Sticky Intelligence Brief Inspector */}
          <aside className="nova-card flex flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-[0_1px_2px_rgba(28,23,52,0.06)] xl:sticky xl:top-20 xl:max-h-[calc(100vh-6rem)]">
            <header className="flex shrink-0 items-center justify-between gap-2 border-b border-border bg-surface-raised/60 px-5 py-3.5">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-primary">
                  Intelligence Brief
                </p>
                <h2 className="text-sm font-bold text-text">Selected Signal Inspector</h2>
              </div>
              {featuredItem && (
                <span
                  className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-[0.06em] ${getSeverityBadgeClass(featuredItem.risk_level)}`}
                >
                  {formatLabel(featuredItem.risk_level)} {featuredItem.risk_score.toFixed(1)}
                </span>
              )}
            </header>

            {featuredItem ? (
              <div ref={inspectorBodyRef} className="min-h-0 flex-1 space-y-4 overflow-y-auto p-5">
                <div className="flex flex-wrap gap-1.5">
                  {featuredItem.sentiment && (
                    <Badge tone={toneForSentiment(featuredItem.sentiment)} className="px-2 py-0.5 text-[10px]">
                      {formatLabel(featuredItem.sentiment)}
                    </Badge>
                  )}
                  {featuredItem.monitoring_topic && (
                    <Badge className="px-2 py-0.5 text-[10px]">
                      {formatLabel(featuredItem.monitoring_topic)}
                    </Badge>
                  )}
                  {featuredItem.event_type && (
                    <Badge className="px-2 py-0.5 text-[10px]">
                      {formatLabel(featuredItem.event_type)}
                    </Badge>
                  )}
                </div>

                <h3 className="text-lg font-bold leading-snug text-text">
                  {featuredItem.headline || featuredItem.title}
                </h3>

                <div className="flex items-center justify-between gap-3 border-y border-border py-3">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <PublisherLogo
                      publisherName={featuredItem.publisher_name || featuredItem.source_name || "Nova Cops"}
                      size={36}
                      className="shrink-0 rounded-[9px]"
                    />
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-text">
                        {featuredItem.publisher_name || featuredItem.source_name}
                      </p>
                      <p className="text-[11px] text-muted">
                        Published {featuredItem.published_at ? formatArticleTimestamp(featuredItem.published_at) : "Unknown"}
                      </p>
                    </div>
                  </div>
                  <div className="text-right text-[11px] text-muted shrink-0">
                    <p className="font-semibold text-text-body">Ingested</p>
                    <p>{formatArticleTimestamp(featuredItem.collected_at)}</p>
                  </div>
                </div>

                {/* Executive Summary */}
                <div className="rounded-xl border border-border bg-surface-raised p-3.5">
                  <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted">
                    Executive Summary
                  </p>
                  <p className="mt-1.5 text-xs leading-relaxed text-text-body">
                    {featuredItem.executive_summary || featuredItem.summary || "No executive summary available."}
                  </p>
                </div>

                {/* 3-Tile Decision Matrix */}
                <div className="grid grid-cols-3 gap-2">
                  <div className="rounded-xl border border-border bg-surface-raised p-2.5">
                    <p className="text-[10px] font-medium text-muted">Urgency</p>
                    <p className="mt-0.5 truncate text-xs font-bold text-text">
                      {formatLabel(featuredItem.urgency)}
                    </p>
                  </div>
                  <div className="rounded-xl border border-border bg-surface-raised p-2.5">
                    <p className="text-[10px] font-medium text-muted">Escalation</p>
                    <p className="mt-0.5 truncate text-xs font-bold text-text">
                      {formatLabel(featuredItem.escalation_action)}
                    </p>
                  </div>
                  <div className="rounded-xl border border-border bg-surface-raised p-2.5">
                    <p className="text-[10px] font-medium text-muted">Impact</p>
                    <p className="mt-0.5 truncate text-xs font-bold text-text">
                      {formatLabel(featuredItem.business_impact ?? featuredItem.monitoring_topic ?? "General")}
                    </p>
                  </div>
                </div>

                {/* Confidence & Competitor Context */}
                <div className="rounded-xl border border-border bg-surface-raised p-3.5">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="font-semibold text-text">AI Confidence Score</span>
                    <span className="font-bold tabular-nums text-primary">
                      {Math.round(featuredItem.confidence * 100)}%
                    </span>
                  </div>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-border">
                    <div
                      className="h-full rounded-full bg-primary transition-all duration-300"
                      style={{ width: `${Math.round(featuredItem.confidence * 100)}%` }}
                    />
                  </div>
                  {featuredItem.competitor_mentions && featuredItem.competitor_mentions.length > 0 && (
                    <div className="mt-3 flex flex-wrap items-center gap-1.5">
                      <span className="text-[10px] font-semibold text-muted">Competitors:</span>
                      {featuredItem.competitor_mentions.map((comp) => (
                        <span
                          key={comp}
                          className="rounded-full border border-border bg-surface px-2 py-0.5 text-[10px] font-medium text-text-body"
                        >
                          {comp}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {/* Why It Matters & Recommended Action */}
                <div className="space-y-3 text-xs">
                  <div>
                    <h4 className="font-bold text-text">Why It Matters</h4>
                    <p className="mt-1 leading-relaxed text-muted">
                      {featuredItem.why_it_matters || "No strategic context provided."}
                    </p>
                  </div>
                  <div>
                    <h4 className="font-bold text-text">Recommended Action</h4>
                    <p className="mt-1 leading-relaxed text-muted">
                      {featuredItem.recommended_action || "No specific recommendation provided."}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => onOpenArticleReader(featuredItem.article_id)}
                  className={`${primaryButton} w-full`}
                >
                  Read Full Article
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            ) : (
              <div className="px-5 py-10 text-center text-xs text-muted">
                <p className="font-semibold text-text">No signal selected</p>
                <p className="mt-1">Adjust filters or select an article from the queue.</p>
              </div>
            )}
          </aside>
        </div>
      </div>
    </div>
  );
}
