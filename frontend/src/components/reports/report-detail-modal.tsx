"use client";

import { useEffect, useState } from "react";
import {
  AlertCircle,
  CalendarRange,
  Check,
  Copy,
  Download,
  GitCompareArrows,
  Trash2,
  X,
} from "lucide-react";
import {
  API_BASE_URL,
  getReportSummary,
  type ReportBatchHistoryItem,
  type ReportSummary,
} from "@/lib/api";
import { useDialogFocus } from "@/components/use-dialog-focus";
import { dangerButton, focusRing, secondaryButton } from "@/components/ui/button-styles";
import {
  describeBatch,
  FORMAT_LABELS,
  formatCompactDateTime,
  formatStatusLabel,
  getFormatIcon,
  getStatusDotClass,
  getStatusPillClass,
} from "./report-utils";

type ReportDetailModalProps = {
  batch: ReportBatchHistoryItem | null;
  onClose: () => void;
  onDelete: (batch: ReportBatchHistoryItem) => void;
  onStartCompare?: (batch: ReportBatchHistoryItem) => void;
};

export function ReportDetailModal({
  batch,
  onClose,
  onDelete,
  onStartCompare,
}: ReportDetailModalProps) {
  const dialogRef = useDialogFocus<HTMLElement>(batch !== null);
  const [copiedId, setCopiedId] = useState(false);
  const [summary, setSummary] = useState<ReportSummary | null>(null);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [summaryError, setSummaryError] = useState("");
  const [snapshotFailed, setSnapshotFailed] = useState(false);

  useEffect(() => {
    if (!batch) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [batch, onClose]);

  useEffect(() => {
    let active = true;
    const timer = window.setTimeout(() => {
      setCopiedId(false);
      setSnapshotFailed(false);
      setSummary(null);
      setSummaryError("");

      if (!batch) return;
      const info = describeBatch(batch);
      if (info.scopeKey === "standard" && batch.status === "success") {
        setSummaryLoading(true);
        void getReportSummary({
          company_id: batch.company_id,
          start_date: batch.period_start,
          end_date: batch.period_end,
        })
          .then((data) => {
            if (active) setSummary(data);
          })
          .catch((cause) => {
            if (active) {
              setSummaryError(
                cause instanceof Error ? cause.message : "Summary preview unavailable.",
              );
            }
          })
          .finally(() => {
            if (active) setSummaryLoading(false);
          });
      } else {
        setSummaryLoading(false);
      }
    }, 0);

    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [batch]);

  if (!batch) return null;

  const info = describeBatch(batch);
  const Icon = info.Icon;
  const pngRecord = batch.formats.png;
  const canShowSnapshotPreview =
    info.scopeKey === "analytics" &&
    pngRecord?.status === "success" &&
    Boolean(pngRecord.filename) &&
    !snapshotFailed;

  const copyBatchId = async () => {
    try {
      await navigator.clipboard.writeText(batch.batch_id);
      setCopiedId(true);
      window.setTimeout(() => setCopiedId(false), 1800);
    } catch {
      // Ignore clipboard failures in restricted contexts.
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center nova-confirm-backdrop p-4 sm:p-6"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <section
        ref={dialogRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="report-detail-title"
        className="nova-reader flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-2xl"
      >
        <header className="flex items-start justify-between gap-4 border-b border-border bg-surface-raised px-6 py-4">
          <div className="flex items-start gap-3.5 min-w-0">
            <div className={`mt-0.5 flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border ${info.accentClass}`}>
              <Icon className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${info.badgeClass}`}>
                  {info.scopeLabel}
                </span>
                <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getStatusPillClass(batch.status)}`}>
                  <span className={`h-1.5 w-1.5 rounded-full ${getStatusDotClass(batch.status)}`} aria-hidden="true" />
                  {formatStatusLabel(batch.status)}
                </span>
              </div>
              <h2 id="report-detail-title" className="mt-1.5 break-words text-lg font-bold text-text">
                {info.title}
              </h2>
              <p className="mt-0.5 text-xs text-muted">{info.subtitle}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close report details"
            className={`inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-border-strong bg-surface text-text transition-colors hover:bg-critical-bg hover:border-critical hover:text-critical ${focusRing}`}
          >
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {/* Metadata grid */}
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-border bg-surface-raised p-3.5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">Coverage Period</p>
              <p className="mt-1.5 flex items-center gap-1.5 text-xs font-semibold text-text">
                <CalendarRange className="h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
                <span>{formatCompactDateTime(batch.period_start)}</span>
              </p>
              <p className="mt-0.5 pl-5 text-xs text-muted">to {formatCompactDateTime(batch.period_end)}</p>
            </div>

            <div className="rounded-xl border border-border bg-surface-raised p-3.5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">Generated At</p>
              <p className="mt-1.5 text-xs font-semibold text-text">
                {formatCompactDateTime(batch.generated_at)}
              </p>
              <p className="mt-0.5 text-[11px] text-muted">Company #{batch.company_id}</p>
            </div>

            <div className="rounded-xl border border-border bg-surface-raised p-3.5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">Batch Reference</p>
              <div className="mt-1.5 flex items-center justify-between gap-2">
                <code className="truncate font-mono text-xs text-text">{batch.batch_id}</code>
                <button
                  type="button"
                  onClick={() => void copyBatchId()}
                  aria-label="Copy batch ID"
                  className={`inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-border bg-surface text-muted hover:border-primary-border hover:text-primary ${focusRing}`}
                >
                  {copiedId ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                </button>
              </div>
              <p className="mt-0.5 text-[11px] text-muted">{copiedId ? "Copied to clipboard" : "Click icon to copy full ID"}</p>
            </div>
          </div>

          {/* Scope Chips */}
          {info.chips.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-[0.12em] text-muted">Report Parameters & Filters</p>
              <div className="flex flex-wrap gap-2">
                {info.chips.map((chip) => (
                  <span key={chip} className="inline-flex items-center rounded-full border border-border bg-surface-raised px-3 py-1 text-xs font-medium text-text-body">
                    {chip}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Error banner if failed */}
          {batch.error && (
            <div className="flex items-start gap-2.5 rounded-xl border border-critical-border bg-critical-bg px-4 py-3 text-sm text-critical">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <p>{batch.error}</p>
            </div>
          )}

          {/* Analytics Snapshot Preview */}
          {canShowSnapshotPreview && pngRecord && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-[0.12em] text-muted">Snapshot Preview</p>
              <div className="overflow-hidden rounded-xl border border-border bg-surface-raised p-2">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={`${API_BASE_URL}/reports/${pngRecord.id}/download`}
                  alt={info.title}
                  onError={() => setSnapshotFailed(true)}
                  className="max-h-[320px] w-full rounded-lg object-contain bg-white"
                />
              </div>
            </div>
          )}

          {/* Standard Report Period Intelligence Preview */}
          {info.scopeKey === "standard" && batch.status === "success" && (
            <div className="rounded-xl border border-border bg-surface-raised p-4">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                Period Intelligence Summary
              </p>
              {summaryLoading ? (
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {Array.from({ length: 4 }).map((_, index) => (
                    <div key={index} className="h-14 animate-pulse rounded-lg bg-border/60" />
                  ))}
                </div>
              ) : summaryError ? (
                <p className="mt-2 text-xs text-muted">{summaryError}</p>
              ) : summary ? (
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-lg border border-border bg-surface p-3">
                    <p className="text-[11px] text-muted">Articles Covered</p>
                    <p className="mt-1 text-xl font-bold tabular-nums text-text">{summary.total_articles.toLocaleString()}</p>
                  </div>
                  <div className="rounded-lg border border-border bg-surface p-3">
                    <p className="text-[11px] text-muted">Clustered Events</p>
                    <p className="mt-1 text-xl font-bold tabular-nums text-text">{summary.total_events.toLocaleString()}</p>
                  </div>
                  <div className="rounded-lg border border-border bg-surface p-3">
                    <p className="text-[11px] text-muted">Critical / High Risk</p>
                    <p className="mt-1 text-xl font-bold tabular-nums text-critical">
                      {(summary.critical_risk_count + summary.high_risk_count).toLocaleString()}
                    </p>
                  </div>
                  <div className="rounded-lg border border-border bg-surface p-3">
                    <p className="text-[11px] text-muted">Sentiment Split</p>
                    <p className="mt-1 text-xs font-semibold text-text">
                      <span className="text-emerald-700">+{summary.sentiment_balance.positive}</span>
                      {" / "}
                      <span className="text-muted">{summary.sentiment_balance.neutral}</span>
                      {" / "}
                      <span className="text-critical">-{summary.sentiment_balance.negative}</span>
                    </p>
                  </div>
                </div>
              ) : null}
            </div>
          )}

          {/* Deliverables list */}
          <div>
            <p className="mb-2.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Available Deliverables
            </p>
            <div className="divide-y divide-border rounded-xl border border-border bg-surface">
              {info.visibleFormats.map((formatKey) => {
                const item = batch.formats[formatKey];
                if (!item) return null;
                const FormatIcon = getFormatIcon(formatKey);
                const label = FORMAT_LABELS[formatKey] ?? formatKey.toUpperCase();
                const isReady = item.status === "success" && Boolean(item.filename) && Boolean(item.content_type);

                return (
                  <div key={formatKey} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border bg-surface-raised text-primary">
                        <FormatIcon className="h-4 w-4" aria-hidden="true" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-text">{label} Deliverable</p>
                        <p className="truncate text-xs text-muted">
                          {item.filename ?? `${label} file unavailable`}
                        </p>
                      </div>
                    </div>

                    {isReady ? (
                      <a
                        href={`${API_BASE_URL}/reports/${item.id}/download`}
                        className={`inline-flex items-center gap-1.5 rounded-lg border border-primary-border bg-primary-soft/60 px-3.5 py-2 text-xs font-semibold text-primary transition-colors hover:bg-primary hover:text-white ${focusRing}`}
                      >
                        <Download className="h-3.5 w-3.5" aria-hidden="true" />
                        Download {label}
                      </a>
                    ) : (
                      <span className={`inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-medium ${getStatusPillClass(item.status)}`}>
                        {formatStatusLabel(item.status)}
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-border bg-surface-raised px-6 py-4">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                onClose();
                onDelete(batch);
              }}
              className={dangerButton}
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
              Delete Batch
            </button>
            {info.canCompare && onStartCompare && (
              <button
                type="button"
                onClick={() => {
                  onClose();
                  onStartCompare(batch);
                }}
                className={secondaryButton}
              >
                <GitCompareArrows className="h-4 w-4 text-primary" aria-hidden="true" />
                Compare Period
              </button>
            )}
          </div>
          <button type="button" onClick={onClose} className={secondaryButton}>
            Close
          </button>
        </footer>
      </section>
    </div>
  );
}
