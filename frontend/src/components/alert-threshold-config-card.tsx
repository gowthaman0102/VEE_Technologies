"use client";

import { useEffect, useId, useRef, useState } from "react";
import { ConfigurationConflict, getCompanyConfiguration, ClientConfiguration, updateCompanyConfiguration } from "@/lib/api";

type Props = {
  config: ClientConfiguration;
  onSaved: (newConfig: ClientConfiguration) => void;
};

export function AlertThresholdConfigCard({ config, onSaved }: Props) {
  const saved = config.risk;
  const invalid = saved.medium_threshold < 18 || saved.critical_threshold > 92 ||
    saved.medium_threshold >= saved.high_threshold || saved.high_threshold >= saved.critical_threshold;
  const initial = invalid
    ? { medium_threshold: 40, high_threshold: 65, critical_threshold: 85 }
    : saved;
  const [draft, setDraft] = useState(initial);
  const mounted = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);
  const saving = useRef(false);
  const { critical_threshold: critical, high_threshold: high, medium_threshold: medium } = draft;
  const valid = [medium, high, critical].every(value => Number.isInteger(value) && value >= 18 && value <= 92)
    && medium < high && high < critical;
  const dirty = critical !== saved.critical_threshold || high !== saved.high_threshold || medium !== saved.medium_threshold;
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
      if (updated.company_id !== config.company_id || updated.risk.medium_threshold !== medium ||
          updated.risk.high_threshold !== high || updated.risk.critical_threshold !== critical) {
        setStatus("error");
        return;
      }
      setDraft(updated.risk);
      onSaved(updated);
      setStatus("saved");
    } catch (error) {
      if (mounted.current) setStatus(error instanceof ConfigurationConflict ? "conflict" : "error");
    } finally {
      saving.current = false;
    }
  };

  function edit(key: keyof typeof draft, value: number) {
    if (saving.current || !Number.isInteger(value) || value < 18 || value > 92) return;
    if (status !== "conflict") setStatus("idle");
    setDraft(previous => ({ ...previous, [key]: value }));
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

  return (
    <section className="overflow-hidden rounded-[14px] border border-border bg-surface shadow-[0_4px_18px_rgba(28,23,52,0.06)] flex flex-col h-full">
      <div className="flex flex-wrap items-center justify-between border-b border-border px-6 py-4">
        <div className="flex items-center gap-3">
          <h2 className="text-[16px] font-semibold text-text">Alert threshold configuration</h2>
        </div>
      </div>

      <div className="p-6 flex-1 flex flex-col justify-between space-y-6">
        <p className="text-xs text-muted">Saved thresholds apply to new assessments. Existing classifications stay on record.</p>
        {invalid && <p className="text-sm font-semibold text-text" role="alert">
          Active thresholds {saved.medium_threshold} / {saved.high_threshold} / {saved.critical_threshold} are outside the scoring range of 18 to 92.
          Thresholds above 92 cannot be reached. The sliders show an unsaved proposal. Review all three before saving.
        </p>}
        <p role="status" className="text-xs font-medium text-muted">{dirty ? "Unsaved thresholds" : "Saved thresholds"}</p>
        <p className="text-xs text-muted">Active policy &middot; Medium {saved.medium_threshold} / High {saved.high_threshold} / Critical {saved.critical_threshold}</p>
        <p id={errorId} role={valid ? "status" : "alert"} aria-live="polite" className={`min-h-10 text-sm font-semibold ${valid ? "text-muted" : "text-critical"}`}>
          {valid
            ? "Each threshold is configured independently. Save is available when Medium < High < Critical."
            : "Medium must be below High, and High below Critical. Each value must be 18 to 92."}
        </p>
        <div className="min-h-5">
          {status === "error" && <p role="alert" className="text-xs font-semibold text-critical">Could not confirm the save. Your draft is still here. Retry to confirm.</p>}
          {status === "conflict" && <p role="alert" className="text-xs font-semibold text-critical">The saved policy changed. Reload the latest settings before editing again.</p>}
        </div>
        <fieldset aria-describedby={valid ? undefined : errorId} disabled={status === "saving"} className="space-y-6">
          <ThresholdSlider label="Critical alert at" value={critical} minHint={high + 1} maxHint={92} color="var(--color-critical)" invalid={!valid} onChange={v => edit("critical_threshold", v)} />
          <ThresholdSlider label="High alert at" value={high} minHint={medium + 1} maxHint={critical - 1} color="#ea580c" invalid={!valid} onChange={v => edit("high_threshold", v)} />
          <ThresholdSlider label="Medium alert at" value={medium} minHint={18} maxHint={high - 1} color="#eab308" invalid={!valid} onChange={v => edit("medium_threshold", v)} />
        </fieldset>
        
        <button
          onClick={handleSave}
          disabled={status === "saving" || status === "conflict" || !valid || !dirty}
          className="w-full mt-4 flex items-center justify-center rounded-[10px] border border-primary bg-surface px-4 py-2 text-[13px] font-semibold text-primary transition-colors hover:bg-primary hover:text-white disabled:opacity-50"
        >
          {status === "saving" ? "Saving..." : status === "saved" ? "Saved!" : status === "error" ? "Save failed" : "Save thresholds"}
        </button>
        <div className="min-h-7 flex items-center">
          {(dirty || status === "conflict") && <button type="button" className="text-sm font-semibold text-primary underline"
            disabled={status === "saving"} onClick={discard}>
            {status === "conflict" ? "Reload latest policy" : "Discard changes"}
          </button>}
        </div>
      </div>
    </section>
  );
}

function ThresholdSlider({ invalid, label, value, minHint, maxHint, color, onChange }: { invalid: boolean, label: string, value: number, minHint: number, maxHint: number, color: string, onChange: (v: number) => void }) {
  const id = useId();
  const percent = 100 * (value - 18) / (92 - 18);
  const permittedFill = `color-mix(in srgb, ${color} 28%, var(--color-border))`;
  const validRangeLabel = minHint <= maxHint ? `Valid ${minHint}–${maxHint}` : "Order conflict";
  return (
    <div className="rounded-xl border border-border bg-surface-raised/60 px-4 py-3">
      <div className="flex items-center justify-between gap-3">
        <label htmlFor={id} className="text-[13px] font-medium text-text">{label}</label>
        <span className="min-w-12 rounded-full px-2.5 py-1 text-center text-[13px] font-bold text-text" style={{ backgroundColor: permittedFill }}>{value}</span>
      </div>
      <span className="sr-only" id={id + "-help"}>Independent axis 18 to 92. {validRangeLabel}.</span>
      <input
        id={id} aria-invalid={invalid} aria-describedby={id + "-help"} step={1}
        type="range"
        min={18}
        max={92}
        value={value}
        aria-valuemin={minHint}
        aria-valuemax={maxHint}
        onChange={(e) => {
          // Keep the track on the absolute score scale while enforcing strict ordering.
          const next = Math.max(minHint, Math.min(maxHint, e.currentTarget.valueAsNumber));
          e.currentTarget.valueAsNumber = next;
          onChange(next);
        }}
        className="nova-range mt-3 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary w-full h-2 bg-border rounded-lg appearance-none cursor-pointer"
        style={{
          "--severity": color,
          background: `linear-gradient(to right, ${color} ${percent}%, var(--color-border) ${percent}%)`
        } as React.CSSProperties}
      />
      <div aria-hidden="true" className="mt-2 flex items-center justify-between gap-2 text-[11px] text-muted">
        <span>18</span>
        <span className="rounded-full bg-surface px-2 py-0.5 font-semibold">{validRangeLabel}</span>
        <span>92</span>
      </div>
    </div>
  );
}
