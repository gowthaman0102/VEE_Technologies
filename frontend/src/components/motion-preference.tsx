"use client";

import { useEffect, useSyncExternalStore } from "react";

const key = "nova.motion";
const options = ["minimal", "balanced", "immersive"] as const;
type Mode = typeof options[number];
let memory: Mode = "balanced";
function snapshot(): Mode {
  try {
    const value = localStorage.getItem(key);
    return options.find(mode => mode === value) ?? memory;
  } catch { return memory; }
}
function subscribe(notify: () => void) {
  window.addEventListener("storage", notify);
  window.addEventListener(key, notify);
  return () => {
    window.removeEventListener("storage", notify);
    window.removeEventListener(key, notify);
  };
}

export function MotionPreference() {
  const mode = useSyncExternalStore(subscribe, snapshot, () => "balanced" as Mode);
  useEffect(() => {
    document.documentElement.dataset.motion = mode;
    const eligible = matchMedia("(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)");
    function move(event: PointerEvent) {
      if (!eligible.matches || !(event.target instanceof Element)) return;
      const card = event.target.closest<HTMLElement>(".nova-spotlight");
      if (!card) return;
      const rect = card.getBoundingClientRect();
      card.style.setProperty("--pointer-x", (event.clientX - rect.left) + "px");
      card.style.setProperty("--pointer-y", (event.clientY - rect.top) + "px");
    }
    if (mode !== "minimal") document.addEventListener("pointermove", move, { passive: true });
    return () => document.removeEventListener("pointermove", move);
  }, [mode]);
  return <label className="flex shrink-0 flex-col text-[10px] font-semibold text-muted">
    Motion
    <select aria-label="Motion" value={mode} onChange={event => {
      memory = event.target.value as Mode;
      try { localStorage.setItem(key, memory); } catch { /* Use the in-memory preference. */ }
      window.dispatchEvent(new Event(key));
    }} className="rounded border border-border bg-surface px-1 text-xs capitalize text-text">
      {options.map(option => <option key={option} value={option}>{option}</option>)}
    </select>
  </label>;
}
