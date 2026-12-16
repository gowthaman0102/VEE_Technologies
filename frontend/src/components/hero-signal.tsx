"use client";

import { CompanyNetwork } from "./company-network";
import { useEffect, useRef } from "react";

const paths = {
  overview: "M45 78a47 47 0 1 1 94 0a47 47 0 1 1-94 0 M92 78l39-26",
  intelligence: "M12 94l48-48 43 29 58-48 58 28 44-29",
  analytics: "M8 99h28V78h30v11h29V54h33v11h30V35h29v12h35V18h40",
  risk: "M6 83h56l14-20 17 32 23-65 21 73 18-27h47l15-17 17 24h31",
  search: "M98 85a33 33 0 1 1 1 0l31 30 M161 43h78m-78 16h51m-51 16h66",
  reports: "M68 92V33h68l17 17v55H68V92 M83 62h48m-48 15h55m-55 15h32 M159 45h15v70H86",
  "article-settings": "M21 82h49l32-39h63l31 32h54 M70 82l41 21h52l33-28",
};
export type HeroKind = keyof typeof paths | "companies";

export function HeroSignal({ kind, disablePointerParallax = false }: { kind: HeroKind; disablePointerParallax?: boolean }) {
  const ref = useRef<SVGSVGElement>(null);
  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    const frame = node.closest(".page-hero-frame");
    const image = frame?.querySelector<HTMLElement>(".hero-art");
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    const fine = matchMedia("(any-hover: hover) and (any-pointer: fine)");
    let zoom: Animation | undefined;
    let raf = 0;
    let x = 0, y = 0;
    function paint() {
      raf = 0;
      if (!frame || !image || node?.dataset.play !== "true") return;
      const rect = frame.getBoundingClientRect();
      const ratio = (offset: number, size: number) => Math.max(-.5, Math.min(.5, offset / size - .5));
      if (!disablePointerParallax) {
        image.style.setProperty("--hero-x", ratio(x - rect.left, rect.width) * 3 + "px");
        image.style.setProperty("--hero-y", ratio(y - rect.top, rect.height) * 3 + "px");
      }
      image.dataset.hover = "true";
    }
    function move(event: Event) {
      if (!(event instanceof PointerEvent) || event.pointerType === "touch" || reduced.matches || !fine.matches) return;
      x = event.clientX;
      y = event.clientY;
      if (!raf) raf = requestAnimationFrame(paint);
    }
    function reset() {
      cancelAnimationFrame(raf);
      raf = 0;
      image?.removeAttribute("data-hover");
      image?.style.removeProperty("--hero-x");
      image?.style.removeProperty("--hero-y");
    }
    const events = { pointerenter: move, pointermove: move, pointerleave: reset, pointercancel: reset };
    for (const [event, listener] of Object.entries(events)) frame?.addEventListener(event, listener);
    window.addEventListener("blur", reset);
    fine.addEventListener("change", reset);
    function reveal(event: Event) {
      if (reduced.matches || !image || !window.getSelection()?.isCollapsed) return;
      if (event.target instanceof Element && event.target.closest("button,a,input,select,textarea,label,[role=button],[role=menu]")) return;
      zoom?.cancel();
      // The underlying CSS scale is the destination, even if hover ends mid-click.
      zoom = image.animate([{ scale: image.dataset.hover ? "1.035" : "1.035", offset: 0 }], {
        duration: 490, easing: "cubic-bezier(.22,.65,.35,1)",
      });
    }
    frame?.addEventListener("click", reveal);
    let seen = false;
    const sync = () => {
      const active = seen && !document.hidden && !reduced.matches;
      node.dataset.play = String(active);
      if (!active) {
        reset();
        zoom?.cancel();
      } else if (image && fine.matches && frame?.matches(":hover")) {
        // The pointer may already be inside on hydration or after a route change.
        image.dataset.hover = "true";
      }
    };
    reduced.addEventListener("change", sync);
    const observer = new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; sync(); });
    observer.observe(node);
    document.addEventListener("visibilitychange", sync);
    return () => {
      observer.disconnect();
      reset();
      for (const [event, listener] of Object.entries(events)) frame?.removeEventListener(event, listener);
      window.removeEventListener("blur", reset);
      fine.removeEventListener("change", reset);
      zoom?.cancel();
      reduced.removeEventListener("change", sync);
      frame?.removeEventListener("click", reveal);
      document.removeEventListener("visibilitychange", sync);
    };
  }, [disablePointerParallax]);
  if (kind === "companies") {
    return <svg ref={ref} className="hero-signal company-network" viewBox="0 0 1086 362"
      preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
      <CompanyNetwork />
    </svg>;
  }
  return <svg ref={ref} className="hero-signal" viewBox="0 0 270 130" aria-hidden="true">
    <path d={paths[kind]} fill="none" stroke="currentColor" opacity=".28" />
    <path className="signal-trace" d={paths[kind]} pathLength="100" fill="none" stroke="currentColor" strokeWidth="2" strokeDasharray="12 88" />
  </svg>;
}
