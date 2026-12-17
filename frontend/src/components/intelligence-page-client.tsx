"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { X } from "lucide-react";
import {
  generateReport,
  getDashboardIntelligence,
  type DashboardIntelligenceItem,
} from "@/lib/api";
import { formatArticleTimestamp, formatLabel } from "@/lib/format";
import { useAutoRefresh } from "@/lib/use-auto-refresh";
import { useDialogFocus } from "@/components/use-dialog-focus";
import { PublisherLogo } from "@/components/publisher-logo";
import { Badge, toneForRisk, toneForSentiment } from "@/components/ui/badge";
import { PaginationFooter } from "@/components/ui/pagination-footer";
import { ArticleReaderModal } from "@/components/article-reader-modal";
import {
  getRiskMatchKey,
  type IntelligenceViewProps,
} from "@/components/intelligence/intelligence-types";
// Reversible Intelligence style boundary:
// Swap IntelligenceStudioView <-> IntelligenceClassicView below to revert only the Intelligence page styling
// while preserving the filled queue (10+ rows / list continuation), PaginationFooter, Threshold UI, and Globe.
import { IntelligenceStudioView } from "@/components/intelligence/intelligence-studio-view";
// import { IntelligenceClassicView } from "@/components/intelligence/intelligence-classic-view";

type Props = {
  initialItems: DashboardIntelligenceItem[];
};

function matchesTopic(item: DashboardIntelligenceItem, filter: string): boolean {
  const source = [
    item.monitoring_topic,
    item.event_type,
    item.company_name,
    item.title,
    item.summary,
    item.why_it_matters,
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();

  switch (filter) {
    case "High Risk":
      return getRiskMatchKey(item.risk_level) === "High";
    case "Medium Risk":
      return getRiskMatchKey(item.risk_level) === "Medium";
    case "Low Risk":
      return getRiskMatchKey(item.risk_level) === "Low";
    case "Regulatory Action":
      return /regulatory|compliance|legal|oversight|sanction|policy/i.test(source);
    case "Fraud Security":
      return /fraud|security|cyber|breach|phishing|malware|misuse/i.test(source);
    case "OpenAI":
      return /openai/i.test(source);
    case "Other":
      return !/regulatory|compliance|legal|oversight|sanction|policy|fraud|security|cyber|breach|phishing|malware|misuse|openai/i.test(source);
    default:
      return true;
  }
}

export function IntelligencePageClient({ initialItems }: Props) {
  const router = useRouter();
  const [items, setItems] = useState<DashboardIntelligenceItem[]>(initialItems);
  const [pageSize, setPageSize] = useState<number>(10);
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("All");
  const [topicFilter, setTopicFilter] = useState("All");
  const [sentimentFilter, setSentimentFilter] = useState("All");
  const [impactFilter, setImpactFilter] = useState("All");
  const [sortOrder, setSortOrder] = useState("Latest first");
  const [page, setPage] = useState(1);

  const [refreshed, setRefreshed] = useState<Date | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [featuredArticleId, setFeaturedArticleId] = useState<number | null>(null);
  const [readerArticleId, setReaderArticleId] = useState<number | null>(null);
  const [viewAllOpen, setViewAllOpen] = useState(false);
  const [modalPage, setModalPage] = useState(1);
  const [modalPageSize, setModalPageSize] = useState(20);
  const modalListRef = useRef<HTMLDivElement>(null);

  const dialog = useDialogFocus<HTMLElement>(viewAllOpen);
  const knownIds = useRef(new Set(initialItems.map((item) => item.article_id)));
  const [arrived, setArrived] = useState<Set<number>>(new Set());

  useEffect(() => {
    if (!arrived.size) return;
    const timer = window.setTimeout(() => setArrived(new Set()), 8000);
    return () => window.clearTimeout(timer);
  }, [arrived]);

  const refreshBusy = useRef(false);
  const fetchItems = async () => {
    if (document.hidden || refreshBusy.current) return;
    refreshBusy.current = true;
    try {
      const data = await getDashboardIntelligence(10000);
      const added = data.items
        .map((item) => item.article_id)
        .filter((id) => !knownIds.current.has(id));
      for (const id of added) knownIds.current.add(id);
      if (added.length) setArrived(new Set(added));
      setItems(data.items);
      setRefreshed(new Date());
      setError(null);
    } catch {
      setError("Could not refresh intelligence.");
    } finally {
      refreshBusy.current = false;
    }
  };

  useAutoRefresh(fetchItems, { intervalMs: 15000 });

  const filteredItems = useMemo(() => {
    const query = search.trim().toLowerCase();
    let nextItems = [...items];

    if (query) {
      nextItems = nextItems.filter((item) => {
        const haystack = [
          item.title,
          item.headline,
          item.publisher_name,
          item.source_name,
          item.company_name,
          item.monitoring_topic,
          item.event_type,
          item.summary,
          item.executive_summary,
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();

        return haystack.includes(query);
      });
    }

    if (riskFilter !== "All") {
      nextItems = nextItems.filter(
        (item) => getRiskMatchKey(item.risk_level) === riskFilter.replace(" Risk", ""),
      );
    }

    if (sentimentFilter !== "All") {
      nextItems = nextItems.filter(
        (item) => item.sentiment?.toLowerCase() === sentimentFilter.toLowerCase(),
      );
    }

    if (topicFilter !== "All") {
      nextItems = nextItems.filter((item) => matchesTopic(item, topicFilter));
    }

    if (impactFilter !== "All") {
      nextItems = nextItems.filter((item) => item.business_impact === impactFilter);
    }

    nextItems.sort((a, b) => {
      const aTime = a.published_at ? new Date(a.published_at).getTime() : 0;
      const bTime = b.published_at ? new Date(b.published_at).getTime() : 0;

      if (sortOrder === "Oldest first") {
        return aTime - bTime;
      }
      if (sortOrder === "Highest risk first") {
        return (b.risk_score ?? 0) - (a.risk_score ?? 0);
      }
      return bTime - aTime;
    });

    return nextItems;
  }, [items, search, riskFilter, topicFilter, sentimentFilter, impactFilter, sortOrder]);

  const totalPages = Math.max(1, Math.ceil(filteredItems.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const paginatedItems = filteredItems.slice((safePage - 1) * pageSize, safePage * pageSize);
  const featuredItem =
    filteredItems.find((item) => item.article_id === featuredArticleId) ?? filteredItems[0] ?? null;

  const handleFilterChange = (
    nextSearch?: string,
    nextRiskFilter?: string,
    nextTopicFilter?: string,
    nextSentimentFilter?: string,
    nextImpactFilter?: string,
    nextSort?: string,
    nextPageSize?: number,
  ) => {
    if (nextSearch !== undefined) setSearch(nextSearch);
    if (nextRiskFilter !== undefined) setRiskFilter(nextRiskFilter);
    if (nextTopicFilter !== undefined) setTopicFilter(nextTopicFilter);
    if (nextSentimentFilter !== undefined) setSentimentFilter(nextSentimentFilter);
    if (nextImpactFilter !== undefined) setImpactFilter(nextImpactFilter);
    if (nextSort !== undefined) setSortOrder(nextSort);
    if (nextPageSize !== undefined) setPageSize(nextPageSize);
    setPage(1);
    setFeaturedArticleId(null);
  };

  const resetFilters = () => {
    setSearch("");
    setRiskFilter("All");
    setTopicFilter("All");
    setSentimentFilter("All");
    setImpactFilter("All");
    setPage(1);
    setFeaturedArticleId(null);
  };

  const businessImpactFilters = useMemo(() => {
    const impacts = new Set(items.map((i) => i.business_impact).filter(Boolean) as string[]);
    return ["All", ...Array.from(impacts).sort()];
  }, [items]);

  const [exportState, setExportState] = useState<"idle" | "generating" | "generated" | "error">("idle");

  const handleExportFeed = async () => {
    const companyId = items[0]?.company_id;
    if (!companyId || filteredItems.length === 0) return;

    setExportState("generating");
    try {
      await generateReport({
        company_id: companyId,
        report_type: "all_history",
        report_scope: "intelligence_export",
        scope_metadata: {
          search_filter: search,
          risk_filter: riskFilter,
          topic_filter: topicFilter,
          sentiment_filter: sentimentFilter,
          impact_filter: impactFilter,
          sort_order: sortOrder,
        },
      });
      setExportState("generated");
      router.push("/reports");
    } catch {
      setExportState("error");
      setTimeout(() => setExportState("idle"), 3000);
    }
  };

  const viewProps: IntelligenceViewProps = {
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
    onFilterChange: handleFilterChange,
    onResetFilters: resetFilters,
    onPageChange: setPage,
    onLoadMoreInline: () => setPageSize((current) => Math.min(500, current + 10)),
    onSelectFeatured: setFeaturedArticleId,
    onOpenArticleReader: setReaderArticleId,
    onOpenViewAll: () => {
      setModalPage(1);
      setViewAllOpen(true);
    },
    onExportFeed: () => void handleExportFeed(),
    onRetry: () => void fetchItems(),
  };

  const modalTotalPages = Math.max(1, Math.ceil(filteredItems.length / modalPageSize));
  const safeModalPage = Math.min(modalPage, modalTotalPages);
  const modalItems = filteredItems.slice(
    (safeModalPage - 1) * modalPageSize,
    safeModalPage * modalPageSize,
  );

  return (
    <>
      <IntelligenceStudioView {...viewProps} />

      {/* Article reader popup */}
      {readerArticleId !== null && (
        <ArticleReaderModal articleId={readerArticleId} onClose={() => setReaderArticleId(null)} />
      )}

      {/* View all articles popup */}
      {viewAllOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-text/40 p-4 sm:p-6"
          role="presentation"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget) setViewAllOpen(false);
          }}
        >
          <section
            ref={dialog}
            onKeyDown={(event) => {
              if (event.key === "Escape") setViewAllOpen(false);
            }}
            role="dialog"
            aria-modal="true"
            aria-labelledby="view-all-title"
            className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-2xl"
          >
            <header className="flex shrink-0 items-center justify-between gap-4 border-b border-border px-5 py-4 sm:px-6">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.15em] text-primary">
                  Intelligence Feed
                </p>
                <h2 id="view-all-title" className="mt-1 text-xl font-bold text-text">
                  All Articles
                  <span className="ml-2 text-[15px] font-medium text-muted">
                    · {filteredItems.length.toLocaleString()}
                  </span>
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setViewAllOpen(false)}
                aria-label="Close all articles"
                className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-border-strong bg-surface-raised text-text transition-colors hover:bg-critical-bg hover:border-critical hover:text-critical focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
              >
                <X size={18} aria-hidden="true" />
              </button>
            </header>

            <div ref={modalListRef} className="flex-1 overflow-y-auto bg-surface-raised px-4 py-4">
              <div className="space-y-2">
                {modalItems.map((item, index) => {
                  const tags = [item.monitoring_topic, item.event_type].filter(Boolean).slice(0, 2);
                  return (
                    <div
                      key={item.article_id}
                      className="nova-article flex items-start gap-3 rounded-xl border border-border bg-surface px-3 py-3 transition-colors hover:border-border-strong hover:bg-surface-raised focus-within:border-border-strong focus-within:bg-surface-raised"
                    >
                      <div className="w-6 pt-1 text-right text-[12px] font-medium text-muted">
                        {(safeModalPage - 1) * modalPageSize + index + 1}
                      </div>
                      <div className="flex shrink-0 pt-0.5">
                        <PublisherLogo
                          publisherName={item.publisher_name || item.source_name || "Nova Cops"}
                          size={38}
                          className="rounded-[8px]"
                        />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0 flex-1">
                            <div className="line-clamp-2 text-[13px] font-semibold leading-[1.4] text-text">
                              {item.headline || item.title}
                            </div>
                            <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-muted">
                              <span>{item.publisher_name || item.source_name}</span>
                              <span>·</span>
                              <span>
                                {item.published_at ? formatArticleTimestamp(item.published_at) : "Unknown date"}
                              </span>
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={() => {
                              setViewAllOpen(false);
                              setReaderArticleId(item.article_id);
                            }}
                            className="inline-flex shrink-0 items-center justify-center rounded-[8px] border border-border bg-surface px-2.5 py-1.5 text-[12px] font-medium text-text-body transition-colors hover:bg-surface-raised"
                          >
                            View
                          </button>
                        </div>
                        <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                          <span
                            className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] ${toneForRisk(item.risk_level)}`}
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
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <footer className="shrink-0">
              <PaginationFooter
                totalItems={filteredItems.length}
                page={safeModalPage}
                pageSize={modalPageSize}
                onPageChange={(nextPage) => {
                  setModalPage(nextPage);
                  modalListRef.current?.scrollTo({ top: 0, behavior: "smooth" });
                }}
                onPageSizeChange={(nextSize) => {
                  setModalPageSize(nextSize);
                  setModalPage(1);
                  modalListRef.current?.scrollTo({ top: 0, behavior: "smooth" });
                }}
                itemLabel="articles"
                pageSizeOptions={[10, 20, 50, 100, 200]}
                maxPageSize={500}
              />
            </footer>
          </section>
        </div>
      )}
    </>
  );
}
