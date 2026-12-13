import { HeroSignal } from "./hero-signal";
import type { ReactNode } from "react";

type CosmicHeroVariant = "article-settings" | "intelligence" | "risk" | "analytics" | "search" | "companies" | "reports";

type CosmicPageHeroProps = {
  variant: CosmicHeroVariant;
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
  status?: ReactNode;
  rangeControl?: ReactNode;
  imageSrc?: string;
};

function HeroVisual({ variant, imageSrc }: { variant: CosmicHeroVariant; imageSrc?: string }) {
  const visualSrc = imageSrc ?? "/hero-globe.png";

  return (
    <div className={`cosmic-hero-visual cosmic-hero-visual-${variant}`} aria-hidden="true">
      <div className="hero-art">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={visualSrc} alt="" className="cosmic-hero-image" />
        {variant === "companies" && <HeroSignal kind={variant} />}
      </div>
      {variant !== "companies" && <HeroSignal kind={variant} />}
      <div className="page-hero-split cosmic-hero-overlay" />
    </div>
  );
}

export function CosmicPageHero({ variant, eyebrow, title, description, action, status, rangeControl, imageSrc }: CosmicPageHeroProps) {
  return (
    <header className="cosmic-page-hero page-hero-frame">
      <HeroVisual variant={variant} imageSrc={imageSrc} />
      <div className="cosmic-page-hero-content">
        <div className="cosmic-page-hero-copy">
          <span className="cosmic-page-hero-accent" />
          <div>
            <p className="cosmic-page-hero-context">NEAR REAL-TIME MONITORING</p>
            <p className="cosmic-page-hero-command">Intelligence Command Center</p>
            <p className="cosmic-page-hero-eyebrow">{eyebrow}</p>
            <h1>{title}</h1>
            <p className="cosmic-page-hero-description">{description}</p>
          </div>
        </div>
        <div className="cosmic-page-hero-controls">
          {rangeControl && <div className="cosmic-page-hero-range">{rangeControl}</div>}
          {status && <div className="cosmic-page-hero-status">{status}</div>}
          {action && <div className="cosmic-page-hero-action">{action}</div>}
        </div>
      </div>
    </header>
  );
}