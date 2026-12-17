"use client";

import { isPublisherUrl } from "@/lib/publisher-url";
import { resolveArticleBody } from "@/lib/article-content";
import { useEffect, useState } from "react";
import { useDialogFocus } from "./use-dialog-focus";
import { X, ExternalLink, Sparkles, ShieldAlert, CheckCircle2 } from "lucide-react";
import { ArticleDetail, getArticleDetail } from "@/lib/api";
import { EmptyState } from "./ui/empty-state";
import { formatLabel } from "@/lib/format";
import { Badge, toneForRisk, toneForSentiment } from "./ui/badge";

export function ArticleReaderModal({
  articleId,
  onClose,
}: {
  articleId: number;
  onClose: () => void;
}) {
  const dialog = useDialogFocus<HTMLElement>(true);
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchArticle = async () => {
      try {
        const data = await getArticleDetail(articleId);
        setArticle(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load article");
      } finally {
        setLoading(false);
      }
    };
    fetchArticle();
  }, [articleId]);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  const resolvedBody = article ? resolveArticleBody(article) : null;
  const briefSummary = article?.executive_summary || article?.summary;
  const hasIntelligenceBrief = Boolean(
    briefSummary || article?.why_it_matters || article?.recommended_action
  );

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center nova-reader-backdrop p-4 sm:p-6"
      role="presentation"
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <section
        ref={dialog}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="reader-title"
        className="nova-reader relative flex max-h-[85vh] w-full max-w-3xl flex-col overflow-hidden rounded-[16px] bg-white shadow-2xl"
      >
        <header className="flex shrink-0 items-center justify-between border-b border-border px-6 py-4">
          <div>
            <p className="text-[11px] font-bold tracking-[0.15em] text-muted uppercase">
              Article Reader
            </p>
          </div>
          <div className="flex items-center gap-2">
            {article && isPublisherUrl(article.url) && (
              <a
                href={article.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-sm font-semibold text-text hover:bg-surface-raised transition-colors"
              >
                Original <ExternalLink size={14} />
              </a>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Close reader"
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-border-strong bg-surface-raised text-text transition-colors hover:bg-critical-bg hover:border-critical hover:text-critical focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <X size={20} aria-hidden="true" />
            </button>
          </div>
        </header>

        <div className="overflow-y-auto px-6 py-5">
          {loading && (
            <div className="flex py-12 items-center justify-center">
              <p className="text-sm font-medium text-muted">Loading intelligence...</p>
            </div>
          )}

          {error && (
            <div className="flex py-10 items-center justify-center">
              <EmptyState title="Unable to load article" description={error} />
            </div>
          )}

          {article && (
            <div className="space-y-5">
              <div className="flex flex-col items-start gap-3">
                <div className="flex flex-wrap gap-2">
                  {article.risk_level && (
                    <Badge tone={toneForRisk(article.risk_level)}>
                      {formatLabel(article.risk_level)} Risk{article.risk_score !== null && article.risk_score !== undefined ? ` · ${article.risk_score.toFixed(1)}` : ""}
                    </Badge>
                  )}
                  {article.sentiment && (
                    <Badge tone={toneForSentiment(article.sentiment)}>
                      {formatLabel(article.sentiment)} Sentiment
                    </Badge>
                  )}
                  {article.event_type && <Badge>{formatLabel(article.event_type)}</Badge>}
                  {article.monitoring_topic && <Badge>{article.monitoring_topic}</Badge>}
                  {article.business_impact && <Badge>{formatLabel(article.business_impact)}</Badge>}
                  {article.urgency && (
                    <Badge tone={toneForRisk(article.urgency)}>
                      Urgency: {formatLabel(article.urgency)}
                    </Badge>
                  )}
                </div>
                <h1 id="reader-title" className="text-xl font-bold text-text leading-snug sm:text-2xl">
                  {article.title}
                </h1>
                <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
                  <span className="font-semibold uppercase tracking-wider text-body">
                    {article.publisher_name}
                    {article.publisher_country_name && article.publisher_country_name.toLowerCase() !== "unknown" && ` · ${article.publisher_country_name}`}
                  </span>
                  <span>·</span>
                  <span suppressHydrationWarning>
                    {article.published_at
                      ? new Intl.DateTimeFormat(undefined, { dateStyle: "long", timeStyle: "short" }).format(new Date(article.published_at))
                      : "Unknown date"}
                  </span>
                  {article.confidence !== null && article.confidence !== undefined && (
                    <>
                      <span>·</span>
                      <span>Confidence {Math.round(article.confidence * 100)}%</span>
                    </>
                  )}
                </div>
              </div>

              {hasIntelligenceBrief && (
                <div className="space-y-3 rounded-xl border border-primary-border/50 bg-surface-raised p-4">
                  {briefSummary && (
                    <div>
                      <h3 className="mb-1 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-primary">
                        <Sparkles size={13} aria-hidden="true" />
                        Executive Summary
                      </h3>
                      <p className="text-[14px] leading-relaxed text-text">{briefSummary}</p>
                    </div>
                  )}

                  {article.why_it_matters && article.why_it_matters !== briefSummary && (
                    <div className={briefSummary ? "border-t border-border pt-3" : ""}>
                      <h3 className="mb-1 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-text">
                        <ShieldAlert size={13} aria-hidden="true" />
                        Why It Matters
                      </h3>
                      <p className="text-[14px] leading-relaxed text-body">{article.why_it_matters}</p>
                    </div>
                  )}

                  {article.recommended_action && (
                    <div className="border-t border-border pt-3">
                      <h3 className="mb-1 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-text">
                        <CheckCircle2 size={13} aria-hidden="true" />
                        Recommended Action
                      </h3>
                      <p className="text-[14px] leading-relaxed text-body">{article.recommended_action}</p>
                    </div>
                  )}

                  {article.competitor_mentions && article.competitor_mentions.length > 0 && (
                    <div className="border-t border-border pt-3 flex flex-wrap items-center gap-1.5">
                      <span className="text-[11px] font-semibold uppercase tracking-wider text-muted mr-1">
                        Competitor Mentions:
                      </span>
                      {article.competitor_mentions.map((comp) => (
                        <span key={comp} className="rounded-full border border-border bg-white px-2.5 py-0.5 text-[11px] font-medium text-text">
                          {comp}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {resolvedBody && resolvedBody.text ? (
                <div className="article-reader-prose border-t border-border pt-4">
                  <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-muted">
                    {resolvedBody.isExcerptStub ? "Source Excerpt" : "Article Content"}
                  </h3>
                  <div className="whitespace-pre-wrap text-[15px] leading-relaxed text-text">
                    {resolvedBody.text}
                  </div>
                </div>
              ) : (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-surface-raised px-4 py-3 text-xs text-muted">
                  <span>Full publisher body was not provided in this RSS syndication feed.</span>
                  {isPublisherUrl(article.url) && (
                    <a
                      href={article.url!}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-primary hover:underline"
                    >
                      Read full article at {article.publisher_name} <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
