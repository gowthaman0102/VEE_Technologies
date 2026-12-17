"use client";

import { EscalationHistoryItem } from "@/lib/api";
import { formatArticleTimestamp, formatLabel } from "@/lib/format";
import { toneForRisk } from "@/components/ui/badge";
import { Clock } from "lucide-react";

type Props = {
  items: EscalationHistoryItem[];
  onRetry: () => void;
  error?: boolean;
  isUpdating?: boolean;
};

export function EscalationHistoryCard({ items: escalations, onRetry, error, isUpdating }: Props) {
  return (
    <section className="overflow-hidden rounded-[14px] border border-border bg-surface shadow-[0_4px_18px_rgba(28,23,52,0.06)] flex flex-col">
      <div className="flex flex-wrap items-center justify-between border-b border-border px-6 py-4">
        <div className="flex items-center gap-3">
          <h2 className="text-[16px] font-semibold text-text">Escalation history</h2>
          {isUpdating && <span className="text-[12px] font-medium text-muted">Updating...</span>}
          {error && <span className="text-[12px] font-medium text-critical">Failed to load. <button onClick={onRetry}>Retry</button></span>}
        </div>
      </div>

      <div tabIndex={0} role="region" aria-label="Escalation history" className="p-6 overflow-y-auto max-h-[540px]">
        {escalations.length === 0 && (error || isUpdating) ? null : escalations.length === 0 ? (
          <div className="flex flex-col items-center justify-center text-center text-muted py-10">
            <Clock size={32} className="mb-3 opacity-20" />
            <p className="text-[14px] font-medium">No recent escalations</p>
            <p className="text-[12px] mt-1">Escalated items will appear here</p>
          </div>
        ) : (
          <div className="relative border-l-2 border-border ml-2 space-y-6">
            {escalations.map((item) => (
              <div key={item.article_id} className="timeline-event relative pl-6 [--nova-start:1]">
                <span className={`absolute -left-[5px] top-1.5 h-2 w-2 rounded-full ring-4 ring-surface bg-${toneForRisk(item.risk_level)}`} />
                <div className="flex items-center gap-2">
                  <span className={`text-[13px] font-bold ${item.risk_level === "high" ? "text-[#574392]" : `text-${toneForRisk(item.risk_level)}`}`}>
                    {formatLabel(item.risk_level)}
                  </span>
                </div>
                <p className="mt-1 text-[13px] font-medium leading-5 text-text-body line-clamp-2">
                  {item.title}
                </p>
                <time dateTime={item.updated_at} className="mt-1.5 block text-[11px] text-body">
                  {formatArticleTimestamp(item.updated_at)}
                </time>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
