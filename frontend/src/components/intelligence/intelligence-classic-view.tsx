"use client";

import { ArrowRight, ChevronDown, Plus, Search } from "lucide-react";
import { formatArticleTimestamp, formatLabel } from "@/lib/format";
import { PublisherLogo } from "@/components/publisher-logo";
import { Badge, toneForRisk, toneForSentiment } from "@/components/ui/badge";
import { PageAmbient } from "@/components/page-ambient";
import { CosmicPageHero } from "@/components/cosmic-page-hero";
import { focusRing } from "@/components/ui/button-styles";
import { PaginationFooter } from "@/components/ui/pagination-footer";
import {
  RISK_FILTERS,
  SENTIMENT_FILTERS,
  TOPIC_FILTERS,
  type IntelligenceViewProps,
} from "./intelligence-types";

export function IntelligenceClassicView({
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
  const canContinueInline = safePage === 1 && paginatedItems.length < filteredItems.length && pageSize < 500;

  return (
    <main className="relative min-h-screen overflow-hidden bg-canvas px-6 py-8 lg:px-8">
      <PageAmbient kind="intelligence" />
      <div className="relative z-10 mx-auto w-full max-w-[1500px]">
        <CosmicPageHero
          variant="intelligence"
          eyebrow="INTELLIGENCE"
          title="Intelligence Feed"
          description="Latest processed media intelligence with AI triage, semantic sentiment, deterministic risk scoring, and business-impact analysis."
          imageSrc="/intelligence-hero.png"
        />

        <div className="mt-4 flex flex-wrap items-center justify-end">
          <span className="page-live-chip" aria-live="polite">
            <span className="page-live-label">
              {error ? "Refresh failed" : refreshed ? `Updated ${refreshed.toLocaleTimeString()}` : "Initial snapshot"}
            </span>
          </span>
        </div>

        <div className="mt-6 rounded-[12px] border border-border bg-surface px-4 py-4 shadow-[0_2px_10px_rgba(28,23,52,0.04)]">
          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
              <label className="relative block min-w-0 flex-1">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
                <input
                  type="search"
                  value={search}
                  placeholder="Search articles, publishers, topics..."
                  className={`w-full rounded-[10px] border border-border bg-surface-raised py-2.5 pl-9 pr-3 text-[14px] text-text placeholder:text-muted focus:border-primary-border focus:outline-none ${focusRing}`}
                  onChange={(event) => onFilterChange(event.target.value, riskFilter, topicFilter, sentimentFilter, impactFilter, sortOrder, pageSize)}
                  aria-label="Search intelligence articles"
                />
              </label>

              <div className="flex items-center gap-3">
                <div className="relative">
                  <select
                    aria-label="Sort intelligence articles"
                    value={sortOrder}
                    onChange={(event) => onFilterChange(search, riskFilter, topicFilter, sentimentFilter, impactFilter, event.target.value, pageSize)}
                    className="appearance-none rounded-[10px] border border-border bg-surface-raised px-3 py-2 pr-8 text-[12px] font-medium text-text-body focus:border-primary-border focus:outline-none"
                  >
                    <option>Latest first</option>
                    <option>Oldest first</option>
                    <option>Highest risk first</option>
                  </select>
                  <ChevronDown className="pointer-events-none absolute right-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <span className="mt-2 mr-1 text-[12px] font-medium text-muted">Risk:</span>
              <div className="flex flex-wrap items-center gap-2">
                {RISK_FILTERS.map((filter) => (
                  <button
                    key={filter}
                    type="button"
                    onClick={() => onFilterChange(search, filter, topicFilter, sentimentFilter, impactFilter, sortOrder, pageSize)}
                    className={`rounded-full border px-3 py-1 text-[12px] font-medium transition-colors ${
                      riskFilter === filter ? "border-primary bg-primary text-white" : "border-border bg-surface-raised text-text-body"
                    }`}
                  >
                    {filter}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap gap-2 border-t border-border pt-3">
              <span className="mt-2 mr-1 text-[12px] font-medium text-muted">Sentiment:</span>
              <div className="flex flex-wrap items-center gap-2">
                {SENTIMENT_FILTERS.map((filter) => (
                  <button
                    key={filter}
                    type="button"
                    onClick={() => onFilterChange(search, riskFilter, topicFilter, filter, impactFilter, sortOrder, pageSize)}
                    className={`rounded-full border px-3 py-1 text-[12px] font-medium transition-colors ${
                      sentimentFilter === filter ? "border-primary bg-primary text-white" : "border-border bg-surface-raised text-text-body"
                    }`}
                  >
                    {filter}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap gap-2 border-t border-border pt-3">
              <span className="mt-2 mr-1 text-[12px] font-medium text-muted">Topic/Event:</span>
              <div className="flex flex-wrap items-center gap-2">
                {TOPIC_FILTERS.map((filter) => (
                  <button
                    key={filter}
                    type="button"
                    onClick={() => onFilterChange(search, riskFilter, filter, sentimentFilter, impactFilter, sortOrder, pageSize)}
                    className={`rounded-full border px-3 py-1 text-[12px] font-medium transition-colors ${
                      topicFilter === filter ? "border-primary bg-primary text-white" : "border-border bg-surface-raised text-text-body"
                    }`}
                  >
                    {filter}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap gap-2 border-t border-border pt-3">
              <span className="mt-2 mr-1 text-[12px] font-medium text-muted">Business Impact:</span>
              <div className="flex flex-wrap items-center gap-2">
                {businessImpactFilters.map((filter) => (
                  <button
                    key={filter}
                    type="button"
                    onClick={() => onFilterChange(search, riskFilter, topicFilter, sentimentFilter, filter, sortOrder, pageSize)}
                    className={`rounded-full border px-3 py-1 text-[12px] font-medium transition-colors ${
                      impactFilter === filter ? "border-primary bg-primary text-white" : "border-border bg-surface-raised text-text-body"
                    }`}
                  >
                    {filter}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        <div className="mt-4 flex items-center justify-between rounded-[12px] border border-border bg-surface px-4 py-3 shadow-[0_2px_10px_rgba(28,23,52,0.04)]">
          <div>
            <div className="text-[14px] font-semibold text-text">{filteredItems.length} articles match current filters</div>
            <div className="text-[12px] text-muted">Refine filters above or export this exact view</div>
          </div>
          <button
            type="button"
            onClick={onExportFeed}
            disabled={exportState === "generating"}
            className={`inline-flex items-center justify-center rounded-[8px] border border-primary px-4 py-2 text-[13px] font-semibold text-primary transition-colors hover:bg-primary hover:text-white disabled:opacity-50 ${focusRing}`}
          >
            {exportState === "generating" ? "Exporting..." : exportState === "generated" ? "Exported!" : exportState === "error" ? "Export failed" : "Export filtered feed"}
          </button>
        </div>

        <div className="mt-6 grid items-start gap-5 xl:grid-cols-[1.1fr_1.6fr]">
          <section className="nova-card intel-feature nova-spotlight relative isolate overflow-hidden rounded-[14px] border border-border bg-surface shadow-[0_4px_18px_rgba(28,23,52,0.06)] xl:sticky xl:top-20">
            <div className="border-b border-border px-4 py-3">
              <h2 className="text-[15px] font-semibold text-text">Featured Intelligence</h2>
            </div>

            {featuredItem ? (
              <div className="space-y-3 p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="inline-flex items-center rounded-full bg-critical-bg px-2.5 py-1 text-[11px] font-bold uppercase tracking-[0.12em] text-critical">
                    {formatLabel(featuredItem.risk_level)} {featuredItem.risk_score.toFixed(1)}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {featuredItem.sentiment && (
                      <Badge tone={toneForSentiment(featuredItem.sentiment)} className="px-2 py-1 text-[10px]">{formatLabel(featuredItem.sentiment)}</Badge>
                    )}
                    {featuredItem.monitoring_topic && (
                      <Badge className="px-2 py-1 text-[10px]">{formatLabel(featuredItem.monitoring_topic)}</Badge>
                    )}
                    {featuredItem.event_type && (
                      <Badge className="px-2 py-1 text-[10px]">{formatLabel(featuredItem.event_type)}</Badge>
                    )}
                  </div>
                </div>

                <h3 className="max-w-[92%] text-[28px] font-semibold leading-[1.15] tracking-[-0.04em] text-text">
                  {featuredItem.headline || featuredItem.title}
                </h3>

                <p className="max-h-[120px] overflow-hidden text-[15px] leading-7 text-muted">
                  {featuredItem.summary || featuredItem.executive_summary || "No summary available."}
                </p>

                <div className="flex items-center justify-between gap-3 border-t border-border pt-4">
                  <div className="flex items-center gap-3">
                    <PublisherLogo publisherName={featuredItem.publisher_name || featuredItem.source_name || "Nova Cops"} size={42} className="rounded-[10px]" />
                    <div>
                      <div className="text-[12px] font-semibold text-text">{featuredItem.publisher_name || featuredItem.source_name}</div>
                      <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-muted">
                        <time>{featuredItem.published_at ? formatArticleTimestamp(featuredItem.published_at) : "Unknown date"}</time>
                      </div>
                    </div>
                  </div>

                  <div className="text-right text-[11px] text-muted">
                    <div className="font-semibold text-text-body">Added to Nova Cops</div>
                    <time className="mt-1 block">{formatArticleTimestamp(featuredItem.collected_at)}</time>
                  </div>
                </div>

                <div className="rounded-[12px] border border-border bg-surface-raised p-4">
                  <p className="text-[10px] font-bold uppercase tracking-[0.15em] text-muted">Executive Summary</p>
                  <p className="mt-2 text-[14px] leading-6 text-text-body">{featuredItem.executive_summary || "No executive summary available."}</p>
                </div>

                <div className="flex flex-wrap items-center gap-4 border-t border-border pt-4 text-[12px] text-muted">
                  <div>
                    <div className="font-medium text-muted">Urgency</div>
                    <div className="mt-1 font-semibold text-text-body">{formatLabel(featuredItem.urgency)}</div>
                  </div>
                  <div>
                    <div className="font-medium text-muted">Escalation</div>
                    <div className="mt-1 font-semibold text-text-body">{formatLabel(featuredItem.escalation_action)}</div>
                  </div>
                  <div>
                    <div className="font-medium text-muted">Topic</div>
                    <div className="mt-1 font-semibold text-text-body">{formatLabel(featuredItem.monitoring_topic ?? featuredItem.event_type ?? "General")}</div>
                  </div>
                </div>

                <div className="border-t border-border pt-4">
                  <div className="mb-3 flex items-center gap-2 text-[12px] text-muted">
                    <span className="inline-flex items-center rounded bg-primary-soft px-1.5 py-0.5 text-[10px] font-bold text-primary">ADD-ON</span>
                    <span className="font-bold text-text">Confidence &amp; competitor context</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="text-[11px] font-medium text-muted">Confidence score</div>
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-border">
                      <div className="h-full bg-primary" style={{ width: `${Math.round(featuredItem.confidence * 100)}%` }} />
                    </div>
                    <div className="text-[12px] font-bold text-text tabular-nums">{Math.round(featuredItem.confidence * 100)}%</div>
                  </div>
                  <div className="mt-3">
                    <div className="mb-1.5 text-[11px] font-medium text-muted">Competitor mentions</div>
                    {featuredItem.competitor_mentions && featuredItem.competitor_mentions.length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {featuredItem.competitor_mentions.map((comp) => (
                          <span key={comp} className="inline-flex items-center rounded-full border border-border bg-surface-raised px-2.5 py-0.5 text-[11px] font-medium text-text-body">
                            {comp}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <div className="text-[11px] italic text-muted">No competitor mentions detected</div>
                    )}
                  </div>
                </div>

                <div className="space-y-4 border-t border-border pt-4">
                  <details open>
                    <summary className="cursor-pointer text-[12px] font-bold text-text">Why it matters</summary>
                    <p className="mt-1 text-[13px] leading-5 text-muted">{featuredItem.why_it_matters || "No context provided."}</p>
                  </details>
                  <div>
                    <h4 className="text-[12px] font-bold text-text">Recommended action</h4>
                    <p className="mt-1 text-[13px] leading-5 text-muted">{featuredItem.recommended_action || "No recommendation provided."}</p>
                  </div>
                </div>

                <div className="flex items-center gap-3 pt-2">
                  <button
                    type="button"
                    onClick={() => {
                      onSelectFeatured(featuredItem.article_id);
                      onOpenArticleReader(featuredItem.article_id);
                    }}
                    className="inline-flex flex-1 items-center justify-center gap-2 rounded-[10px] border border-border bg-surface px-3 py-2 text-[13px] font-semibold text-text transition-colors hover:bg-surface-raised"
                  >
                    View Article <ArrowRight className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ) : (
              <div className="p-6 text-center text-muted">
                <p className="text-[15px] font-medium">No intelligence matches these filters.</p>
                <button type="button" onClick={onResetFilters} className="mt-3 rounded-full border border-border bg-surface-raised px-3 py-1.5 text-[12px] font-medium text-text-body">
                  Clear filters
                </button>
              </div>
            )}
          </section>

          <section className="nova-card intel-feature nova-spotlight relative isolate overflow-hidden rounded-[14px] border border-border bg-surface shadow-[0_4px_18px_rgba(28,23,52,0.06)]">
            <div className="border-b border-border px-4 py-3">
              <h2 className="text-[15px] font-semibold text-text">Live Intelligence Queue</h2>
            </div>

            {error ? (
              <div className="p-6 text-center">
                <p className="text-[15px] font-medium text-text-body">{error}</p>
                <button type="button" onClick={onRetry} className="mt-3 rounded-full border border-border bg-surface-raised px-3 py-1.5 text-[12px] font-medium text-text-body">Retry</button>
              </div>
            ) : paginatedItems.length === 0 ? (
              <div className="p-6 text-center text-muted">No articles match the current filters.</div>
            ) : (
              <div>
                <div className="p-2">
                  {paginatedItems.map((item, index) => {
                    const tags = [item.monitoring_topic, item.event_type].filter(Boolean).slice(0, 2);
                    return (
                      <div key={item.article_id} data-new={arrived.has(item.article_id) || undefined} className="nova-article flex items-start gap-3 border-b border-border px-2 py-3 last:border-b-0 hover:border-border-strong hover:bg-surface-raised focus-within:border-border-strong focus-within:bg-surface-raised">
                        <div className="w-6 pt-2 text-right text-[12px] font-medium text-muted">{(safePage - 1) * pageSize + index + 1}</div>
                        <div className="flex shrink-0 pt-1"><PublisherLogo publisherName={item.publisher_name || item.source_name || "Nova Cops"} size={42} className="rounded-[10px]" /></div>

                        <div className="min-w-0 flex-1">
                          <div className="flex items-start justify-between gap-3">
                            <div className="min-w-0 flex-1">
                              <div className="line-clamp-2 text-[14px] font-semibold leading-[1.4] text-text">{item.headline || item.title}</div>
                              <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-muted">
                                <span>{item.publisher_name || item.source_name}</span>
                                <span>·</span>
                                <span>{item.published_at ? formatArticleTimestamp(item.published_at) : "Unknown date"}</span>
                                <span>·</span>
                                <span>Added: {formatArticleTimestamp(item.collected_at)}</span>
                              </div>
                            </div>

                            <button
                              type="button"
                              onClick={() => onOpenArticleReader(item.article_id)}
                              className="inline-flex shrink-0 items-center justify-center rounded-[8px] border border-border bg-surface px-2.5 py-1.5 text-[12px] font-medium text-text-body hover:bg-surface-raised"
                            >
                              View
                            </button>
                          </div>

                          <div className="mt-2 flex flex-wrap items-center gap-2">
                            <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] ${toneForRisk(item.risk_level)}`}>
                              {formatLabel(item.risk_level)} {item.risk_score.toFixed(1)}
                            </span>
                            {item.sentiment && (
                              <Badge tone={toneForSentiment(item.sentiment)} className="px-2 py-0.5 text-[10px]">
                                {formatLabel(item.sentiment)}
                              </Badge>
                            )}
                            {tags.map((tag, tagIdx) => (
                              <span key={`${item.article_id}-${tag}-${tagIdx}`} className="inline-flex items-center rounded-full border border-border bg-surface-raised px-2 py-0.5 text-[10px] font-medium text-text-body">
                                {formatLabel(tag ?? "Other")}
                              </span>
                            ))}
                          </div>
                          <div className="mt-1.5 flex flex-wrap items-center gap-4 text-[11px] text-muted">
                            <div className="flex items-center gap-1.5">
                              <span className={`h-1.5 w-1.5 rounded-full bg-${toneForRisk(item.urgency)}`} />
                              <span>Urgency: {item.urgency.toLowerCase()}</span>
                            </div>
                            {item.competitor_mentions && item.competitor_mentions.length > 0 && (
                              <div className="flex items-center gap-1">
                                <span>Mentions:</span>
                                <span className="text-text-body">{item.competitor_mentions.join(", ")}</span>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {canContinueInline && (
                  <div className="flex justify-center border-t border-border bg-surface px-4 py-2.5">
                    <button
                      type="button"
                      onClick={onLoadMoreInline}
                      className={`inline-flex items-center gap-1.5 rounded-lg border border-primary-border bg-primary-soft/50 px-3.5 py-1.5 text-xs font-semibold text-primary transition-colors hover:bg-primary hover:text-white ${focusRing}`}
                    >
                      <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                      Show 10 more articles ({Math.min(10, filteredItems.length - paginatedItems.length)})
                    </button>
                  </div>
                )}

                <PaginationFooter
                  totalItems={filteredItems.length}
                  page={safePage}
                  pageSize={pageSize}
                  onPageChange={onPageChange}
                  onPageSizeChange={(nextSize) => onFilterChange(search, riskFilter, topicFilter, sentimentFilter, impactFilter, sortOrder, nextSize)}
                  itemLabel="articles"
                  pageSizeOptions={[10, 20, 50, 100]}
                  maxPageSize={500}
                />

                <div className="flex justify-center border-t border-border bg-surface-raised p-4">
                  <button
                    type="button"
                    onClick={onOpenViewAll}
                    style={{ color: "#ffffff" }}
                    className={`inline-flex items-center justify-center rounded-[8px] bg-primary px-6 py-2 text-[13px] font-bold transition-colors hover:bg-primary-hover ${focusRing}`}
                  >
                    View Full Queue
                  </button>
                </div>
              </div>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}
