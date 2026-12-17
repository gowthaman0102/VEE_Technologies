"use client";
import { useDialogFocus } from "@/components/use-dialog-focus";

import { Skeleton } from "@/components/ui/skeleton";
import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Building2, Clock, X } from "lucide-react";
import { useAutoRefresh } from "@/lib/use-auto-refresh";
import Link from "next/link";

import { ArticleViewButton } from "@/components/article-view-button";
import { ArticleMetadata } from "@/components/article-metadata";
import { Badge, toneForRisk } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { PaginationFooter } from "@/components/ui/pagination-footer";
import {
  ArticleTrendPoint,
  DashboardArticleItem,
  DashboardArticleMetric,
  DashboardCompanyItem,
  DashboardOverview,
  getDashboardArticles,
  getDashboardCompanies,
  getDashboardOverview,
  getArticleTrend,
  getBusinessImpact,
  getBusinessImpactArticles,
  getSentimentTrend,
} from "@/lib/api";
import { formatLabel, formatRelativeTime } from "@/lib/format";
import { useLiveData, formatCatchupLabel } from "@/components/live-data-provider";

import { OverviewHero } from "./overview-hero";
import { OverviewMetricCard } from "./overview-metric-card";
import { PublisherLogo } from "./publisher-logo";
import { KpiArticleIcon, KpiIntelligenceIcon, KpiCompanyIcon, KpiHighRiskIcon, KpiCriticalRiskIcon } from "./kpi-icons";
import { SignalTrendsSection, SentimentSnapshot } from "./signal-trends-section";
import { TopEventTypesRow } from "./top-event-types-row";
import { QuickActionsRow } from "./quick-actions-row";
import { ScrollReveal } from "./scroll-reveal";


type SelectedMetric = DashboardArticleMetric | "companies" | `event:${string}`;

const ARTICLE_METRICS: Record<DashboardArticleMetric, { title: string; description: string }> = {
  total: { title: "All Articles", description: "Every article included in the Overview coverage total." },
  processed: { title: "Processed Intelligence Articles", description: "Articles with completed stored intelligence for active companies." },
  "high-risk": { title: "High Risk Articles", description: "Articles with the current high risk classification." },
  "critical-risk": { title: "Critical Risk Articles", description: "Articles with the current critical risk classification." },
};

function ArticleRow({ article }: { article: DashboardArticleItem }) {
  return (
    <article className="rounded-lg border border-border bg-surface-raised p-4">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 flex items-start gap-3">
          <PublisherLogo publisherName={article.publisher_name} size={40} className="mt-1" />
          <div>
            <ArticleMetadata publisherName={article.publisher_name} publishedAt={article.published_at} collectedAt={article.collected_at} compact />
            <h3 className="mt-2 break-words text-sm font-semibold leading-6 text-text">{article.title}</h3>
            <div className="mt-3 flex flex-wrap gap-2">
              {article.risk_level && <Badge tone={toneForRisk(article.risk_level)}>{formatLabel(article.risk_level)}{article.risk_score !== null ? ` · ${article.risk_score}` : ""}</Badge>}
              {article.event_type && <Badge>{formatLabel(article.event_type)}</Badge>}
              {article.business_impact && <Badge>{formatLabel(article.business_impact)}</Badge>}
              {article.sentiment && <Badge>{formatLabel(article.sentiment)}</Badge>}
            </div>
          </div>
        </div>
        <ArticleViewButton
          articleId={article.article_id}
          sourceUrl={article.url}
          sourceName={article.source_name}
          className="shrink-0 self-start"
        />
      </div>
    </article>
  );
}

function DetailModal({
  selectedMetric,
  articles,
  companies,
  detailCount,
  loading,
  error,
  onClose,
}: {
  selectedMetric: SelectedMetric;
  articles: DashboardArticleItem[];
  companies: DashboardCompanyItem[];
  detailCount: number;
  loading: boolean;
  error: string | null;
  onClose: () => void;
}) {
  const dialog = useDialogFocus<HTMLElement>(true);
  const isCompanies = selectedMetric === "companies";
  const eventCategory = selectedMetric.startsWith("event:")
    ? selectedMetric.slice("event:".length)
    : null;
  const articleConfig = isCompanies
    ? null
    : eventCategory
      ? { title: `${formatLabel(eventCategory)} Articles`, description: `Articles classified as ${formatLabel(eventCategory)} for the selected company and weekly range.` }
      : ARTICLE_METRICS[selectedMetric as DashboardArticleMetric];
  const title = articleConfig?.title ?? "Monitored Companies";

  // ── Pagination ───────────────────────────────────────────────────
  const [pageSize, setPageSize] = useState(20);
  const [page, setPage] = useState(1);
  const listRef = useRef<HTMLDivElement>(null);

  const totalItems = isCompanies ? companies.length : articles.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(page, totalPages);

  const pagedArticles = articles.slice((safePage - 1) * pageSize, safePage * pageSize);
  const pagedCompanies = companies.slice((safePage - 1) * pageSize, safePage * pageSize);

  const goToPage = (next: number) => {
    setPage(next);
    listRef.current?.scrollTo({ top: 0, behavior: "smooth" });
  };

  // ── Keyboard ────────────────────────────────────────────────────
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  // ── Rendered item range label ───────────────────────────────────
  const rangeStart = totalItems === 0 ? 0 : (safePage - 1) * pageSize + 1;
  const rangeEnd = Math.min(safePage * pageSize, totalItems);

  return createPortal(
              <div
                className="fixed inset-0 z-[60] flex items-center justify-center bg-text/40 p-3 sm:p-6"
              >
                <section
                  ref={dialog} role="dialog"
                  aria-modal="true"
                  aria-labelledby="kpi-detail-title"
                  className="flex h-[80dvh] max-h-[760px] w-full max-w-4xl min-h-0 flex-col overflow-hidden rounded-xl border border-border bg-surface shadow-[0_2px_8px_rgba(28,23,52,0.10)]"
                >
                  {/* ── Header ── */}
                  <header className="flex items-start justify-between gap-4 border-b border-border px-5 py-4 sm:px-6 shrink-0">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-[0.14em] text-primary">Overview Detail</p>
                      <h2 id="kpi-detail-title" className="mt-1 text-lg font-semibold text-text">{title}</h2>
                      <p className="mt-1 text-sm text-muted">
                        {loading
                          ? "Loading current data..."
                          : totalItems === 0
                            ? "0 items"
                            : `${detailCount.toLocaleString()} ${detailCount === 1 ? "item" : "items"} · showing ${rangeStart.toLocaleString()}–${rangeEnd.toLocaleString()}`}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={onClose}
                      aria-label="Close detail modal"
                      className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-border-strong bg-surface-raised text-text transition-colors hover:bg-critical-bg hover:border-critical hover:text-critical focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                    >
                      <X size={17} aria-hidden="true" />
                    </button>
                  </header>
                  {/* ── Scrollable body ── */}
                  <div ref={listRef} className="min-h-0 flex-1 overflow-y-auto px-5 py-5 sm:px-6">
                    {error ? (
                      <EmptyState title="Unable to load details" description={error} />
                    ) : loading ? (
                      <div className="space-y-3">
                        {Array.from({ length: 4 }).map((_, i) => (
                          <div key={i} className="rounded-lg border border-border bg-surface p-4">
                            <Skeleton className="h-6 w-1/3 mb-2" />
                            <Skeleton className="h-4 w-1/4" />
                          </div>
                        ))}
                      </div>
                    ) : isCompanies ? (
                      pagedCompanies.length === 0 ? (
                        <EmptyState title="No monitored companies found." />
                      ) : (
                        <div className="space-y-3">
                          {pagedCompanies.map((company) => (
                            <article key={company.id} className="rounded-lg border border-border bg-surface-raised p-4">
                              <div className="flex flex-wrap items-start justify-between gap-3">
                                <div>
                                  <h3 className="font-semibold text-text">{company.name}</h3>
                                  <p className="mt-1 text-sm text-muted">{company.is_active ? "Active monitoring" : "Inactive"}</p>
                                </div>
                                <Badge>{company.monitoring_topics.length} monitoring {company.monitoring_topics.length === 1 ? "category" : "categories"}</Badge>
                              </div>
                              {company.aliases.length > 0 && (
                                <p className="mt-3 text-sm text-body">Aliases: {company.aliases.join(", ")}</p>
                              )}
                            </article>
                          ))}
                        </div>
                      )
                    ) : pagedArticles.length === 0 ? (
                      <EmptyState
                        title={selectedMetric === "critical-risk" ? "No critical-risk articles found." : "No matching articles found."}
                      />
                    ) : (
                      <div className="space-y-3">
                        {pagedArticles.map((article) => (
                          <ArticleRow
                            key={`${article.article_id}-${article.risk_level ?? "article"}`}
                            article={article}
                          />
                        ))}
                      </div>
                    )}
                  </div>
                  {/* ── Pagination footer ── */}
                  {!loading && !error && totalItems > 0 && (
                    <footer className="shrink-0">
                      <PaginationFooter
                        totalItems={totalItems}
                        page={safePage}
                        pageSize={pageSize}
                        onPageChange={goToPage}
                        onPageSizeChange={(nextSize) => {
                          setPageSize(nextSize);
                          goToPage(1);
                        }}
                        itemLabel={isCompanies ? "companies" : "articles"}
                        pageSizeOptions={[10, 20, 50, 100, 200]}
                        maxPageSize={500}
                      />
                    </footer>
                  )}
                </section>
              </div>,
              document.body,
            );
}


function getSevenDayWindow(now = new Date()) {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 6, 0, 0, 0, 0);
  return {
    start: start.toISOString(),
    end: now.toISOString(),
  };
}

export function OverviewContent({ 
  initialOverview, 
  companyId,
  companyName,
  initialTrendPoints,
  initialSentiment,
  initialCategoryDistribution,
  timeWindow,
}: { 
  initialOverview: DashboardOverview;
  companyId: number;
  companyName: string;
  initialTrendPoints: ArticleTrendPoint[];
  initialSentiment: SentimentSnapshot;
  initialCategoryDistribution: Record<string, number>;
  timeWindow: { start: string, end: string };
}) {
  const [overview, setOverview] = useState<DashboardOverview>(initialOverview);

  // ── New widget state ──────────────────────────────────────────────────────
  const [trendPoints, setTrendPoints] = useState<ArticleTrendPoint[]>(initialTrendPoints);
  const [sentiment, setSentiment] = useState<SentimentSnapshot>(initialSentiment);
  const [categoryDistribution, setCategoryDistribution] = useState<Record<string, number>>(initialCategoryDistribution);
  const [categoryWindow, setCategoryWindow] = useState(timeWindow);
  const [lastSyncTimestamp, setLastSyncTimestamp] = useState<number | null>(null);

  // Per-widget error flags — keep last good data visible, show inline indicator
  const [trendError, setTrendError] = useState(false);
  const [sentimentError, setSentimentError] = useState(false);
  const [categoryError, setCategoryError] = useState(false);

  const { status: serverLiveStatus, coverage } = useLiveData();
  const [liveStatus, setLiveStatus] = useState<"live" | "updating" | "partial" | "failed">("live");
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const [selectedMetric, setSelectedMetric] = useState<SelectedMetric | null>(null);
  const [articles, setArticles] = useState<DashboardArticleItem[]>([]);
  const [companies, setCompanies] = useState<DashboardCompanyItem[]>([]);
  const [detailCount, setDetailCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshDashboard = useCallback(async () => {
    setLiveStatus("updating");
    const refreshWindow = getSevenDayWindow();
    const clientTz =
      typeof Intl !== "undefined"
        ? Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC"
        : "UTC";

    const kpiRefresh = getDashboardOverview(companyId).then(setOverview);

    const trendRefresh = getArticleTrend(
      refreshWindow.start,
      refreshWindow.end,
      "day",
      companyId,
      clientTz,
    )
      .then((pts) => {
        setTrendPoints(pts);
        setTrendError(false);
      })
      .catch((cause) => {
        setTrendError(true);
        throw cause;
      });

    const sentimentRefresh = getSentimentTrend(
      refreshWindow.start,
      refreshWindow.end,
      companyId,
    )
      .then((s) => {
        setSentiment({
          positive: s.positive,
          neutral: s.neutral,
          negative: s.negative,
        });
        setSentimentError(false);
      })
      .catch((cause) => {
        setSentimentError(true);
        throw cause;
      });

    const categoryRefresh = getBusinessImpact(
      refreshWindow.start,
      refreshWindow.end,
      companyId,
    )
      .then((b) => {
        setCategoryDistribution(b.category_distribution);
        setCategoryWindow(refreshWindow);
        setCategoryError(false);
      })
      .catch((cause) => {
        setCategoryError(true);
        throw cause;
      });

    const results = await Promise.allSettled([
      kpiRefresh,
      trendRefresh,
      sentimentRefresh,
      categoryRefresh,
    ]);
    const successes = results.filter((result) => result.status === "fulfilled").length;
    if (successes !== results.length) {
      setLiveStatus(successes ? "partial" : "failed");
      return;
    }
    setLiveStatus("live");
    const completed = new Date();
    setLastUpdated(completed);
    setLastSyncTimestamp(completed.getTime());
  }, [companyId]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void refreshDashboard();
    }, 0);
    return () => {
      window.clearTimeout(timer);
    };
  }, [refreshDashboard]);

  // ── Auto-refresh: all 4 sources + existing KPI data in one Promise.all ──
  useAutoRefresh(refreshDashboard, { intervalMs: 30_000 });

  const openMetric = async (metric: SelectedMetric) => {
    setSelectedMetric(metric);
    setLoading(true);
    setError(null);
    setArticles([]);
    setCompanies([]);
    setDetailCount(0);
    try {
      if (metric.startsWith("event:")) {
        const category = metric.slice("event:".length);
        const pageSize = 100;
        const firstPage = await getBusinessImpactArticles({
          company_id: companyId,
          category,
          start: categoryWindow.start,
          end: categoryWindow.end,
          page: 1,
          page_size: pageSize,
        });
        let allItems = firstPage.items;
        if (firstPage.total > allItems.length) {
          const totalPages = Math.ceil(firstPage.total / pageSize);
          const remainingPages = await Promise.all(
            Array.from({ length: totalPages - 1 }, (_, idx) =>
              getBusinessImpactArticles({
                company_id: companyId,
                category,
                start: categoryWindow.start,
                end: categoryWindow.end,
                page: idx + 2,
                page_size: pageSize,
              })
            )
          );
          allItems = [...allItems, ...remainingPages.flatMap((pageData) => pageData.items)];
        }
        setArticles(allItems);
        setDetailCount(firstPage.total);
      } else if (metric === "companies") {
        const response = await getDashboardCompanies();
        setCompanies(response.items);
        setDetailCount(response.count);
      } else {
        const response = await getDashboardArticles(metric as DashboardArticleMetric);
        setArticles(response.items);
        setDetailCount(response.count);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The detail data could not be loaded.");
    } finally {
      setLoading(false);
    }
  };

  const isRefreshing = liveStatus === "updating";
  const catchupBanner =
    serverLiveStatus === "catching_up"
      ? formatCatchupLabel(coverage)
      : null;
  const heroStatus = serverLiveStatus === "offline" ? "offline"
    : liveStatus !== "live" ? liveStatus
    : serverLiveStatus === "processing" ? "updating" : serverLiveStatus;

  return (
    <div className="flex flex-col">
      {/* Hero — always visible, no scroll animation needed */}
      <OverviewHero
        companyName={companyName}
        liveStatus={heroStatus}
        lastUpdated={lastUpdated}
        catchupBanner={heroStatus === "catching_up" ? catchupBanner : null}
      />

      {/* ── SECTION 1: COVERAGE KPIs ─────────────────────────────────────── */}
      <section className="mt-2">
        <ScrollReveal>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-text">Coverage</h2>
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-surface px-3 py-1 font-semibold text-text">
                <Building2 size={13} className="text-primary" aria-hidden="true" />
                {companyName}
              </span>
              <span suppressHydrationWarning className="rounded-full border border-border bg-surface px-3 py-1 font-medium text-text-body">
                {new Intl.DateTimeFormat(undefined, {
                  weekday: "short",
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                }).format(new Date())}
              </span>
              {lastUpdated && (
                <span suppressHydrationWarning className="inline-flex items-center gap-1.5 rounded-full border border-border bg-surface px-3 py-1 font-medium text-text-body">
                  <Clock size={12} className="text-primary" aria-hidden="true" />
                  Updated {formatRelativeTime(lastUpdated)}
                </span>
              )}
            </div>
          </div>
        </ScrollReveal>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {/* Each KPI card slides in with a staggered delay */}
          {[
            <OverviewMetricCard
              key="total"
              label="Total Articles"
              value={overview.total_articles}
              icon={KpiArticleIcon}
              iconColorClass="bg-primary-soft text-primary"
              sparklineColor="var(--color-primary)"
              onOpen={() => openMetric("total")}
            />,
            <OverviewMetricCard
              key="processed"
              label="Processed Intelligence"
              value={overview.processed_articles}
              icon={KpiIntelligenceIcon}
              iconColorClass="bg-primary-soft text-primary"
              sparklineColor="var(--color-primary)"
              onOpen={() => openMetric("processed")}
            />,
            <OverviewMetricCard
              key="companies"
              label="Monitored Companies"
              value={overview.total_companies}
              icon={KpiCompanyIcon}
              iconColorClass="bg-primary-soft text-primary"
              sparklineColor="var(--color-primary)"
              onOpen={() => openMetric("companies")}
            />,
            <OverviewMetricCard
              key="high"
              label="High Risk"
              value={overview.high_risk_items}
              icon={KpiHighRiskIcon}
              iconColorClass="bg-transparent text-critical"
              onOpen={() => openMetric("high-risk")}
            />,
            <OverviewMetricCard
              key="critical"
              label="Critical Risk"
              value={overview.critical_risk_items}
              icon={KpiCriticalRiskIcon}
              iconColorClass="bg-transparent text-medium"
              onOpen={() => openMetric("critical-risk")}
            />,
          ].map((card, i) => (
            <ScrollReveal key={`${companyId}-${card.key}`} delay={Math.min(i * 30, 90)} threshold={0.05}>
              {card}
            </ScrollReveal>
          ))}
        </div>
      </section>

      {/* ── SECTION 2: SIGNAL TRENDS ─────────────────────────────────────── */}
      <ScrollReveal threshold={0.08}>
        <SignalTrendsSection
          trendPoints={trendPoints}
          sentiment={sentiment}
          isRefreshing={isRefreshing}
          trendError={trendError}
          sentimentError={sentimentError}
          lastSyncTimestamp={lastSyncTimestamp}
        />
      </ScrollReveal>

      {/* ── SECTION 3: TOP EVENT TYPES ────────────────────────────────────── */}
      <ScrollReveal threshold={0.1}>
        <TopEventTypesRow
          categoryDistribution={categoryDistribution}
          refreshError={categoryError}
          onCategoryClick={(category) => void openMetric(`event:${category}`)}
        />
      </ScrollReveal>

      {/* ── SECTION 5: QUICK ACTIONS ─────────────────────────────────────── */}
      <ScrollReveal threshold={0.08}>
        <QuickActionsRow />
      </ScrollReveal>

      {/* ── Footer note ───────────────────────────────────────────────────── */}
      <ScrollReveal delay={90} threshold={0.1}>
        <p className="mt-6 text-xs text-muted">
          Note: &quot;Critical Signals&quot; article list removed from Overview · full feed lives on the{" "}
          <Link href="/intelligence" className="font-semibold text-primary hover:underline">
            Intelligence page
          </Link>
          .
        </p>
      </ScrollReveal>

      {selectedMetric && (
        <DetailModal
          key={selectedMetric}
          selectedMetric={selectedMetric}
          articles={articles}
          companies={companies}
          detailCount={detailCount}
          loading={loading}
          error={error}
          onClose={() => setSelectedMetric(null)}
        />
      )}
    </div>
  );
}
