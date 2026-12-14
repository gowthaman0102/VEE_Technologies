"use client";

import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";

// Explicit surface boundaries handle translucent controls and background images.
function toneAt(target: Element) {
  const dark = ".nova-sidebar,.page-hero-frame,.bg-sidebar,[data-reflection=dark]";
  const surface = target.closest(`${dark},.bg-primary,.bg-white,.bg-card,.bg-surface,button,a,input,select,textarea,[role=dialog]`);
  if (!surface) return "light";
  if (surface.matches(dark)) return "dark";
  const style = getComputedStyle(surface);
  const channels = style.backgroundColor.match(/[\d.]+/g)?.map(Number);
  if (channels && style.backgroundColor.startsWith("rgb") && (channels[3] ?? 1) > .55) {
    const [r,g,b] = channels;
    return r*.213 + g*.715 + b*.072 < 165 ? "dark" : "light";
  }
  return surface.matches(".bg-primary") || surface.closest(dark) ? "dark" : "light";
}

// Measure only direct text runs of the hit element when it changes. Padding
// keeps the full reflection, while glyphs get a softer center and shoulder.
function textBounds(target: Element) {
  if (target.matches("input,textarea,select,[role=status]")) return [target.getBoundingClientRect()];
  const boxes: DOMRect[] = [];
  const range = document.createRange();
  for (const node of target.childNodes) {
    if (node.nodeType !== Node.TEXT_NODE || !node.textContent?.trim()) continue;
    range.selectNodeContents(node);
    boxes.push(...range.getClientRects());
  }
  return boxes;
}

function reflectionStrength(x: number, y: number, boxes: DOMRect[]) {
  const margin = 9;
  let distance = margin;
  for (const box of boxes) {
    distance = Math.min(distance, Math.max(box.left - x, x - box.right, box.top - y, y - box.bottom, 0));
    if (!distance) break;
  }
  return Math.round(30 + 70 * distance / margin) + "%";
}

export function GlobalCursorIllumination() {
  const glow = useRef<HTMLDivElement>(null);
  const path = usePathname();
  useEffect(() => {
    try { localStorage.removeItem("nova.motion"); } catch { /* Optional storage. */ }
    const layer = glow.current!;
    const eligible = matchMedia("(any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference)");
    let frame = 0;
    let text: DOMRect[] = [];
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
      layer.style.removeProperty("clip-path");
      layer.removeAttribute("data-visible");
    }
    function paint() {
      frame = 0;
      if (!inside || !eligible.matches || document.hidden) return;
      const target = document.elementFromPoint(x, y);
      if (!target) return reset();
      if (target !== previous) {
        text = textBounds(target);
        layer.dataset.tone = toneAt(target);
        previous = target;
      }
      const card = layer.dataset.tone === "light" ? target.closest<HTMLElement>(".nova-spotlight:hover") : null;
      const rect = card?.getBoundingClientRect();
      const strength = reflectionStrength(x, y, text);
      if (current !== card) current?.removeAttribute("data-lit");
      layer.style.setProperty("--nova-strength", strength);
      current = card;
      layer.style.transform = `translate3d(${x}px,${y}px,0) translate(-50%,-50%)`;
      layer.dataset.visible = card ? "local" : "global";
      if (card && rect) {
        // The card paints behind its own text. Cut that exact region out
        // of the viewport reflection so the falloff continues past each edge.
        const dx = x - rect.left, dy = y - rect.top;
        const left = `calc(50% - ${dx}px)`, top = `calc(50% - ${dy}px)`;
        const right = `calc(50% + ${rect.width - dx}px)`, bottom = `calc(50% + ${rect.height - dy}px)`;
        layer.style.clipPath = `polygon(evenodd,0 0,100% 0,100% 100%,0 100%,0 0,
          ${left} ${top},${right} ${top},${right} ${bottom},${left} ${bottom},${left} ${top})`;
        card.style.setProperty("--nova-strength", strength);
        card.style.setProperty("--pointer-x", dx + "px");
        card.style.setProperty("--pointer-y", dy + "px");
        card.setAttribute("data-lit", "");
      } else {
        layer.style.removeProperty("clip-path");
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
