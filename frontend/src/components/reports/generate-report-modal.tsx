"use client";

import { FormEvent, useEffect } from "react";
import { CalendarRange, CheckCircle2, FileUp, Sparkles, X } from "lucide-react";
import type { ReportTemplate } from "@/lib/api";
import { useDialogFocus } from "@/components/use-dialog-focus";
import { focusRing, inputClasses, primaryButton, secondaryButton } from "@/components/ui/button-styles";
import type { ReportTypeOption, TimeModeOption } from "./report-utils";

const DATE_PRESETS: Array<{ value: ReportTypeOption; label: string; hint: string }> = [
  { value: "daily", label: "Previous Day", hint: "Last completed 24h UTC day" },
  { value: "weekly", label: "Previous Week", hint: "Last completed Mon–Sun week" },
  { value: "monthly", label: "Previous Month", hint: "Last completed calendar month" },
  { value: "custom", label: "Custom Range", hint: "Pick exact start & end dates" },
];

const TEMPLATES: Array<{ value: ReportTemplate; label: string; description: string }> = [
  {
    value: "executive",
    label: "Brief Summary",
    description: "High-level KPIs, sentiment snapshot, and executive risk overview.",
  },
  {
    value: "detailed",
    label: "Full Report",
    description: "Complete coverage analysis with article breakdowns, events, and risk tables.",
  },
  {
    value: "board_ready",
    label: "Board Summary",
    description: "Concise board view with deterministic risk, impact, alert, and material-story signals.",
  },
];

type GenerateReportModalProps = {
  open: boolean;
  companyName: string;
  companyId: number | null;
  loading: boolean;
  generating: boolean;
  reportType: ReportTypeOption;
  timeMode: TimeModeOption;
  reportTemplate: ReportTemplate;
  customStart: string;
  customEnd: string;
  error: string;
  successMessage: string;
  onReportTypeChange: (value: ReportTypeOption) => void;
  onTimeModeChange: (value: TimeModeOption) => void;
  onTemplateChange: (value: ReportTemplate) => void;
  onCustomStartChange: (value: string) => void;
  onCustomEndChange: (value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onClose: () => void;
};

export function GenerateReportModal({
  open,
  companyName,
  companyId,
  loading,
  generating,
  reportType,
  timeMode,
  reportTemplate,
  customStart,
  customEnd,
  error,
  successMessage,
  onReportTypeChange,
  onTimeModeChange,
  onTemplateChange,
  onCustomStartChange,
  onCustomEndChange,
  onSubmit,
  onClose,
}: GenerateReportModalProps) {
  const dialogRef = useDialogFocus<HTMLElement>(open);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !generating) onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, generating, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center nova-confirm-backdrop p-4 sm:p-6"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !generating) onClose();
      }}
    >
      <section
        ref={dialogRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="generate-report-dialog-title"
        className="nova-reader flex max-h-[92vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-2xl"
      >
        <header className="flex items-start justify-between gap-4 border-b border-border bg-surface-raised px-6 py-4">
          <div className="flex items-center gap-3 min-w-0">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-primary-border bg-primary-soft text-primary">
              <FileUp className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-primary">
                Snapshot-Consistent Batch
              </p>
              <h2 id="generate-report-dialog-title" className="mt-0.5 truncate text-lg font-bold text-text">
                Generate Executive Report{companyName ? ` · ${companyName}` : ""}
              </h2>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={generating}
            aria-label="Close generate report dialog"
            className={`inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-border-strong bg-surface text-text transition-colors hover:bg-critical-bg hover:border-critical hover:text-critical disabled:opacity-50 ${focusRing}`}
          >
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        <form onSubmit={onSubmit} className="flex flex-1 flex-col overflow-y-auto">
          <div className="space-y-5 p-6">
            {error && (
              <div role="alert" className="nova-detail rounded-xl border border-critical-border bg-critical-bg px-4 py-3 text-sm font-medium text-critical">
                {error}
              </div>
            )}
            {!error && successMessage && (
              <div role="status" className="nova-detail flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" aria-hidden="true" />
                <span>{successMessage}</span>
              </div>
            )}

            {/* Date range selection */}
            <div>
              <p className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                <CalendarRange className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                1. Reporting Period
              </p>
              <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                {DATE_PRESETS.map((preset) => {
                  const selected = reportType === preset.value;
                  return (
                    <button
                      key={preset.value}
                      type="button"
                      onClick={() => onReportTypeChange(preset.value)}
                      className={`rounded-xl border p-3 text-left transition-all ${focusRing} ${
                        selected
                          ? "border-primary bg-primary-soft/75 ring-1 ring-primary/25 shadow-xs"
                          : "border-border bg-surface-raised hover:border-border-strong hover:bg-surface"
                      }`}
                    >
                      <p className={`text-sm font-semibold ${selected ? "text-primary" : "text-text"}`}>
                        {preset.label}
                      </p>
                      <p className="mt-1 text-[11px] leading-snug text-muted">{preset.hint}</p>
                    </button>
                  );
                })}
              </div>

              {reportType === "custom" && (
                <div className="mt-3 grid gap-3 rounded-xl border border-border bg-surface-raised p-4 sm:grid-cols-2">
                  <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                    <span>Start date & time</span>
                    <input
                      type="datetime-local"
                      value={customStart}
                      onChange={(event) => onCustomStartChange(event.target.value)}
                      required
                      className={`h-10 bg-surface ${inputClasses}`}
                    />
                  </label>
                  <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                    <span>End date & time</span>
                    <input
                      type="datetime-local"
                      value={customEnd}
                      onChange={(event) => onCustomEndChange(event.target.value)}
                      required
                      className={`h-10 bg-surface ${inputClasses}`}
                    />
                  </label>
                  <p className="sm:col-span-2 text-[11px] text-muted">
                    Dates are interpreted in your local timezone and aligned to UTC on generation.
                  </p>
                </div>
              )}
            </div>

            {/* Date basis */}
            <div>
              <p className="mb-2.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                2. Article Date Basis
              </p>
              <div className="grid gap-2.5 sm:grid-cols-2">
                <button
                  type="button"
                  onClick={() => onTimeModeChange("media")}
                  className={`rounded-xl border p-3 text-left transition-all ${focusRing} ${
                    timeMode === "media"
                      ? "border-primary bg-primary-soft/75 ring-1 ring-primary/25"
                      : "border-border bg-surface-raised hover:border-border-strong hover:bg-surface"
                  }`}
                >
                  <p className={`text-sm font-semibold ${timeMode === "media" ? "text-primary" : "text-text"}`}>
                    Published Date
                  </p>
                  <p className="mt-0.5 text-xs text-muted">
                    Filter coverage by when each article was originally published.
                  </p>
                </button>
                <button
                  type="button"
                  onClick={() => onTimeModeChange("ingestion")}
                  className={`rounded-xl border p-3 text-left transition-all ${focusRing} ${
                    timeMode === "ingestion"
                      ? "border-primary bg-primary-soft/75 ring-1 ring-primary/25"
                      : "border-border bg-surface-raised hover:border-border-strong hover:bg-surface"
                  }`}
                >
                  <p className={`text-sm font-semibold ${timeMode === "ingestion" ? "text-primary" : "text-text"}`}>
                    Ingestion Date
                  </p>
                  <p className="mt-0.5 text-xs text-muted">
                    Filter coverage by when articles were added to Nova Cops.
                  </p>
                </button>
              </div>
            </div>

            {/* Template */}
            <div>
              <p className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                <Sparkles className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                3. Report Depth & Template
              </p>
              <div className="grid gap-2.5 sm:grid-cols-3">
                {TEMPLATES.map((tpl) => {
                  const selected = reportTemplate === tpl.value;
                  return (
                    <button
                      key={tpl.value}
                      type="button"
                      onClick={() => onTemplateChange(tpl.value)}
                      className={`rounded-xl border p-3.5 text-left transition-all ${focusRing} ${
                        selected
                          ? "border-primary bg-primary-soft/75 ring-1 ring-primary/25"
                          : "border-border bg-surface-raised hover:border-border-strong hover:bg-surface"
                      }`}
                    >
                      <p className={`text-sm font-semibold ${selected ? "text-primary" : "text-text"}`}>
                        {tpl.label}
                      </p>
                      <p className="mt-1 text-xs leading-relaxed text-muted">{tpl.description}</p>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-border bg-surface-raised px-6 py-4">
            <p className="text-xs text-muted">
              Generates <strong className="font-semibold text-text">PDF, Excel, and CSV</strong> in one synchronized batch.
            </p>
            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={onClose}
                disabled={generating}
                className={secondaryButton}
              >
                Close
              </button>
              <button
                type="submit"
                data-generating={generating || undefined}
                data-completed={(!generating && successMessage.startsWith("Report generated.")) || undefined}
                disabled={generating || loading || companyId === null}
                className={`${primaryButton} min-w-[158px]`}
              >
                {generating ? "Generating..." : "Generate Report"}
              </button>
            </div>
          </footer>
        </form>
      </section>
    </div>
  );
}
