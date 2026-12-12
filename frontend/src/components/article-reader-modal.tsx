"use client";

import { isPublisherUrl } from "@/lib/publisher-url";
import { useEffect, useState } from "react";
import { useDialogFocus } from "./use-dialog-focus";
import { X, ExternalLink } from "lucide-react";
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

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center nova-reader-backdrop p-4 sm:p-6" role="presentation" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <section ref={dialog} tabIndex={-1} role="dialog" aria-modal="true" aria-labelledby="reader-title" className="nova-reader relative flex h-full max-h-[85vh] w-full max-w-4xl flex-col overflow-hidden rounded-[16px] bg-white shadow-2xl">
        <header className="flex items-center justify-between border-b border-border px-6 py-4">
          <div>
            <p className="text-[11px] font-bold tracking-[0.15em] text-muted uppercase">
              Article Reader
            </p>
          </div>
          <div className="flex items-center gap-2">
            {article && isPublisherUrl(article.url) && (
              <a href={article.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-sm font-semibold text-text hover:bg-surface-raised transition-colors">
                Original <ExternalLink size={14} />
              </a>
            )}
            <button type="button" onClick={onClose} aria-label="Close reader" className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-border-strong bg-surface-raised text-text transition-colors hover:bg-critical-bg hover:border-critical hover:text-critical focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary">
              <X size={20} aria-hidden="true" />
            </button>
          </div>
        </header>
        
        <div className="flex-1 overflow-y-auto px-6 py-6">
          {loading && (
            <div className="flex h-full items-center justify-center">
              <p className="text-sm font-medium text-muted">Loading intelligence...</p>
            </div>
          )}
          
          {error && (
            <div className="flex h-full items-center justify-center">
              <EmptyState title="Unable to load article" description={error} />
            </div>
          )}
          
          {article && (
            <div className="mx-auto max-w-3xl">
              <div className="mb-6 flex flex-col items-start gap-4">
                <div className="flex flex-wrap gap-2">
                  {article.risk_level && (
                    <Badge tone={toneForRisk(article.risk_level)}>
                      {formatLabel(article.risk_level)} Risk {article.risk_score !== null ? `· ${article.risk_score}` : ""}
                    </Badge>
                  )}
                  {article.sentiment && (
                    <Badge tone={toneForSentiment(article.sentiment)}>
                      {formatLabel(article.sentiment)} Sentiment
                    </Badge>
                  )}
                  {article.event_type && <Badge>{formatLabel(article.event_type)}</Badge>}
                  {article.monitoring_topic && <Badge>{article.monitoring_topic}</Badge>}
                </div>
                <h1 id="reader-title" className="text-2xl font-bold text-text leading-tight sm:text-3xl">
                  {article.title}
                </h1>
                <div className="flex items-center gap-2 text-sm text-muted">
                  <span className="font-semibold uppercase tracking-wider">{article.publisher_name}{article.publisher_country_name && ` · ${article.publisher_country_name}`}</span>
                  <span>·</span>
                  <span suppressHydrationWarning>{article.published_at ? new Intl.DateTimeFormat(undefined, { dateStyle: "long", timeStyle: "short" }).format(new Date(article.published_at)) : "Unknown date"}</span>
                </div>
              </div>
              
              <div className="prose prose-slate max-w-none prose-p:text-[15px] prose-p:leading-relaxed prose-headings:font-bold prose-a:text-primary">
                {article.executive_summary && (
                  <div className="mb-8 rounded-[12px] bg-surface-raised p-5 border border-border">
                    <h3 className="mb-2 text-sm font-bold text-text uppercase tracking-wide">Executive Summary</h3>
                    <p className="text-text">{article.executive_summary}</p>
                  </div>
                )}
                
                <div className="whitespace-pre-wrap text-text">
                  {article.cleaned_content || article.raw_content || article.description || "No full content available."}
                </div>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
