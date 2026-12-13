"use client";

import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";

export function GlobalCursorIllumination() {
  const glow = useRef<HTMLDivElement>(null);
  const path = usePathname();
  useEffect(() => {
    try { localStorage.removeItem("nova.motion"); } catch { /* Optional storage. */ }
    const layer = glow.current!;
    const eligible = matchMedia("(any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference)");
    let frame = 0;
    let current: HTMLElement | null = null;
    let x = 0, y = 0, inside = false;

    function reset() {
      cancelAnimationFrame(frame);
      frame = 0;
      inside = false;
      current?.removeAttribute("data-lit");
      current = null;
      layer.removeAttribute("data-visible");
    }
    function paint() {
      frame = 0;
      if (!inside || !eligible.matches || document.hidden) return;
      const target = document.elementFromPoint(x, y);
      if (!target) return reset();
      const card = target.closest<HTMLElement>(".nova-spotlight");
      const rect = card?.getBoundingClientRect();
      if (current !== card) current?.removeAttribute("data-lit");
      current = card;
      layer.style.transform = `translate3d(${x}px,${y}px,0) translate(-50%,-50%)`;
      layer.dataset.visible = card ? "local" : "global";
      if (card && rect) {
        card.style.setProperty("--pointer-x", (x - rect.left) + "px");
        card.style.setProperty("--pointer-y", (y - rect.top) + "px");
        card.setAttribute("data-lit", "");
      }
    }
    function schedule() {
      if (inside && !frame) frame = requestAnimationFrame(paint);
    }
    function move(event: PointerEvent) {
      if (event.pointerType === "touch" || !eligible.matches || document.hidden) return reset();
      x = event.clientX;
      y = event.clientY;
      inside = true;
      schedule();
    }
    function leave(event: PointerEvent) {
      if (!event.relatedTarget) reset();
    }
    const observer = new ResizeObserver(schedule);
    observer.observe(document.body);
    eligible.addEventListener("change", reset);
    document.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerover", move, { passive: true });
    document.addEventListener("pointerout", leave);
    document.addEventListener("pointercancel", reset);
    document.addEventListener("visibilitychange", reset);
    document.addEventListener("scroll", schedule, true);
    document.addEventListener("transitionend", schedule);
    document.addEventListener("toggle", schedule, true);
    window.addEventListener("resize", schedule);
    window.addEventListener("nova:layout", schedule);
    window.addEventListener("blur", reset);
    return () => {
      reset();
      observer.disconnect();
      eligible.removeEventListener("change", reset);
      document.removeEventListener("pointermove", move);
      document.removeEventListener("pointerover", move);
      document.removeEventListener("pointerout", leave);
      document.removeEventListener("pointercancel", reset);
      document.removeEventListener("visibilitychange", reset);
      document.removeEventListener("scroll", schedule, true);
      document.removeEventListener("transitionend", schedule);
      document.removeEventListener("toggle", schedule, true);
      window.removeEventListener("resize", schedule);
      window.removeEventListener("nova:layout", schedule);
      window.removeEventListener("blur", reset);
    };
  }, []);
  useEffect(() => {
    window.dispatchEvent(new Event("nova:layout"));
  }, [path]);
  return <div ref={glow} className="nova-cursor" aria-hidden="true" />;
}
