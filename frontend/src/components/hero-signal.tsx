"use client";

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

// Decorative coordinates in the artwork, independent of company location data.
const links = [
  "M1088 426 Q1165 312 1286 297 Q1390 228 1441 263",
  "M1286 297 Q1400 304 1437 401 Q1580 306 1725 375",
  "M1441 263 Q1610 250 1725 375 Q1840 335 1918 396",
  "M1725 375 Q1795 466 1763 576",
];
const lights = [[1088,426],[1286,297],[1441,263],[1437,401],[1725,375],[1918,396],[1763,576]];

export function HeroSignal({ kind }: { kind: HeroKind }) {
  const ref = useRef<SVGSVGElement>(null);
  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    const frame = node.closest(".page-hero-frame");
    const image = frame?.querySelector<HTMLElement>(".hero-art");
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let zoom: Animation | undefined;
    function reveal(event: Event) {
      if (reduced.matches || !image || !window.getSelection()?.isCollapsed) return;
      if (event.target instanceof Element && event.target.closest("button,a,input,select,textarea,label,[role=button],[role=menu]")) return;
      zoom?.cancel();
      zoom = image.animate([{ scale: "1.065" }, { scale: "1" }], {
        duration: 490, easing: "cubic-bezier(.22,.65,.35,1)",
      });
    }
    frame?.addEventListener("click", reveal);
    let seen = false;
    const sync = () => {
      const active = seen && !document.hidden && !reduced.matches;
      node.dataset.play = String(active);
      if (!active) zoom?.cancel();
    };
    reduced.addEventListener("change", sync);
    const observer = new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; sync(); });
    observer.observe(node);
    document.addEventListener("visibilitychange", sync);
    return () => {
      observer.disconnect();
      zoom?.cancel();
      reduced.removeEventListener("change", sync);
      frame?.removeEventListener("click", reveal);
      document.removeEventListener("visibilitychange", sync);
    };
  }, []);
  if (kind === "companies") {
    return <svg ref={ref} className="hero-signal earth-network" viewBox="0 0 2172 724"
      preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
      <defs>
        <radialGradient id="dawn">
          <stop stopColor="#fff1fa" stopOpacity=".85" />
          <stop offset=".35" stopColor="#b688ff" stopOpacity=".5" />
          <stop offset="1" stopColor="#5e70ff" stopOpacity="0" />
        </radialGradient>
      </defs>
      <ellipse className="earth-dawn" cx="1654" cy="129" rx="460" ry="156" fill="url(#dawn)" />
      {links.map((d, i) => (
        <g key={d} fill="none">
          <path d={d} stroke="#9bbaff" strokeWidth="1.8" opacity=".46" />
          <path className="signal-trace" d={d} stroke="#b7caff" strokeLinecap="round"
            pathLength="100" strokeDasharray="9 91" style={{ animationDelay: -i * 1.4 + "s" }} />
        </g>
      ))}
      {lights.map(([cx,cy], i) => (
        <g key={cx}>
          <circle className="earth-pulse" cx={cx} cy={cy} r="36" fill="url(#dawn)"
            style={{ animationDelay: -i * .7 + "s" }} />
          <circle cx={cx} cy={cy} r="4" fill="#dfecff" />
        </g>
      ))}
    </svg>;
  }
  return <svg ref={ref} className="hero-signal" viewBox="0 0 270 130" aria-hidden="true">
    <path d={paths[kind]} fill="none" stroke="currentColor" opacity=".28" />
    <path className="signal-trace" d={paths[kind]} pathLength="100" fill="none" stroke="currentColor" strokeWidth="2" strokeDasharray="12 88" />
  </svg>;
}
