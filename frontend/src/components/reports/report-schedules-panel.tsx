"use client";

import { FormEvent, useState } from "react";
import {
  CalendarClock,
  Clock,
  Mail,
  Plus,
  RefreshCcw,
  Trash2,
  X,
} from "lucide-react";
import type {
  ReportSchedule,
  ReportSchedulePayload,
  ReportTemplate,
} from "@/lib/api";
import {
  focusRing,
  inputClasses,
  primaryButton,
  secondaryButton,
} from "@/components/ui/button-styles";
import {
  BUSINESS_IMPACT_CATEGORIES,
  FORMAT_LABELS,
  formatDateTime,
  formatReportType,
  formatTemplateLabel,
} from "./report-utils";

const WEEKDAYS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
] as const;

function formatCadenceSummary(schedule: ReportSchedule): string {
  if (schedule.report_type === "daily") {
    return `Daily at ${schedule.run_time_utc} UTC`;
  }
  if (schedule.report_type === "weekly") {
    const day = WEEKDAYS[schedule.day_of_week] ?? "Monday";
    return `Every ${day} at ${schedule.run_time_utc} UTC`;
  }
  if (schedule.report_type === "monthly") {
    return `Monthly on day ${schedule.day_of_month} at ${schedule.run_time_utc} UTC`;
  }
  return `Every ${schedule.custom_period_days}d rolling at ${schedule.run_time_utc} UTC`;
}

type ReportSchedulesPanelProps = {
  schedules: ReportSchedule[];
  draft: ReportSchedulePayload;
  showForm: boolean;
  creating: boolean;
  savingScheduleId: number | null;
  deletingScheduleId: number | null;
  recipients: string[];
  deliveryConfigured: boolean;
  recipientsLoading: boolean;
  savingRecipients: boolean;
  onToggleForm: () => void;
  onDraftChange: (updater: (current: ReportSchedulePayload) => ReportSchedulePayload) => void;
  onCreateSchedule: (event: FormEvent<HTMLFormElement>) => void;
  onToggleSchedule: (schedule: ReportSchedule) => void;
  onDeleteSchedule: (schedule: ReportSchedule) => void;
  onSaveRecipients: (emails: string[]) => Promise<void>;
};

export function ReportSchedulesPanel({
  schedules,
  draft,
  showForm,
  creating,
  savingScheduleId,
  deletingScheduleId,
  recipients,
  deliveryConfigured,
  recipientsLoading,
  savingRecipients,
  onToggleForm,
  onDraftChange,
  onCreateSchedule,
  onToggleSchedule,
  onDeleteSchedule,
  onSaveRecipients,
}: ReportSchedulesPanelProps) {
  const [emailInput, setEmailInput] = useState("");
  const [emailError, setEmailError] = useState("");

  const activeCount = schedules.filter((item) => item.is_active).length;

  async function handleAddRecipient(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const candidate = emailInput.trim().toLowerCase();
    if (!candidate) return;
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(candidate)) {
      setEmailError("Enter a valid email address.");
      return;
    }
    if (recipients.includes(candidate)) {
      setEmailError("This recipient is already in the distribution list.");
      return;
    }
    setEmailError("");
    await onSaveRecipients([...recipients, candidate]);
    setEmailInput("");
  }

  async function handleRemoveRecipient(email: string) {
    setEmailError("");
    await onSaveRecipients(recipients.filter((item) => item !== email));
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[1.65fr_1fr]">
      {/* Recurring Schedules */}
      <section className="rounded-2xl border border-border bg-surface p-5 shadow-[0_1px_2px_rgba(28,23,52,0.06)] sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-primary-border bg-primary-soft text-primary">
              <CalendarClock className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h2 className="text-base font-bold text-text">Automated Report Schedules</h2>
              <p className="mt-0.5 text-xs text-muted">
                {activeCount} active of {schedules.length} configured · All schedules execute in UTC
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onToggleForm}
            className={showForm ? `${secondaryButton} min-h-9 px-3.5 text-xs` : `${primaryButton} min-h-9 px-3.5 text-xs`}
          >
            {showForm ? (
              <>
                <X className="h-3.5 w-3.5" aria-hidden="true" />
                Cancel
              </>
            ) : (
              <>
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                New Schedule
              </>
            )}
          </button>
        </div>

        {showForm && (
          <form onSubmit={onCreateSchedule} className="mt-5 rounded-xl border border-primary-border/60 bg-surface-raised p-4 sm:p-5">
            <p className="mb-3 text-xs font-bold uppercase tracking-[0.12em] text-primary">
              Create Recurring Schedule
            </p>
            <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
              <label className="flex flex-col gap-1.5 text-xs font-semibold text-body sm:col-span-2 lg:col-span-3">
                <span className="whitespace-nowrap">Schedule name</span>
                <input
                  required
                  maxLength={120}
                  placeholder="e.g. Executive Monday Risk Briefing"
                  value={draft.name}
                  onChange={(event) => onDraftChange((current) => ({ ...current, name: event.target.value }))}
                  className={`h-10 ${inputClasses}`}
                />
              </label>

              <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                <span className="whitespace-nowrap">Report cadence</span>
                <select
                  value={draft.report_type}
                  onChange={(event) =>
                    onDraftChange((current) => ({
                      ...current,
                      report_type: event.target.value as ReportSchedulePayload["report_type"],
                    }))
                  }
                  className={`h-10 ${inputClasses}`}
                >
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                  <option value="monthly">Monthly</option>
                  <option value="custom">Custom rolling</option>
                </select>
              </label>

              <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                <span className="whitespace-nowrap">Run time (UTC)</span>
                <input
                  required
                  type="time"
                  value={draft.run_time_utc}
                  onChange={(event) =>
                    onDraftChange((current) => ({ ...current, run_time_utc: event.target.value }))
                  }
                  className={`h-10 ${inputClasses}`}
                />
              </label>

              {draft.report_type === "weekly" && (
                <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                  <span className="whitespace-nowrap">Run day</span>
                  <select
                    value={draft.day_of_week}
                    onChange={(event) =>
                      onDraftChange((current) => ({ ...current, day_of_week: Number(event.target.value) }))
                    }
                    className={`h-10 ${inputClasses}`}
                  >
                    {WEEKDAYS.map((day, index) => (
                      <option key={day} value={index}>
                        {day}
                      </option>
                    ))}
                  </select>
                </label>
              )}

              {draft.report_type === "monthly" && (
                <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                  <span className="whitespace-nowrap">Day of month (1–28)</span>
                  <input
                    type="number"
                    min={1}
                    max={28}
                    value={draft.day_of_month}
                    onChange={(event) =>
                      onDraftChange((current) => ({ ...current, day_of_month: Number(event.target.value) }))
                    }
                    className={`h-10 ${inputClasses}`}
                  />
                </label>
              )}

              {draft.report_type === "custom" && (
                <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                  <span className="whitespace-nowrap">Rolling period (days)</span>
                  <input
                    type="number"
                    min={1}
                    max={365}
                    value={draft.custom_period_days}
                    onChange={(event) =>
                      onDraftChange((current) => ({
                        ...current,
                        custom_period_days: Number(event.target.value),
                      }))
                    }
                    className={`h-10 ${inputClasses}`}
                  />
                </label>
              )}

              <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                <span className="whitespace-nowrap">Date basis</span>
                <select
                  value={draft.time_mode}
                  onChange={(event) =>
                    onDraftChange((current) => ({
                      ...current,
                      time_mode: event.target.value as ReportSchedulePayload["time_mode"],
                    }))
                  }
                  className={`h-10 ${inputClasses}`}
                >
                  <option value="media">Published date</option>
                  <option value="ingestion">Ingestion date</option>
                </select>
              </label>

              <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                <span className="whitespace-nowrap">Scope</span>
                <select
                  value={draft.report_scope}
                  onChange={(event) =>
                    onDraftChange((current) => ({
                      ...current,
                      report_scope: event.target.value as ReportSchedulePayload["report_scope"],
                      business_impact_category:
                        event.target.value === "business_impact"
                          ? current.business_impact_category ?? "cybersecurity"
                          : null,
                    }))
                  }
                  className={`h-10 ${inputClasses}`}
                >
                  <option value="standard">Standard</option>
                  <option value="business_impact">Business impact</option>
                </select>
              </label>

              {draft.report_scope === "business_impact" && (
                <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                  <span className="whitespace-nowrap">Impact category</span>
                  <select
                    value={draft.business_impact_category ?? "cybersecurity"}
                    onChange={(event) =>
                      onDraftChange((current) => ({
                        ...current,
                        business_impact_category: event.target.value,
                      }))
                    }
                    className={`h-10 ${inputClasses}`}
                  >
                    {BUSINESS_IMPACT_CATEGORIES.map((category) => (
                      <option key={category} value={category}>
                        {formatReportType(category)}
                      </option>
                    ))}
                  </select>
                </label>
              )}

              <label className="flex flex-col gap-1.5 text-xs font-semibold text-body">
                <span className="whitespace-nowrap">Template</span>
                <select
                  value={draft.report_template}
                  onChange={(event) =>
                    onDraftChange((current) => ({
                      ...current,
                      report_template: event.target.value as ReportTemplate,
                    }))
                  }
                  className={`h-10 ${inputClasses}`}
                >
                  <option value="executive">Brief summary</option>
                  <option value="detailed">Full report</option>
                  <option value="board_ready">Board summary</option>
                </select>
              </label>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-4 border-t border-border pt-4">
              <fieldset className="flex flex-wrap items-center gap-4">
                <legend className="sr-only">Report formats</legend>
                <span className="text-xs font-semibold text-body">Formats:</span>
                {(["pdf", "xlsx", "csv"] as const).map((format) => (
                  <label key={format} className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-body">
                    <input
                      type="checkbox"
                      checked={draft.formats.includes(format)}
                      onChange={(event) =>
                        onDraftChange((current) => ({
                          ...current,
                          formats: event.target.checked
                            ? [...current.formats, format]
                            : current.formats.filter((item) => item !== format),
                        }))
                      }
                      className="h-4 w-4 accent-[var(--color-primary)]"
                    />
                    {FORMAT_LABELS[format]}
                  </label>
                ))}
              </fieldset>

              <button
                type="submit"
                disabled={creating || !draft.name.trim() || draft.formats.length === 0}
                className={`${primaryButton} min-h-9 px-4 text-xs`}
              >
                {creating ? "Saving schedule..." : "Create Schedule"}
              </button>
            </div>
          </form>
        )}

        {schedules.length === 0 ? (
          <div className="mt-5 rounded-xl border border-dashed border-border bg-surface-raised px-6 py-10 text-center">
            <CalendarClock className="mx-auto mb-3 h-7 w-7 text-muted" aria-hidden="true" />
            <p className="text-sm font-semibold text-text">No recurring schedules configured</p>
            <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-muted">
              Automate daily, weekly, or monthly media-intelligence reports so stakeholders always receive fresh briefings in the archive and via email.
            </p>
            {!showForm && (
              <button
                type="button"
                onClick={onToggleForm}
                className={`${secondaryButton} mt-4 min-h-9 px-3.5 text-xs`}
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                Create First Schedule
              </button>
            )}
          </div>
        ) : (
          <ul className="mt-5 divide-y divide-border rounded-xl border border-border bg-surface">
            {schedules.map((schedule) => {
              const busy = savingScheduleId === schedule.id || deletingScheduleId === schedule.id;
              return (
                <li
                  key={schedule.id}
                  className={`flex flex-wrap items-center justify-between gap-4 p-4 transition-colors ${
                    schedule.is_active ? "bg-surface" : "bg-surface-raised/70 opacity-80"
                  }`}
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="truncate text-sm font-bold text-text">{schedule.name}</p>
                      <span
                        className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-semibold ${
                          schedule.is_active
                            ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                            : "border-border bg-surface-raised text-muted"
                        }`}
                      >
                        {schedule.is_active ? "Active" : "Paused"}
                      </span>
                    </div>

                    <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
                      <span className="inline-flex items-center gap-1 font-medium text-text-body">
                        <Clock className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                        {formatCadenceSummary(schedule)}
                      </span>
                      <span>·</span>
                      <span>
                        {schedule.report_scope === "business_impact" && schedule.business_impact_category
                          ? `Impact: ${formatReportType(schedule.business_impact_category)}`
                          : "Standard scope"}
                      </span>
                      <span>·</span>
                      <span>{formatTemplateLabel(schedule.report_template)}</span>
                      <span>·</span>
                      <span>{schedule.formats.map((format) => FORMAT_LABELS[format] ?? format).join(", ")}</span>
                    </div>

                    <p className="mt-1.5 text-[11px] text-muted">
                      Next run: <strong className="font-semibold text-text-body">{formatDateTime(schedule.next_run_at)}</strong>
                      {schedule.last_run_at ? ` · Last run: ${formatDateTime(schedule.last_run_at)}` : ""}
                    </p>
                  </div>

                  <div className="flex shrink-0 items-center gap-3">
                    <button
                      type="button"
                      role="switch"
                      aria-checked={schedule.is_active}
                      aria-label={`${schedule.is_active ? "Pause" : "Activate"} ${schedule.name}`}
                      disabled={busy}
                      onClick={() => onToggleSchedule(schedule)}
                      className={`flex h-7 items-center rounded-full border px-2.5 text-[11px] font-semibold transition-colors disabled:opacity-50 ${focusRing} ${
                        schedule.is_active
                          ? "border-primary-border bg-surface text-primary hover:bg-primary-soft"
                          : "border-border bg-surface-raised text-muted hover:text-text"
                      }`}
                    >
                      <span aria-hidden="true" className="nova-switch" />
                      <span>
                        {savingScheduleId === schedule.id
                          ? "Saving..."
                          : schedule.is_active
                            ? "On"
                            : "Off"}
                      </span>
                    </button>

                    <button
                      type="button"
                      onClick={() => onDeleteSchedule(schedule)}
                      disabled={busy}
                      aria-label={`Delete ${schedule.name}`}
                      className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-surface text-muted transition-colors hover:border-critical-border hover:bg-critical-bg hover:text-critical disabled:opacity-50 ${focusRing}`}
                    >
                      {deletingScheduleId === schedule.id ? (
                        <RefreshCcw className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                      ) : (
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      )}
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      {/* Email Delivery Recipients */}
      <aside className="rounded-2xl border border-border bg-surface p-5 shadow-[0_1px_2px_rgba(28,23,52,0.06)] sm:p-6">
        <div className="flex items-start justify-between gap-3 border-b border-border pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-primary-border bg-primary-soft text-primary">
              <Mail className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h2 className="text-base font-bold text-text">Email Distribution</h2>
              <p className="mt-0.5 text-xs text-muted">
                Recipients for scheduled report deliveries
              </p>
            </div>
          </div>
          <span
            className={`inline-flex shrink-0 items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
              deliveryConfigured
                ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                : "border-amber-200 bg-amber-50 text-amber-800"
            }`}
          >
            {deliveryConfigured ? "SMTP Ready" : "SMTP Unconfigured"}
          </span>
        </div>

        <form onSubmit={(event) => void handleAddRecipient(event)} className="mt-4 flex gap-2">
          <input
            type="email"
            placeholder="executive@company.com"
            value={emailInput}
            onChange={(event) => {
              setEmailInput(event.target.value);
              if (emailError) setEmailError("");
            }}
            aria-label="Add recipient email address"
            className={inputClasses}
          />
          <button
            type="submit"
            disabled={savingRecipients || !emailInput.trim()}
            className={`${primaryButton} shrink-0 px-3.5 text-xs`}
          >
            Add
          </button>
        </form>
        {emailError && (
          <p role="alert" className="mt-2 text-xs font-medium text-critical">
            {emailError}
          </p>
        )}

        <div className="mt-4">
          {recipientsLoading ? (
            <div className="space-y-2">
              <div className="h-9 animate-pulse rounded-lg bg-surface-raised" />
              <div className="h-9 animate-pulse rounded-lg bg-surface-raised" />
            </div>
          ) : recipients.length === 0 ? (
            <p className="rounded-xl border border-dashed border-border bg-surface-raised px-4 py-6 text-center text-xs text-muted">
              No email recipients added yet. Reports will still be stored in the Report Archive.
            </p>
          ) : (
            <ul className="divide-y divide-border rounded-xl border border-border bg-surface-raised">
              {recipients.map((email) => (
                <li key={email} className="flex items-center justify-between gap-2 px-3 py-2.5 text-xs">
                  <span className="truncate font-medium text-text">{email}</span>
                  <button
                    type="button"
                    disabled={savingRecipients}
                    onClick={() => void handleRemoveRecipient(email)}
                    aria-label={`Remove ${email}`}
                    className={`inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-muted transition-colors hover:bg-critical-bg hover:text-critical disabled:opacity-50 ${focusRing}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        {!deliveryConfigured && (
          <p className="mt-4 rounded-xl border border-border bg-surface-raised p-3 text-[11px] leading-relaxed text-muted">
            Outgoing SMTP is not configured in the server environment yet. You can pre-configure distribution lists now, and scheduled batches will always appear in Report Archive.
          </p>
        )}
      </aside>
    </div>
  );
}
