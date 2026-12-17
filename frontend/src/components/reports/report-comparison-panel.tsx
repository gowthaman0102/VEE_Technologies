"use client";

import { ArrowLeftRight, ArrowRight, GitCompareArrows, RefreshCcw } from "lucide-react";
import type { ReportBatchHistoryItem, ReportSummary } from "@/lib/api";
import { inputClasses, secondaryButton } from "@/components/ui/button-styles";
import {
  formatCompactDateTime,
  formatReportType,
  formatTemplateLabel,
  percentageChange,
} from "./report-utils";

export type ReportComparisonState = {
  previousBatch: ReportBatchHistoryItem;
  currentBatch: ReportBatchHistoryItem;
  previous: ReportSummary;
  current: ReportSummary;
};

type ReportComparisonPanelProps = {
  comparableBatches: ReportBatchHistoryItem[];
  selectedBatchIds: string[];
  comparison: ReportComparisonState | null;
  comparing: boolean;
  comparisonError: string;
  onSelectPair: (nextIds: string[]) => void;
};

function batchOptionLabel(batch: ReportBatchHistoryItem): string {
  return `${formatReportType(batch.report_type)} (${formatTemplateLabel(batch.report_template)}) · ${formatCompactDateTime(batch.period_start)} → ${formatCompactDateTime(batch.period_end)}`;
}

export function ReportComparisonPanel({
  comparableBatches,
  selectedBatchIds,
  comparison,
  comparing,
  comparisonError,
  onSelectPair,
}: ReportComparisonPanelProps) {
  const firstId = selectedBatchIds[0] ?? "";
  const secondId = selectedBatchIds[1] ?? "";

  const handleFirstChange = (nextFirst: string) => {
    if (!nextFirst) {
      onSelectPair(secondId ? [secondId] : []);
      return;
    }
    if (nextFirst === secondId) return;
    onSelectPair(secondId ? [nextFirst, secondId] : [nextFirst]);
  };

  const handleSecondChange = (nextSecond: string) => {
    if (!nextSecond) {
      onSelectPair(firstId ? [firstId] : []);
      return;
    }
    if (nextSecond === firstId) return;
    onSelectPair(firstId ? [firstId, nextSecond] : [nextSecond]);
  };

  const comparisonMetrics = comparison
    ? [
        { label: "Total Articles", previous: comparison.previous.total_articles, current: comparison.current.total_articles },
        { label: "Clustered Events", previous: comparison.previous.total_events, current: comparison.current.total_events },
        { label: "Critical Risk", previous: comparison.previous.critical_risk_count, current: comparison.current.critical_risk_count },
        { label: "High Risk", previous: comparison.previous.high_risk_count, current: comparison.current.high_risk_count },
        { label: "Medium Risk", previous: comparison.previous.medium_risk_count, current: comparison.current.medium_risk_count },
        { label: "Low Risk", previous: comparison.previous.low_risk_count, current: comparison.current.low_risk_count },
        { label: "Positive Sentiment", previous: comparison.previous.sentiment_balance.positive, current: comparison.current.sentiment_balance.positive },
        { label: "Neutral Sentiment", previous: comparison.previous.sentiment_balance.neutral, current: comparison.current.sentiment_balance.neutral },
        { label: "Negative Sentiment", previous: comparison.previous.sentiment_balance.negative, current: comparison.current.sentiment_balance.negative },
      ]
    : [];

  return (
    <section
      className="rounded-2xl border border-border bg-surface p-5 shadow-[0_1px_2px_rgba(28,23,52,0.06)] sm:p-6"
      aria-labelledby="report-comparison-studio-title"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-primary-border bg-primary-soft text-primary">
            <GitCompareArrows className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h2 id="report-comparison-studio-title" className="text-base font-bold text-text">
              Period-over-Period Comparison
            </h2>
            <p className="mt-0.5 text-xs text-muted">
              Compare coverage volume, risk escalation, and sentiment shifts across any two completed Standard reports.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => onSelectPair([])}
          disabled={comparing || selectedBatchIds.length === 0}
          className={`${secondaryButton} min-h-9 px-3.5 text-xs`}
        >
          Clear Selection
        </button>
      </div>

      {comparableBatches.length < 2 ? (
        <div className="mt-5 rounded-xl border border-dashed border-border bg-surface-raised px-6 py-10 text-center">
          <GitCompareArrows className="mx-auto mb-3 h-7 w-7 text-muted" aria-hidden="true" />
          <p className="text-sm font-semibold text-text">At least two completed Standard reports are needed</p>
          <p className="mx-auto mt-1 max-w-md text-xs text-muted">
            Generate two Standard reports across different periods to analyze coverage and risk changes side by side.
          </p>
        </div>
      ) : (
        <>
          <div className="mt-5 grid items-end gap-3 rounded-xl border border-border bg-surface-raised p-4 lg:grid-cols-[1fr_auto_1fr]">
            <label className="text-xs font-semibold text-body">
              First Period
              <select
                value={firstId}
                onChange={(event) => handleFirstChange(event.target.value)}
                disabled={comparing}
                className={`mt-1.5 ${inputClasses}`}
              >
                <option value="">Select a Standard report...</option>
                {comparableBatches.map((batch) => (
                  <option key={batch.batch_id} value={batch.batch_id} disabled={batch.batch_id === secondId}>
                    {batchOptionLabel(batch)}
                  </option>
                ))}
              </select>
            </label>

            <div className="hidden pb-2.5 text-muted lg:flex">
              <ArrowLeftRight className="h-4 w-4" aria-hidden="true" />
            </div>

            <label className="text-xs font-semibold text-body">
              Second Period
              <select
                value={secondId}
                onChange={(event) => handleSecondChange(event.target.value)}
                disabled={comparing}
                className={`mt-1.5 ${inputClasses}`}
              >
                <option value="">Select a second Standard report...</option>
                {comparableBatches.map((batch) => (
                  <option key={batch.batch_id} value={batch.batch_id} disabled={batch.batch_id === firstId}>
                    {batchOptionLabel(batch)}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {comparisonError && (
            <p role="alert" className="mt-4 rounded-xl border border-critical-border bg-critical-bg px-4 py-3 text-xs font-medium text-critical">
              {comparisonError}
            </p>
          )}

          {comparing ? (
            <div className="mt-5 flex items-center justify-center gap-2 rounded-xl border border-border bg-surface-raised py-12 text-sm text-muted">
              <RefreshCcw className="h-4 w-4 animate-spin text-primary" aria-hidden="true" />
              <span>Loading period comparison metrics...</span>
            </div>
          ) : comparison ? (
            <div className="nova-comparison mt-5 space-y-5">
              {/* Period Banner */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-primary-border/60 bg-primary-soft/35 px-4 py-3 text-xs">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold text-text">Older:</span>
                  <span className="text-text-body">
                    {formatCompactDateTime(comparison.previousBatch.period_start)} → {formatCompactDateTime(comparison.previousBatch.period_end)}
                  </span>
                </div>
                <ArrowRight className="hidden h-4 w-4 text-primary sm:block" aria-hidden="true" />
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold text-text">Newer:</span>
                  <span className="text-text-body">
                    {formatCompactDateTime(comparison.currentBatch.period_start)} → {formatCompactDateTime(comparison.currentBatch.period_end)}
                  </span>
                </div>
              </div>

              {/* 4 Delta Highlight Cards */}
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  {
                    label: "Total Articles",
                    prev: comparison.previous.total_articles,
                    curr: comparison.current.total_articles,
                  },
                  {
                    label: "Clustered Events",
                    prev: comparison.previous.total_events,
                    curr: comparison.current.total_events,
                  },
                  {
                    label: "Critical + High Risk",
                    prev: comparison.previous.critical_risk_count + comparison.previous.high_risk_count,
                    curr: comparison.current.critical_risk_count + comparison.current.high_risk_count,
                  },
                  {
                    label: "Negative Sentiment",
                    prev: comparison.previous.sentiment_balance.negative,
                    curr: comparison.current.sentiment_balance.negative,
                  },
                ].map((card) => {
                  const diff = card.curr - card.prev;
                  const pct = percentageChange(card.prev, card.curr);
                  return (
                    <div key={card.label} className="rounded-xl border border-border bg-surface-raised p-4">
                      <p className="text-xs font-medium text-muted">{card.label}</p>
                      <div className="mt-2 flex items-baseline justify-between gap-2">
                        <span className="text-2xl font-bold tabular-nums text-text">{card.curr.toLocaleString()}</span>
                        <span className="rounded-full border border-primary-border bg-primary-soft px-2 py-0.5 text-[11px] font-bold text-primary">
                          {pct}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-muted">
                        Baseline {card.prev.toLocaleString()} ({diff > 0 ? `+${diff}` : diff})
                      </p>
                    </div>
                  );
                })}
              </div>

              {/* Full Breakdown Table */}
              <div className="overflow-x-auto rounded-xl border border-border">
                <table className="w-full min-w-[480px] text-left text-xs">
                  <thead className="border-b border-border bg-surface-raised text-[11px] uppercase tracking-[0.08em] text-muted">
                    <tr>
                      <th className="px-4 py-3 font-semibold">Metric</th>
                      <th className="px-4 py-3 font-semibold">Older Period</th>
                      <th className="px-4 py-3 font-semibold">Newer Period</th>
                      <th className="px-4 py-3 font-semibold">Delta</th>
                      <th className="px-4 py-3 font-semibold">Change</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border bg-surface">
                    {comparisonMetrics.map((metric) => {
                      const delta = metric.current - metric.previous;
                      return (
                        <tr key={metric.label} className="hover:bg-surface-raised/70">
                          <th scope="row" className="px-4 py-3 font-semibold text-text">
                            {metric.label}
                          </th>
                          <td className="px-4 py-3 tabular-nums text-body">{metric.previous.toLocaleString()}</td>
                          <td className="px-4 py-3 font-semibold tabular-nums text-text">{metric.current.toLocaleString()}</td>
                          <td className="px-4 py-3 tabular-nums text-muted">
                            {delta > 0 ? `+${delta.toLocaleString()}` : delta.toLocaleString()}
                          </td>
                          <td className="px-4 py-3 font-bold tabular-nums text-primary">
                            {percentageChange(metric.previous, metric.current)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="mt-5 rounded-xl border border-dashed border-border bg-surface-raised px-6 py-8 text-center text-xs text-muted">
              Select two different Standard report periods above (or select two from the Report Archive) to inspect side-by-side deltas.
            </div>
          )}
        </>
      )}
    </section>
  );
}
