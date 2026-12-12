"use client";

import { useEffect, useRef } from "react";

const paths = {
  overview: "M45 78a47 47 0 1 1 94 0a47 47 0 1 1-94 0 M92 78l39-26",
  intelligence: "M12 94l48-48 43 29 58-48 58 28 44-29",
  analytics: "M8 99h28V78h30v11h29V54h33v11h30V35h29v12h35V18h40",
  companies: "M16 90c8-48 196-105 233-69S70 138 21 107s159-80 208-54",
  risk: "M6 83h56l14-20 17 32 23-65 21 73 18-27h47l15-17 17 24h31",
  search: "M98 85a33 33 0 1 1 1 0l31 30 M161 43h78m-78 16h51m-51 16h66",
  reports: "M68 92V33h68l17 17v55H68V92 M83 62h48m-48 15h55m-55 15h32 M159 45h15v70H86",
  "article-settings": "M21 82h49l32-39h63l31 32h54 M70 82l41 21h52l33-28",
};
export type HeroKind = keyof typeof paths;

export function HeroSignal({ kind }: { kind: HeroKind }) {
  const ref = useRef<SVGSVGElement>(null);
  useEffect(() => {
    const node = ref.current;
    if (!node || !("IntersectionObserver" in window)) return;
    let seen = false;
    const sync = () => { node.dataset.play = String(seen && !document.hidden); };
    const observer = new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; sync(); });
    observer.observe(node);
    document.addEventListener("visibilitychange", sync);
    return () => { observer.disconnect(); document.removeEventListener("visibilitychange", sync); };
  }, []);
  return <svg ref={ref} className="hero-signal" viewBox="0 0 270 130" aria-hidden="true">
    <path d={paths[kind]} fill="none" stroke="currentColor" opacity=".28" />
    <path className="signal-trace" d={paths[kind]} pathLength="100" fill="none" stroke="currentColor" strokeWidth="2" strokeDasharray="12 88" />
  </svg>;
}
