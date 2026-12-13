"use client";

import { useEffect } from "react";

export function KpiSpotlight() {
  useEffect(() => {
    try { localStorage.removeItem("nova.motion"); } catch { /* Storage may be disabled. */ }
    const eligible = matchMedia("(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)");
    let frame = 0;
    let current: HTMLElement | null = null;
    let x = 0, y = 0;
    function reset() {
      cancelAnimationFrame(frame);
      frame = 0;
      current?.removeAttribute("data-lit");
      current = null;
    }
    function paint() {
      frame = 0;
      if (!current?.isConnected) return;
      const rect = current.getBoundingClientRect();
      current.style.setProperty("--pointer-x", (x - rect.left) + "px");
      current.style.setProperty("--pointer-y", (y - rect.top) + "px");
      current.setAttribute("data-lit", "");
    }
    function move(event: PointerEvent) {
      if (!eligible.matches || event.pointerType === "touch") return;
      const card = event.target instanceof Element ? event.target.closest<HTMLElement>(".nova-spotlight") : null;
      if (current !== card) reset();
      if (!card) return;
      current = card;
      x = event.clientX;
      y = event.clientY;
      if (!frame) frame = requestAnimationFrame(paint);
    }
    function leave(event: PointerEvent) {
      if (current && (!(event.relatedTarget instanceof Node) || !current.contains(event.relatedTarget))) reset();
    }
    eligible.addEventListener("change", reset);
    document.addEventListener("pointerover", move, { passive: true });
    document.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerout", leave);
    window.addEventListener("blur", reset);
    return () => {
      reset();
      eligible.removeEventListener("change", reset);
      document.removeEventListener("pointerover", move);
      document.removeEventListener("pointermove", move);
      document.removeEventListener("pointerout", leave);
      window.removeEventListener("blur", reset);
    };
  }, []);
  return null;
}
