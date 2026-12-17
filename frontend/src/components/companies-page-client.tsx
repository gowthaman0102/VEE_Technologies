"use client";

import { useDialogFocus } from "./use-dialog-focus";
import { useEffect, useState } from "react";
import {
  AlertTriangle, BarChart3, ChevronRight, Layers,
  Settings, Eye, Activity, Building2, ExternalLink, X
} from "lucide-react";
import Link from "next/link";
import Image from "next/image";
import { EmptyState } from "@/components/ui/empty-state";
import {
  getCompanyOverview,
  getDashboardCompanies,
  type CompanyOverview,
  type DashboardCompanyItem,
  type DashboardCompaniesResponse,
} from "@/lib/api";
import { useAutoRefresh } from "@/lib/use-auto-refresh";
import { PageAmbient } from "@/components/page-ambient";
import { CosmicPageHero } from "@/components/cosmic-page-hero";
import { CoverageGlobe, type CoverageMarker } from "@/components/coverage-globe";

type PriorityLevel = "high" | "medium" | "low";

const PRIORITY_STYLES: Record<PriorityLevel, {
  accentBar: string;
  cardBg: string;
  border: string;
  iconBg: string;
  iconColor: string;
  titleColor: string;
  pillBg: string;
  dot: string;
  desc: string;
  footer: string;
  Icon: typeof AlertTriangle;
}> = {
  high: {
    accentBar: "from-[#9b1c3d] via-[#b83254] to-[#705db5]",
    cardBg: "bg-gradient-to-br from-white via-[#fcf9ff] to-[#f8eff4]",
    border: "border-[#e6c9d6] hover:border-[#9b1c3d]/45",
    iconBg: "bg-[#f9e7ee] ring-1 ring-[#e9b9c7]",
    iconColor: "text-[#9b1c3d]",
    titleColor: "text-[#7a1630]",
    pillBg: "bg-[#f9e7ee] text-[#9b1c3d]",
    dot: "bg-[#9b1c3d]",
    desc: "High risk and time-sensitive subjects",
    footer: "Highest priority monitoring",
    Icon: AlertTriangle,
  },
  medium: {
    accentBar: "from-[#4e389c] via-[#705db5] to-[#9b7bff]",
    cardBg: "bg-gradient-to-br from-white via-[#faf8ff] to-[#f1ecff]",
    border: "border-[#d8cef5] hover:border-[#5a42b3]/50",
    iconBg: "bg-[#eee8ff] ring-1 ring-[#cfc5e8]",
    iconColor: "text-[#4e389c]",
    titleColor: "text-[#32255f]",
    pillBg: "bg-[#eee8ff] text-[#4e389c]",
    dot: "bg-[#6549c7]",
    desc: "Important topics to monitor closely",
    footer: "Active monitoring",
    Icon: BarChart3,
  },
  low: {
    accentBar: "from-[#2f6b7a] via-[#4a8594] to-[#705db5]",
    cardBg: "bg-gradient-to-br from-white via-[#f8fbfd] to-[#eef5f8]",
    border: "border-[#cde0e7] hover:border-[#2f6b7a]/50",
    iconBg: "bg-[#e6f3f7] ring-1 ring-[#bfd9e2]",
    iconColor: "text-[#245968]",
    titleColor: "text-[#1d4652]",
    pillBg: "bg-[#e6f3f7] text-[#245968]",
    dot: "bg-[#2f6b7a]",
    desc: "General awareness and trending topics",
    footer: "Routine monitoring",
    Icon: Eye,
  },
};

function PriorityTopicCard({
  priority,
  topics,
  index,
  onSelect,
}: {
  priority: PriorityLevel;
  topics: string[];
  index: number;
  onSelect: (priority: PriorityLevel) => void;
}) {
  const styles = PRIORITY_STYLES[priority];
  const visibleTopics = topics.slice(0, 10);
  const remaining = Math.max(0, topics.length - 10);

  return (
    <button
      type="button"
      onClick={() => onSelect(priority)}
      aria-label={`View all ${topics.length} ${priority} priority monitoring ${topics.length === 1 ? "topic" : "topics"}`}
      className={`group nova-spotlight companies-topic-card nova-topic-card relative flex h-full w-full flex-col overflow-hidden rounded-2xl border ${styles.border} ${styles.cardBg} text-left shadow-[0_2px_10px_rgba(28,23,52,0.06)] transition-all duration-200 hover:-translate-y-0.5 hover:shadow-[0_12px_26px_rgba(46,35,80,0.12)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary`}
      style={{ animationDelay: `${180 + index * 70}ms` }}
    >
      <div className={`h-1.5 w-full bg-gradient-to-r ${styles.accentBar}`} aria-hidden="true" />

      <div className="relative z-10 flex w-full flex-1 flex-col p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${styles.iconBg} ${styles.iconColor} transition-transform duration-200 group-hover:scale-105`}>
              <styles.Icon size={20} strokeWidth={2.3} aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <h3 className={`text-[15px] font-bold capitalize ${styles.titleColor}`}>{priority} Priority</h3>
              <p className="mt-0.5 text-[11px] font-medium text-muted">{styles.desc}</p>
            </div>
          </div>
          <span className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-[12px] font-bold ${styles.pillBg}`}>
            {topics.length} {topics.length === 1 ? "Topic" : "Topics"}
            <ChevronRight size={14} aria-hidden="true" className="transition-transform duration-200 group-hover:translate-x-0.5" />
          </span>
        </div>

        <ul className={`mt-4 flex-1 grid gap-x-4 gap-y-2 ${visibleTopics.length > 1 ? "grid-cols-1 sm:grid-cols-2" : "grid-cols-1"}`}>
          {visibleTopics.map((t, i) => (
            <li key={`${t}-${i}`} className="flex items-start gap-2 text-[12px] font-medium text-text leading-snug">
              <span className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${styles.dot}`} aria-hidden="true" />
              <span className="truncate" title={t}>{t}</span>
            </li>
          ))}
          {visibleTopics.length === 0 && (
            <li className="text-[12px] italic text-muted">No topics assigned to this priority.</li>
          )}
        </ul>

        <div className="mt-4 flex items-center justify-between gap-2 border-t border-border/60 pt-3">
          <span className="text-[11px] font-medium text-muted">
            {styles.footer} · {topics.length} {topics.length === 1 ? "topic" : "topics"}
          </span>
          <span className={`text-[12px] font-bold ${styles.iconColor} transition-transform duration-200 group-hover:translate-x-0.5`}>
            {remaining > 0 ? `+${remaining} more` : "View all"}
          </span>
        </div>
      </div>
    </button>
  );
}

function PriorityTopicsModal({
  priority,
  topics,
  onClose,
}: {
  priority: PriorityLevel;
  topics: string[];
  onClose: () => void;
}) {
  const styles = PRIORITY_STYLES[priority];
  const dialog = useDialogFocus<HTMLDivElement>(true);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center nova-reader-backdrop p-4 sm:p-6"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        ref={dialog}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="priority-topics-modal-title"
        className="nova-popup relative flex max-h-[85vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-border bg-white shadow-2xl"
      >
        <div className={`h-1.5 w-full bg-gradient-to-r ${styles.accentBar}`} aria-hidden="true" />

        <header className="flex items-center justify-between gap-4 border-b border-border px-6 py-4">
          <div className="flex items-center gap-3">
            <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${styles.iconBg} ${styles.iconColor}`}>
              <styles.Icon size={20} strokeWidth={2.3} aria-hidden="true" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 id="priority-topics-modal-title" className={`text-lg font-bold capitalize ${styles.titleColor}`}>
                  {priority} Priority Topics
                </h3>
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${styles.pillBg}`}>
                  {topics.length} {topics.length === 1 ? "topic" : "topics"}
                </span>
              </div>
              <p className="mt-0.5 text-xs font-medium text-muted">{styles.desc}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close priority topics dialog"
            className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-border bg-surface-raised text-text transition-colors hover:border-critical hover:bg-critical-bg hover:text-critical focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        <div className="overflow-y-auto px-6 py-5">
          {topics.length > 0 ? (
            <ul className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              {topics.map((topic, idx) => (
                <li
                  key={`${topic}-${idx}`}
                  className="flex items-center gap-2.5 rounded-xl border border-border bg-surface-raised px-3.5 py-2.5 text-[13px] font-medium text-text"
                >
                  <span className={`h-2 w-2 shrink-0 rounded-full ${styles.dot}`} aria-hidden="true" />
                  <span className="flex-1">{topic}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="py-6 text-center text-sm text-muted">
              No topics configured under {priority} priority.
            </p>
          )}
        </div>

        <footer className="flex items-center justify-between gap-3 border-t border-border bg-surface-raised px-6 py-3.5">
          <span className="text-xs font-medium text-muted">{styles.footer}</span>
          <div className="flex items-center gap-2">
            <Link
              href="/watchlist"
              className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-white px-3.5 py-1.5 text-xs font-semibold text-text transition-colors hover:border-primary hover:text-primary"
            >
              <Settings size={13} aria-hidden="true" />
              Manage Topics
            </Link>
            <button
              type="button"
              onClick={onClose}
              className="inline-flex items-center rounded-lg bg-primary px-3.5 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-primary-hover"
            >
              Close
            </button>
          </div>
        </footer>
      </div>
    </div>
  );
}

function groupTopics(company: DashboardCompanyItem) {
  const grouped = { high: [] as string[], medium: [] as string[], low: [] as string[] };
  for (const topic of company.monitoring_topics) {
    const priority = topic.priority.toLowerCase();
    if (priority === "high" || priority === "medium" || priority === "low") grouped[priority].push(topic.topic);
    else grouped.low.push(topic.topic);
  }
  return grouped;
}

function getMarkers(overview: CompanyOverview): CoverageMarker[] {
  const markers = new Map<string, CoverageMarker>();
  const records = [...overview.headquarters, ...overview.official_locations.flatMap(group => group.locations)];
  for (const location of records) {
    const {
      latitude,
      longitude,
      label,
      city,
      country,
      location_type: locationType,
      image_url: imageUrl,
      image_alt: imageAlt,
      image_kind: imageKind,
      image_source: imageSource,
      image_license: imageLicense,
    } = location;
    if (!Number.isFinite(latitude) || Math.abs(latitude) > 90 ||
        !Number.isFinite(longitude) || Math.abs(longitude) > 180) continue;
    const names = [label, city, country, locationType].map(value => value.trim().toLowerCase());
    const id = JSON.stringify([...names, latitude, longitude === 180 ? -180 : longitude]);
    if (markers.has(id)) continue;
    const isHQ = overview.headquarters.includes(location) || locationType.toLowerCase() === "headquarters";
    markers.set(id, {
      id,
      latitude,
      longitude,
      label,
      city,
      country,
      locationType,
      isHQ,
      imageUrl: imageUrl ?? undefined,
      imageAlt: imageAlt ?? undefined,
      imageKind: imageKind ?? undefined,
      imageSource: imageSource ?? undefined,
      imageLicense: imageLicense ?? undefined,
      color: isHQ ? "#ffe6a3" : "#c7b8ff",
      size: isHQ ? 1.05 : 0.55,
    });
  }
  return Array.from(markers.values());
}

export function CompaniesPageClient({
  initialData,
  initialOverview,
}: {
  initialData: DashboardCompaniesResponse;
  initialOverview: CompanyOverview | null;
}) {
  const [data, setData] = useState(initialData);
  const [stale, setStale] = useState(false);
  const [overview, setOverview] = useState(initialOverview);
  const [selection, setSelection] = useState<{ companyId: number; markerId: string } | null>(null);
  const [selectedPriority, setSelectedPriority] = useState<PriorityLevel | null>(null);
  const [imageFailed, setImageFailed] = useState(false);

  const company = data.items[0];

  useAutoRefresh(async () => {
    try {
      const nextData = await getDashboardCompanies();
      const nextCompany = nextData.items[0];
      const nextOverview = nextCompany ? await getCompanyOverview(nextCompany.id) : null;
      if (nextCompany?.id !== company?.id) setSelection(null);
      setStale(false);
      setOverview(nextOverview);
      setData(nextData);
    } catch (error) {
      setStale(true);
      console.error("Failed to refresh companies data", error);
    }
  }, { intervalMs: 60_000 });

  const markers = overview ? getMarkers(overview) : [];
  const selectedLocation = company && selection?.companyId === company.id ? markers.find(marker => marker.id === selection.markerId) : null;
  const popup = useDialogFocus<HTMLDivElement>(Boolean(selectedLocation));
  if (!company) return <main className="px-6 py-8 lg:px-8"><EmptyState title="No monitored companies found." /></main>;

  const topics = groupTopics(company);
  function setSelectedLocation(marker: CoverageMarker | null) {
    setImageFailed(false);
    setSelection(marker ? { companyId: company.id, markerId: marker.id } : null);
  }
  const hqImageUrl = selectedLocation?.imageUrl || overview?.headquarters[0]?.image_url || undefined;
  const hqImageAlt = selectedLocation?.imageAlt || overview?.headquarters[0]?.image_alt || `${company.name} Headquarters`;

  return (
    <main className="companies-page relative min-h-[calc(100vh-74px)] w-full overflow-hidden bg-surface-raised">
      <PageAmbient kind="companies" />
      <div className="relative z-10 mx-auto flex min-h-full w-full max-w-[1600px] flex-col gap-5 px-5 pt-8 pb-5 sm:px-6 lg:px-8">
        {process.env.NEXT_PUBLIC_NOVA_PROTECTED === "true" && data.items.length > 1 && (
          <form method="post" action="/auth/company" className="mb-4 flex items-center gap-3">
            <label htmlFor="active-company">Monitored company</label>
            <select id="active-company" name="company" defaultValue={company.id}>
              {data.items.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
            <button type="submit" className="nova-button rounded border px-3 py-2">Switch company</button>
          </form>
        )}
        <CosmicPageHero
          variant="companies"
          imageSrc="/companies-network.webp"
          eyebrow="COMPANIES"
          title="Live Intelligence Overview"
          description={`Real-time analysis from ${company.name} across monitored sources.`}
        />
        {stale && <p role="status" className="text-sm text-high">Refresh failed. Showing the previous company snapshot.</p>}

        {/* Monitoring Topics */}
        <section className="min-h-0 flex-1 animate-[fadeIn_0.5s_ease-out_200ms_both]">
          <div className="flex flex-col justify-between gap-4 border-b border-border pb-4 md:flex-row md:items-end">
            <div className="flex items-center gap-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-white border border-border shadow-sm text-text">
                <Layers size={22} strokeWidth={2.2} />
              </div>
              <div>
                <h2 className="text-[22px] lg:text-[24px] font-bold text-text">
                  Monitoring Topics
                </h2>
                <p className="mt-1.5 text-[15px] font-medium text-muted">
                  AI is monitoring <span className="font-semibold text-text">{company.monitoring_topics.length} topics</span> across global media and online sources
                </p>
              </div>
            </div>

            <div className="flex items-center gap-5">
              <Link href="/watchlist" className="flex items-center gap-2 rounded-lg border border-border bg-surface px-5 py-2.5 text-sm font-semibold text-text shadow-[0_1px_2px_rgba(28,23,52,0.06)] transition-colors hover:border-border-strong">
                <Settings size={16} /> Manage Topics
              </Link>
            </div>
          </div>

          <div className="mt-5 grid min-h-0 grid-cols-1 gap-5 lg:grid-cols-3 lg:gap-6 items-stretch">
            <PriorityTopicCard priority="high" topics={topics.high} index={0} onSelect={setSelectedPriority} />
            <PriorityTopicCard priority="medium" topics={topics.medium} index={1} onSelect={setSelectedPriority} />
            <PriorityTopicCard priority="low" topics={topics.low} index={2} onSelect={setSelectedPriority} />
          </div>
        </section>

        {overview && (
          <>
            <section key={company.id} className="company-profile grid grid-cols-1 gap-4 lg:grid-cols-2">
              <article className="rounded-xl border border-border bg-surface p-4 shadow-[0_1px_2px_rgba(28,23,52,0.06)]">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
                    <Building2 size={20} aria-hidden="true" />
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-text">Company Profile Summary</h2>
                    <p className="text-xs font-medium text-muted">Live monitoring configuration</p>
                  </div>
                </div>
                <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
                  <div>
                    <dt className="text-xs font-medium text-muted">Industry</dt>
                    <dd className="mt-1 font-semibold text-text">{overview.company.industry || "Not configured"}</dd>
                  </div>
                  <div>
                    <dt className="text-xs font-medium text-muted">Status</dt>
                    <dd className="mt-1 font-semibold text-text">{overview.company.is_active ? "Active" : "Inactive"}</dd>
                  </div>
                </dl>
                <div className="mt-4 flex flex-wrap gap-2 text-xs">
                  {overview.company.aliases.map((alias, i) => (
                    <span key={`${alias}-${i}`} className="rounded-full bg-surface-raised px-2.5 py-1 font-medium text-muted">{alias}</span>
                  ))}
                </div>
                {overview.company.website && (
                  <a href={overview.company.website} target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline">
                    Company website <ExternalLink size={13} aria-hidden="true" />
                  </a>
                )}
              </article>

              <article className="rounded-xl border border-border bg-surface p-4 shadow-[0_1px_2px_rgba(28,23,52,0.06)]">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-high-bg text-high">
                    <Activity size={20} aria-hidden="true" />
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-text">Company Health Snapshot</h2>
                    <p className="text-xs font-medium text-muted">Company-scoped live signals</p>
                  </div>
                </div>
                <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                  <div className="nova-spotlight rounded-lg p-1"><span className="text-xs text-muted">Articles</span><p className="mt-1 font-bold text-text">{overview.health.total_articles}</p></div>
                  <div className="nova-spotlight rounded-lg p-1"><span className="text-xs text-muted">Active alerts</span><p className="mt-1 font-bold text-text">{overview.health.active_alerts}</p></div>
                  <div className="nova-spotlight rounded-lg p-1"><span className="text-xs text-muted">High risk</span><p className="mt-1 font-bold text-high">{overview.health.high_risk_count}</p></div>
                  <div className="nova-spotlight rounded-lg p-1"><span className="text-xs text-muted">Critical risk</span><p className="mt-1 font-bold text-critical">{overview.health.critical_risk_count}</p></div>
                </div>
                <div className="mt-4 border-t border-border pt-3 text-xs font-medium text-muted">
                  Sentiment: <span className="text-success">{overview.health.sentiment.positive} positive</span>, {overview.health.sentiment.neutral} neutral, <span className="text-critical">{overview.health.sentiment.negative} negative</span>
                </div>
              </article>
            </section>

            <section className="mt-8 flex w-full flex-col items-center animate-[fadeIn_0.5s_ease-out_300ms_both]">
              <div className="w-full text-center mb-6">
                <h2 className="text-[22px] lg:text-[24px] font-bold text-text">Global Company Presence</h2>
                <p className="mt-1.5 text-[15px] text-muted">Verified company locations and operating geographies</p>
              </div>

              <div data-reflection="dark" className="relative flex h-[clamp(360px,75vw,500px)] w-full items-center justify-center overflow-hidden rounded-2xl border border-primary-border/35 bg-[radial-gradient(circle_at_52%_48%,rgba(123,92,255,0.28),rgba(27,20,85,0.92)_48%,#080725_100%)] shadow-[0_18px_48px_rgba(28,23,52,0.22)]">
                <div className="cosmic-hero-stars pointer-events-none" aria-hidden="true" />
                <div className="cosmic-hero-grid pointer-events-none" aria-hidden="true" />
                <CoverageGlobe
                  key={overview.company.id}
                  onMarkerClick={(marker) => setSelectedLocation(marker)}
                  selected={selectedLocation}
                  markers={markers}
                />

                {/* Headquarters Image-Only Popup */}
                {selectedLocation && (
                  <div
                    className="absolute inset-0 z-50 flex items-center justify-center nova-location-backdrop p-4"
                    onClick={() => setSelectedLocation(null)}
                  >
                    <div
                      className="relative w-full max-w-[520px] overflow-hidden rounded-2xl border border-violet-400/30 bg-[#0b1022] shadow-[0_20px_50px_rgba(20,10,40,0.85)] nova-popup"
                      onClick={(e) => e.stopPropagation()}
                      ref={popup}
                      tabIndex={-1}
                      role="dialog"
                      aria-modal="true"
                      onKeyDown={event => { if (event.key === "Escape") setSelectedLocation(null); }}
                      aria-label={hqImageAlt}
                    >
                      <button
                        type="button"
                        onClick={() => setSelectedLocation(null)}
                        className="absolute right-3 top-3 z-10 flex h-8 w-8 items-center justify-center rounded-full bg-black/65 text-white/90 hover:bg-black/90 hover:text-white transition-colors focus:outline-none focus:ring-2 focus:ring-violet-400"
                        aria-label="Close dialog"
                      >
                        <X size={16} />
                      </button>

                      {hqImageUrl && !imageFailed ? (
                        <Image
                          src={hqImageUrl}
                          alt={hqImageAlt}
                          width={1200}
                          height={800}
                          unoptimized
                          onError={() => setImageFailed(true)}
                          className="block max-h-[380px] w-full object-cover"
                        />
                      ) : (
                        <div className="flex w-full items-center gap-3 px-5 py-6 text-violet-200">
                          <Building2 className="h-7 w-7 shrink-0" aria-hidden="true" />
                          <div>
                            <p className="text-sm font-semibold text-white">{selectedLocation.label}</p>
                            <p className="mt-1 text-xs text-violet-200/80">
                              {[selectedLocation.city, selectedLocation.country].filter(Boolean).join(", ")}
                            </p>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </section>
          </>
        )}
      </div>

      {selectedPriority && (
        <PriorityTopicsModal
          priority={selectedPriority}
          topics={topics[selectedPriority]}
          onClose={() => setSelectedPriority(null)}
        />
      )}
    </main>
  );
}
