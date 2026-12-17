"use client";

import { useEffect, useId, useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, Flame, Minus, Plus, RotateCcw, ShieldAlert, SlidersHorizontal } from "lucide-react";
import {
  ClientConfiguration,
  ConfigurationConflict,
  getCompanyConfiguration,
  updateCompanyConfiguration,
} from "@/lib/api";
import { focusRing } from "@/components/ui/button-styles";

type Props = {
  config: ClientConfiguration;
  onSaved: (newConfig: ClientConfiguration) => void;
};

type TierKey = "critical_threshold" | "high_threshold" | "medium_threshold";

const MIN_SCORE = 18;
const MAX_SCORE = 92;

const PRESETS = [
  { label: "Sensitive", description: "Early warnings (32 / 55 / 78)", medium: 32, high: 55, critical: 78 },
  { label: "Balanced", description: "Default policy (40 / 65 / 85)", medium: 40, high: 65, critical: 85 },
  { label: "Strict", description: "High-bar escalations (50 / 72 / 88)", medium: 50, high: 72, critical: 88 },
] as const;

export function AlertThresholdConfigCard({ config, onSaved }: Props) {
  const saved = config.risk;
  const savedOutOfRange =
    saved.medium_threshold < MIN_SCORE ||
    saved.critical_threshold > MAX_SCORE ||
    saved.medium_threshold >= saved.high_threshold ||
    saved.high_threshold >= saved.critical_threshold;

  const initial = savedOutOfRange
    ? { medium_threshold: 40, high_threshold: 65, critical_threshold: 85 }
    : saved;

  const [draft, setDraft] = useState(initial);
  const mounted = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const saving = useRef(false);
  const { critical_threshold: critical, high_threshold: high, medium_threshold: medium } = draft;

  const allInRange = [medium, high, critical].every(
    (value) => Number.isInteger(value) && value >= MIN_SCORE && value <= MAX_SCORE,
  );
  const orderValid = medium < high && high < critical;
  const valid = allInRange && orderValid;
  const dirty =
    critical !== saved.critical_threshold ||
    high !== saved.high_threshold ||
    medium !== saved.medium_threshold;

  const errorId = useId();
  const [status, setStatus] = useState<"idle" | "saving" | "saved" | "error" | "conflict">("idle");

  useEffect(() => {
    if (status !== "saved") return;
    const timer = setTimeout(() => setStatus("idle"), 3000);
    return () => clearTimeout(timer);
  }, [status]);

  const handleSave = async () => {
    if (saving.current || !valid || !dirty || status === "conflict") return;
    saving.current = true;
    setStatus("saving");
    try {
      const updated = await updateCompanyConfiguration(config.company_id, {
        expected_version: config.configuration_version,
        risk: {
          critical_threshold: critical,
          high_threshold: high,
          medium_threshold: medium,
        },
      });
      if (!mounted.current) return;
      if (
        updated.company_id !== config.company_id ||
        updated.risk.medium_threshold !== medium ||
        updated.risk.high_threshold !== high ||
        updated.risk.critical_threshold !== critical
      ) {
        setStatus("error");
        return;
      }
      setDraft(updated.risk);
      onSaved(updated);
      setStatus("saved");
    } catch (error) {
      if (mounted.current) {
        setStatus(error instanceof ConfigurationConflict ? "conflict" : "error");
      }
    } finally {
      saving.current = false;
    }
  };

  function edit(key: TierKey, rawValue: number) {
    if (saving.current || !Number.isFinite(rawValue)) return;
    const clamped = Math.max(MIN_SCORE, Math.min(MAX_SCORE, Math.round(rawValue)));
    if (status !== "conflict") setStatus("idle");
    setDraft((previous) => ({ ...previous, [key]: clamped }));
  }

  function applyPreset(m: number, h: number, c: number) {
    if (saving.current) return;
    if (status !== "conflict") setStatus("idle");
    setDraft({ medium_threshold: m, high_threshold: h, critical_threshold: c });
  }

  function autoAlignOrder() {
    if (saving.current) return;
    const sorted = [medium, high, critical].sort((a, b) => a - b);
    let m = Math.max(MIN_SCORE, Math.min(MAX_SCORE - 2, sorted[0]));
    let h = Math.max(m + 1, Math.min(MAX_SCORE - 1, sorted[1]));
    let c = Math.max(h + 1, Math.min(MAX_SCORE, sorted[2]));
    if (c > MAX_SCORE) {
      c = MAX_SCORE;
      h = Math.min(h, c - 1);
      m = Math.min(m, h - 1);
    }
    setDraft({ medium_threshold: m, high_threshold: h, critical_threshold: c });
    if (status !== "conflict") setStatus("idle");
  }

  async function discard() {
    if (saving.current) return;
    if (status !== "conflict") {
      setDraft(initial);
      setStatus("idle");
      return;
    }
    saving.current = true;
    setStatus("saving");
    try {
      const latest = await getCompanyConfiguration(config.company_id);
      if (!mounted.current) return;
      if (latest.company_id !== config.company_id) throw new Error();
      onSaved(latest);
      setDraft(latest.risk);
      setStatus("idle");
    } catch {
      if (mounted.current) setStatus("conflict");
    } finally {
      saving.current = false;
    }
  }

  // Spectrum bar widths (across 18..92 = 74-point span)
  const span = MAX_SCORE - MIN_SCORE;
  const clampedM = Math.max(MIN_SCORE, Math.min(MAX_SCORE, medium));
  const clampedH = Math.max(clampedM, Math.min(MAX_SCORE, high));
  const clampedC = Math.max(clampedH, Math.min(MAX_SCORE, critical));
  const lowPct = ((clampedM - MIN_SCORE) / span) * 100;
  const medPct = ((clampedH - clampedM) / span) * 100;
  const highPct = ((clampedC - clampedH) / span) * 100;
  const critPct = Math.max(0, 100 - lowPct - medPct - highPct);

  const criticalConflict = critical <= high ? `Must be > High (${high})` : null;
  const highConflict =
    high <= medium
      ? `Must be > Medium (${medium})`
      : high >= critical
        ? `Must be < Critical (${critical})`
        : null;
  const mediumConflict = medium >= high ? `Must be < High (${high})` : null;

  return (
    <section className="flex h-full flex-col overflow-hidden rounded-[14px] border border-border bg-surface shadow-[0_4px_18px_rgba(28,23,52,0.06)]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-5 py-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-primary-border bg-primary-soft text-primary">
            <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <h2 className="text-[15px] font-semibold text-text">Alert Threshold Policy</h2>
            <p className="text-[11px] text-muted">
              Active: {saved.medium_threshold} / {saved.high_threshold} / {saved.critical_threshold}
            </p>
          </div>
        </div>
        <span
          role="status"
          className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
            dirty
              ? "border-amber-200 bg-amber-50 text-amber-800"
              : "border-emerald-200 bg-emerald-50 text-emerald-700"
          }`}
        >
          {dirty ? "Unsaved draft" : "Policy active"}
        </span>
      </div>

      <div className="flex flex-1 flex-col justify-between space-y-4 p-5">
        <div className="space-y-4">
          {savedOutOfRange && (
            <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-900" role="alert">
              Stored thresholds ({saved.medium_threshold} / {saved.high_threshold} / {saved.critical_threshold}) fall outside the {MIN_SCORE}–{MAX_SCORE} scoring scale. Review the proposed policy before saving.
            </p>
          )}

          {/* Live Risk Spectrum Preview */}
          <div className="rounded-xl border border-border bg-surface-raised p-3.5">
            <div className="mb-2 flex items-center justify-between text-[11px] font-semibold text-muted">
              <span>Live Score Classification Band ({MIN_SCORE}–{MAX_SCORE})</span>
              <span className="tabular-nums text-text">
                {medium} / {high} / {critical}
              </span>
            </div>

            {orderValid ? (
              <div className="flex h-3 w-full overflow-hidden rounded-full bg-surface-sunken ring-1 ring-border">
                <div
                  style={{ width: `${lowPct}%` }}
                  className="bg-indigo-300/80 transition-all duration-200"
                  title={`Low: ${MIN_SCORE}–${medium - 1}`}
                />
                <div
                  style={{ width: `${medPct}%` }}
                  className="bg-amber-400 transition-all duration-200"
                  title={`Medium: ${medium}–${high - 1}`}
                />
                <div
                  style={{ width: `${highPct}%` }}
                  className="bg-orange-500 transition-all duration-200"
                  title={`High: ${high}–${critical - 1}`}
                />
                <div
                  style={{ width: `${critPct}%` }}
                  className="bg-critical transition-all duration-200"
                  title={`Critical: ${critical}–${MAX_SCORE}`}
                />
              </div>
            ) : (
              <div className="flex items-center justify-between gap-2 rounded-lg border border-critical-border bg-critical-bg px-3 py-1.5 text-xs text-critical">
                <span className="font-medium">Thresholds overlap. Maintain Medium &lt; High &lt; Critical.</span>
                <button
                  type="button"
                  onClick={autoAlignOrder}
                  className="shrink-0 rounded-md bg-critical px-2 py-0.5 text-[11px] font-semibold text-white hover:bg-critical/90"
                >
                  Auto-align
                </button>
              </div>
            )}

            <div className="mt-2.5 grid grid-cols-4 gap-1 text-center text-[10px]">
              <div className="rounded bg-surface px-1.5 py-1">
                <span className="block font-semibold text-muted">Low</span>
                <span className="tabular-nums font-bold text-text">
                  {orderValid ? `${MIN_SCORE}–${medium - 1}` : "—"}
                </span>
              </div>
              <div className="rounded bg-surface px-1.5 py-1">
                <span className="block font-semibold text-amber-700">Medium</span>
                <span className="tabular-nums font-bold text-text">
                  {orderValid ? `${medium}–${high - 1}` : medium}
                </span>
              </div>
              <div className="rounded bg-surface px-1.5 py-1">
                <span className="block font-semibold text-orange-700">High</span>
                <span className="tabular-nums font-bold text-text">
                  {orderValid ? `${high}–${critical - 1}` : high}
                </span>
              </div>
              <div className="rounded bg-surface px-1.5 py-1">
                <span className="block font-semibold text-critical">Critical</span>
                <span className="tabular-nums font-bold text-text">
                  {orderValid ? `${critical}–${MAX_SCORE}` : critical}
                </span>
              </div>
            </div>
          </div>

          {/* Quick Presets */}
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="mr-1 text-[11px] font-semibold text-muted">Presets:</span>
            {PRESETS.map((preset) => {
              const active =
                medium === preset.medium && high === preset.high && critical === preset.critical;
              return (
                <button
                  key={preset.label}
                  type="button"
                  title={preset.description}
                  onClick={() => applyPreset(preset.medium, preset.high, preset.critical)}
                  className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold transition-colors ${focusRing} ${
                    active
                      ? "border-primary bg-primary text-white"
                      : "border-border bg-surface-raised text-body hover:border-primary-border hover:text-primary"
                  }`}
                >
                  {preset.label}
                </button>
              );
            })}
          </div>

          {/* Validation / Status Feedback */}
          <div id={errorId} aria-live="polite" className="min-h-4">
            {status === "error" && (
              <p role="alert" className="text-xs font-semibold text-critical">
                Could not confirm the save. Your draft is still here — retry to save.
              </p>
            )}
            {status === "conflict" && (
              <p role="alert" className="text-xs font-semibold text-critical">
                The saved policy changed elsewhere. Reload the latest policy before editing.
              </p>
            )}
            {status === "saved" && (
              <p role="status" className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                Thresholds updated. Applies to all newly scored articles.
              </p>
            )}
          </div>

          {/* 3 Independent Tier Cards */}
          <fieldset
            aria-describedby={!valid ? errorId : undefined}
            disabled={status === "saving"}
            className="space-y-3"
          >
            <IndependentTierControl
              label="Critical Alert"
              subtitle={orderValid ? `Triggers at ${critical}–${MAX_SCORE}` : "Immediate escalation cutoff"}
              value={critical}
              conflict={criticalConflict}
              accentHex="#9b1c3d"
              badgeClasses="border-critical-border bg-critical-bg text-critical"
              Icon={Flame}
              onChange={(value) => edit("critical_threshold", value)}
            />

            <IndependentTierControl
              label="High Alert"
              subtitle={orderValid ? `Triggers at ${high}–${critical - 1}` : "Priority review cutoff"}
              value={high}
              conflict={highConflict}
              accentHex="#ea580c"
              badgeClasses="border-orange-200 bg-orange-50 text-orange-700"
              Icon={ShieldAlert}
              onChange={(value) => edit("high_threshold", value)}
            />

            <IndependentTierControl
              label="Medium Alert"
              subtitle={orderValid ? `Triggers at ${medium}–${high - 1}` : "Baseline monitoring cutoff"}
              value={medium}
              conflict={mediumConflict}
              accentHex="#ca8a04"
              badgeClasses="border-amber-200 bg-amber-50 text-amber-800"
              Icon={AlertTriangle}
              onChange={(value) => edit("medium_threshold", value)}
            />
          </fieldset>
        </div>

        {/* Footer Actions */}
        <div className="space-y-2 border-t border-border pt-3">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleSave}
              disabled={status === "saving" || status === "conflict" || !valid || !dirty}
              className={`flex-1 rounded-xl bg-primary px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-45 ${focusRing}`}
            >
              {status === "saving"
                ? "Saving..."
                : status === "saved"
                  ? "Saved!"
                  : status === "error"
                    ? "Retry Save"
                    : "Save Thresholds"}
            </button>
            {(dirty || status === "conflict") && (
              <button
                type="button"
                onClick={discard}
                disabled={status === "saving"}
                className={`inline-flex items-center gap-1.5 rounded-xl border border-border bg-surface-raised px-3 py-2.5 text-xs font-semibold text-body transition-colors hover:border-border-strong hover:text-text ${focusRing}`}
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                {status === "conflict" ? "Reload" : "Reset"}
              </button>
            )}
          </div>
          <p className="text-[11px] text-muted">
            Adjust each threshold freely ({MIN_SCORE}–{MAX_SCORE}). Saved changes apply to incoming assessments.
          </p>
        </div>
      </div>
    </section>
  );
}

function IndependentTierControl({
  label,
  subtitle,
  value,
  conflict,
  accentHex,
  badgeClasses,
  Icon,
  onChange,
}: {
  label: string;
  subtitle: string;
  value: number;
  conflict: string | null;
  accentHex: string;
  badgeClasses: string;
  Icon: typeof Flame;
  onChange: (value: number) => void;
}) {
  const sliderId = useId();
  const inputId = useId();
  const [textDraft, setTextDraft] = useState(String(value));
  const [editing, setEditing] = useState(false);

  const displayedInput = editing ? textDraft : String(value);
  const percent = ((value - MIN_SCORE) / (MAX_SCORE - MIN_SCORE)) * 100;

  const commitTyped = (raw: string) => {
    const parsed = Number.parseInt(raw.trim(), 10);
    if (Number.isFinite(parsed)) {
      const clamped = Math.max(MIN_SCORE, Math.min(MAX_SCORE, parsed));
      onChange(clamped);
      setTextDraft(String(clamped));
    } else {
      setTextDraft(String(value));
    }
    setEditing(false);
  };

  return (
    <div
      className={`rounded-xl border p-3.5 transition-colors ${
        conflict
          ? "border-critical/60 bg-critical-bg/15"
          : "border-border bg-surface-raised/65 hover:border-border-strong"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className={`inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border ${badgeClasses}`}>
            <Icon className="h-3.5 w-3.5" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <label htmlFor={sliderId} className="block text-xs font-bold text-text">
              {label}
            </label>
            <p className={`text-[11px] ${conflict ? "font-semibold text-critical" : "text-muted"}`}>
              {conflict ?? subtitle}
            </p>
          </div>
        </div>

        {/* Independent Stepper + Manual Score Input */}
        <div className="flex items-center gap-1 rounded-lg border border-border bg-surface p-0.5 shadow-2xs">
          <button
            type="button"
            onClick={() => onChange(Math.max(MIN_SCORE, value - 1))}
            disabled={value <= MIN_SCORE}
            aria-label={`Decrease ${label}`}
            className="inline-flex h-7 w-7 items-center justify-center rounded-md text-body transition-colors hover:bg-surface-raised disabled:opacity-35"
          >
            <Minus className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <input
            id={inputId}
            type="number"
            min={MIN_SCORE}
            max={MAX_SCORE}
            value={displayedInput}
            aria-label={`${label} score`}
            onFocus={() => {
              setTextDraft(String(value));
              setEditing(true);
            }}
            onChange={(event) => {
              const nextRaw = event.target.value;
              setTextDraft(nextRaw);
              const parsed = Number.parseInt(nextRaw, 10);
              if (Number.isFinite(parsed) && parsed >= MIN_SCORE && parsed <= MAX_SCORE) {
                onChange(parsed);
              }
            }}
            onBlur={(event) => commitTyped(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                commitTyped(event.currentTarget.value);
                event.currentTarget.blur();
              } else if (event.key === "Escape") {
                setTextDraft(String(value));
                setEditing(false);
                event.currentTarget.blur();
              }
            }}
            className="h-7 w-12 bg-transparent text-center text-xs font-bold tabular-nums text-text focus:outline-none"
          />
          <button
            type="button"
            onClick={() => onChange(Math.min(MAX_SCORE, value + 1))}
            disabled={value >= MAX_SCORE}
            aria-label={`Increase ${label}`}
            className="inline-flex h-7 w-7 items-center justify-center rounded-md text-body transition-colors hover:bg-surface-raised disabled:opacity-35"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>

      {/* Independent Full-Scale 18..92 Slider */}
      <div className="mt-3 flex items-center gap-2.5">
        <span className="text-[10px] font-medium tabular-nums text-muted">{MIN_SCORE}</span>
        <input
          id={sliderId}
          type="range"
          min={MIN_SCORE}
          max={MAX_SCORE}
          step={1}
          value={value}
          aria-invalid={Boolean(conflict)}
          onChange={(event) => onChange(event.currentTarget.valueAsNumber)}
          className="nova-range h-1.5 w-full cursor-pointer appearance-none rounded-lg bg-border focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
          style={
            {
              "--severity": accentHex,
              background: `linear-gradient(to right, ${accentHex} ${percent}%, var(--color-border) ${percent}%)`,
            } as React.CSSProperties
          }
        />
        <span className="text-[10px] font-medium tabular-nums text-muted">{MAX_SCORE}</span>
      </div>
    </div>
  );
}
