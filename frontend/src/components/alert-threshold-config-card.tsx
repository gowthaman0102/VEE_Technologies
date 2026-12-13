"use client";

import { useEffect, useId, useRef, useState } from "react";
import { ClientConfiguration, updateCompanyConfiguration } from "@/lib/api";

type Props = {
  config: ClientConfiguration;
  onSaved: (newConfig: ClientConfiguration) => void;
};

export function AlertThresholdConfigCard({ config, onSaved }: Props) {
  const saved = config.risk;
  const invalid = saved.medium_threshold < 18 || saved.critical_threshold > 92 ||
    saved.medium_threshold >= saved.high_threshold || saved.high_threshold >= saved.critical_threshold;
  const [draft, setDraft] = useState(() => invalid
    ? { medium_threshold: 40, high_threshold: 65, critical_threshold: 85 }
    : saved);
  const mounted = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);
  const saving = useRef(false);
  const { critical_threshold: critical, high_threshold: high, medium_threshold: medium } = draft;
  const valid = [medium, high, critical].every(value => Number.isInteger(value) && value >= 18 && value <= 92)
    && medium < high && high < critical;
  const [status, setStatus] = useState<"idle" | "saving" | "saved" | "error">("idle");

  useEffect(() => {
    if (status !== "saved" && status !== "error") return;
    const timer = setTimeout(() => setStatus("idle"), 3000);
    return () => clearTimeout(timer);
  }, [status]);

  const handleSave = async () => {
    if (saving.current || !valid) return;
    saving.current = true;
    setStatus("saving");
    try {
      const updated = await updateCompanyConfiguration(config.company_id, {
        risk: {
          critical_threshold: critical,
          high_threshold: high,
          medium_threshold: medium,
        },
      });
      if (!mounted.current) return;
      if (updated.company_id !== config.company_id) {
        setStatus("error");
        return;
      }
      setDraft(updated.risk);
      onSaved(updated);
      setStatus("saved");
    } catch {
      if (mounted.current) setStatus("error");
    } finally {
      saving.current = false;
    }
  };

  function edit(key: keyof typeof draft, value: number) {
    if (!Number.isInteger(value)) return;
    setStatus("idle");
    setDraft(previous => {
      const low = key === "critical_threshold" ? previous.high_threshold + 1 : key === "high_threshold" ? previous.medium_threshold + 1 : 18;
      const high = key === "medium_threshold" ? previous.high_threshold - 1 : key === "high_threshold" ? previous.critical_threshold - 1 : 92;
      return { ...previous, [key]: Math.max(low, Math.min(high, value)) };
    });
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
        <p role="status" className="text-xs font-medium text-muted">{critical !== config.risk.critical_threshold || high !== config.risk.high_threshold || medium !== config.risk.medium_threshold ? "Unsaved thresholds" : "Saved thresholds"}</p>
        <fieldset disabled={status === "saving"} className="space-y-6">
          <ThresholdSlider label="Critical alert at" value={critical} color="var(--color-critical)" limits={[high + 1, 92]} onChange={v => edit("critical_threshold", v)} />
          <ThresholdSlider label="High alert at" value={high} color="#ea580c" limits={[medium + 1, critical - 1]} onChange={v => edit("high_threshold", v)} />
          <ThresholdSlider label="Medium alert at" value={medium} color="#eab308" limits={[18, high - 1]} onChange={v => edit("medium_threshold", v)} />
        </fieldset>
        
        <button
          onClick={handleSave}
          disabled={status === "saving" || !valid}
          className="w-full mt-4 flex items-center justify-center rounded-[10px] border border-primary bg-surface px-4 py-2 text-[13px] font-semibold text-primary transition-colors hover:bg-primary hover:text-white disabled:opacity-50"
        >
          {status === "saving" ? "Saving..." : status === "saved" ? "Saved!" : status === "error" ? "Save failed" : "Save thresholds"}
        </button>
      </div>
    </section>
  );
}

function ThresholdSlider({ limits, label, value, color, onChange }: { limits: [number, number], label: string, value: number, color: string, onChange: (v: number) => void }) {
  const id = useId();
  const percent = 100 * (value - limits[0]) / Math.max(1, limits[1] - limits[0]);
  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <label htmlFor={id} className="text-[13px] font-medium text-text">{label}</label>
        <span className="text-[13px] font-bold text-text">{value}</span>
      </div>
      <span className="sr-only" id={id + "-help"}>Allowed range {limits[0]} to {limits[1]}.</span>
      <input
        id={id} aria-describedby={id + "-help"} step={1}
        type="range"
        min={limits[0]}
        max={limits[1]}
        value={value}
        onChange={(e) => onChange(e.target.valueAsNumber)}
        className="nova-range w-full h-1.5 bg-border rounded-lg appearance-none cursor-pointer"
        style={{
          "--severity": color,
          background: `linear-gradient(to right, ${color} ${percent}%, var(--color-border) ${percent}%)`
        } as React.CSSProperties}
      />
    </div>
  );
}
