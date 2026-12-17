"use client";

import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";

const panels = [
  ".nova-spotlight", ".nova-card", ".nova-article", "article.border", "section.border",
  ".nova-popup", "[role=dialog]", "#monitoring-details",
].join(",");
const controls = [
  "button", "a[href]", ".nova-nav", ".category-card", "[role=tab]", "[role=option]",
  "[role=menuitem]", "[role=switch]", "label:has(input,select)", ".nova-results > li",
  "ul.divide-y > li", ".relative:has(> .lucide-search + input)",
].join(",");
const icons = "svg.lucide,svg.nova-kpi-icon";
const owners = panels + "," + controls;

// Walk through transparent children only when the hit target changes.
function toneAt(target: Element) {
  for (let node: Element | null = target; node; node = node.parentElement) {
    if (node.matches(".nova-sidebar,.page-hero-frame,.bg-sidebar,.bg-primary,[data-reflection=dark]")) return "dark";
    if (node.matches(".bg-white,.bg-card,.bg-surface,.bg-surface-raised,[data-reflection=light]")) return "light";
    const color = getComputedStyle(node).backgroundColor;
    if (!color.startsWith("rgb")) continue;
    const [r, g, b, alpha = 1] = color.match(/[\d.]+/g)!.map(Number);
    if (alpha > .55) return r * .213 + g * .715 + b * .072 < 165 ? "dark" : "light";
  }
  return "light";
}

// Project onto the nearest edge. Only the masked border uses these coordinates.
function illuminate(card: HTMLElement, rect: DOMRect, x: number, y: number) {
  const dx = x - rect.left, dy = y - rect.top;
  const horizontal = Math.min(dx, rect.width - dx) < Math.min(dy, rect.height - dy);
  const edgeX = horizontal ? (dx < rect.width / 2 ? 0 : rect.width) : dx;
  const edgeY = horizontal ? dy : (dy < rect.height / 2 ? 0 : rect.height);
  if (card.classList.contains("nova-spotlight")) card.style.setProperty("--pointer-x", dx + "px");
  card.style.setProperty("--edge-x", edgeX + "px");
  card.style.setProperty("--edge-y", edgeY + "px");
  if (card.dataset.novaEdge !== "panel") return;
  card.style.setProperty("--shadow-x", (2 - 4 * dx / rect.width).toFixed(1) + "px");
  card.style.setProperty("--shadow-y", (5 - 2 * dy / rect.height).toFixed(1) + "px");
}

export function GlobalCursorIllumination() {
  const glow = useRef<HTMLDivElement>(null);
  const path = usePathname();
  useEffect(() => {
    try { localStorage.removeItem("nova.motion"); } catch { /* Optional storage. */ }
    const layer = glow.current!;
    const eligible = matchMedia("(any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference) and (forced-colors:none)");
    let frame = 0;
    let icon: Element | null = null;
    let previous: Element | null = null;
    let current: HTMLElement | null = null;
    let x = 0, y = 0, inside = false;

    function reset() {
      cancelAnimationFrame(frame);
      frame = 0;
      inside = false;
      current?.removeAttribute("data-lit");
      current = null;
      previous = null;
      icon?.removeAttribute("data-nova-icon");
      icon = null;
      layer.removeAttribute("data-visible");
    }
    function paint() {
      frame = 0;
      if (!inside || !eligible.matches || document.hidden) return;
      const target = document.elementFromPoint(x, y);
      if (!target) return reset();
      let rect: DOMRect | undefined;
      if (target !== previous) {
        previous = target;
        const tone = toneAt(target);
        const control = target.closest<HTMLElement>(owners);
        // A row inside an existing KPI keeps its own hover styling without
        // switching off the panel or starting a second highlight.
        let next = target.closest<HTMLElement>(".nova-spotlight") ?? control;
        if (target.closest(":disabled,[aria-disabled=true],[data-generating],[data-scan]")) next = null;
        const glyph = target.closest(icons) ?? control?.querySelector(icons);
        const active = next && glyph?.closest(owners) === control ? glyph : null;
        const anchor = next && getComputedStyle(next).position === "static";
        rect = next?.getBoundingClientRect();
        layer.dataset.tone = tone;
        if (current !== next) current?.removeAttribute("data-lit");
        if (icon !== active) icon?.removeAttribute("data-nova-icon");
        current = next;
        icon = active;
        if (current) {
          if (anchor) current.dataset.novaAnchor = "";
          current.dataset.novaEdge = current.matches(panels) && !current.matches(".category-card") ? "panel" : "trace";
          current.dataset.lit = "";
        }
        if (icon) icon.setAttribute("data-nova-icon", tone);
      } else {
        rect = current?.getBoundingClientRect();
      }
      layer.style.transform = `translate3d(${x}px,${y}px,0) translate(-50%,-50%)`;
      layer.dataset.visible = "global";
      if (current && rect?.width && rect.height) illuminate(current, rect, x, y);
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
    function layout() {
      previous = null;
      schedule();
    }
    function transition(event: TransitionEvent) {
      if (event.propertyName === "background-color" || event.propertyName === "translate") layout();
    }
    const observer = new ResizeObserver(layout);
    observer.observe(document.body);
    eligible.addEventListener("change", reset);
    document.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerover", move, { passive: true });
    document.addEventListener("pointerout", leave);
    document.addEventListener("pointercancel", reset);
    document.addEventListener("visibilitychange", reset);
    document.addEventListener("scroll", layout, true);
    document.addEventListener("transitionend", transition);
    document.addEventListener("focusin", layout);
    document.addEventListener("toggle", layout, true);
    window.addEventListener("resize", layout);
    window.addEventListener("nova:layout", layout);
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
      document.removeEventListener("scroll", layout, true);
      document.removeEventListener("transitionend", transition);
      document.removeEventListener("focusin", layout);
      document.removeEventListener("toggle", layout, true);
      window.removeEventListener("resize", layout);
      window.removeEventListener("nova:layout", layout);
      window.removeEventListener("blur", reset);
    };
  }, []);
  useEffect(() => {
    window.dispatchEvent(new Event("nova:layout"));
  }, [path]);
  return <div ref={glow} className="nova-cursor" aria-hidden="true" />;
}
