"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { Check, ChevronLeft, ChevronRight, X } from "lucide-react";
import { focusRing } from "@/components/ui/button-styles";

export function getPaginationPageNumbers(
  totalPages: number,
  current: number,
): Array<number | "ellipsis"> {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, index) => index + 1);
  }
  const pages = new Set<number>([1, current - 1, current, current + 1, totalPages]);
  const sorted = Array.from(pages)
    .filter((page) => page >= 1 && page <= totalPages)
    .sort((a, b) => a - b);

  const result: Array<number | "ellipsis"> = [];
  for (let i = 0; i < sorted.length; i += 1) {
    const page = sorted[i];
    const prev = sorted[i - 1];
    if (prev !== undefined && page - prev > 1) {
      result.push("ellipsis");
    }
    result.push(page);
  }
  return result;
}

type PaginationFooterProps = {
  totalItems: number;
  page: number;
  pageSize: number;
  onPageChange: (nextPage: number) => void;
  onPageSizeChange: (nextSize: number) => void;
  pageSizeOptions?: readonly number[];
  maxPageSize?: number;
  itemLabel?: string;
  allowCustomPageSize?: boolean;
  disabled?: boolean;
  className?: string;
};

export function PaginationFooter({
  totalItems,
  page,
  pageSize,
  onPageChange,
  onPageSizeChange,
  pageSizeOptions = [10, 20, 50, 100, 200],
  maxPageSize = 500,
  itemLabel = "articles",
  allowCustomPageSize = true,
  disabled = false,
  className = "",
}: PaginationFooterProps) {
  const [editingCustom, setEditingCustom] = useState(false);
  const [customDraft, setCustomDraft] = useState(String(pageSize));
  const [customError, setCustomError] = useState("");
  const customInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (editingCustom) {
      customInputRef.current?.focus();
      customInputRef.current?.select();
    }
  }, [editingCustom]);

  if (totalItems <= 0) return null;

  const availableOptions = pageSizeOptions.filter((option) => option <= maxPageSize);
  const isPreset = availableOptions.includes(pageSize);
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(1, page), totalPages);
  const rangeStart = (safePage - 1) * pageSize + 1;
  const rangeEnd = Math.min(safePage * pageSize, totalItems);

  const openCustomEditor = () => {
    setCustomDraft(String(pageSize));
    setCustomError("");
    setEditingCustom(true);
  };

  const closeCustomEditor = () => {
    setEditingCustom(false);
    setCustomError("");
  };

  const handleApplyCustom = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const parsed = Number.parseInt(customDraft.trim(), 10);
    if (!Number.isFinite(parsed) || parsed < 1 || parsed > maxPageSize) {
      setCustomError(`1–${maxPageSize}`);
      return;
    }
    setCustomError("");
    setEditingCustom(false);
    if (parsed !== pageSize) {
      onPageSizeChange(parsed);
    }
  };

  return (
    <div
      className={`flex flex-col gap-3 border-t border-border bg-surface-raised px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6 ${className}`}
    >
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-muted">
        <span>
          Showing{" "}
          <strong className="font-semibold text-text">
            {rangeStart.toLocaleString()}–{rangeEnd.toLocaleString()}
          </strong>{" "}
          of <strong className="font-semibold text-text">{totalItems.toLocaleString()}</strong>{" "}
          {itemLabel}
        </span>

        {!editingCustom ? (
          <label className="inline-flex items-center gap-1.5">
            <span>Rows:</span>
            <select
              aria-label={`Rows per page (${itemLabel})`}
              value={String(pageSize)}
              disabled={disabled}
              onChange={(event) => {
                const raw = event.target.value;
                if (raw === "__custom__") {
                  openCustomEditor();
                  return;
                }
                const nextSize = Number(raw);
                if (Number.isFinite(nextSize) && nextSize >= 1) {
                  onPageSizeChange(nextSize);
                }
              }}
              className={`rounded-lg border border-border bg-surface px-2.5 py-1 text-xs font-semibold text-text focus:border-primary focus:outline-none disabled:opacity-50 ${focusRing}`}
            >
              {availableOptions.map((option) => (
                <option key={option} value={String(option)}>
                  {option}
                </option>
              ))}
              {!isPreset && (
                <option value={String(pageSize)}>
                  {pageSize} (Custom)
                </option>
              )}
              {allowCustomPageSize && (
                <option value="__custom__">Custom…</option>
              )}
            </select>
          </label>
        ) : (
          <form onSubmit={handleApplyCustom} className="inline-flex flex-wrap items-center gap-1.5">
            <label htmlFor="pagination-custom-rows" className="text-xs text-muted">
              Rows:
            </label>
            <input
              id="pagination-custom-rows"
              ref={customInputRef}
              type="number"
              min={1}
              max={maxPageSize}
              step={1}
              value={customDraft}
              onChange={(event) => {
                setCustomDraft(event.target.value);
                if (customError) setCustomError("");
              }}
              onKeyDown={(event) => {
                if (event.key === "Escape") {
                  event.stopPropagation();
                  closeCustomEditor();
                }
              }}
              aria-label={`Enter custom rows per page between 1 and ${maxPageSize}`}
              className={`h-7 w-20 rounded-lg border bg-surface px-2 text-xs font-semibold text-text focus:outline-none ${
                customError ? "border-critical focus:border-critical" : "border-primary focus:border-primary"
              } ${focusRing}`}
            />
            <button
              type="submit"
              aria-label="Apply custom row count"
              title="Apply row count"
              className={`inline-flex h-7 items-center gap-1 rounded-lg bg-primary px-2.5 text-[11px] font-semibold text-white transition-colors hover:bg-primary-hover ${focusRing}`}
            >
              <Check className="h-3 w-3" aria-hidden="true" />
              Apply
            </button>
            <button
              type="button"
              onClick={closeCustomEditor}
              aria-label="Cancel custom row count"
              title="Cancel"
              className={`inline-flex h-7 w-7 items-center justify-center rounded-lg border border-border bg-surface text-muted transition-colors hover:text-text ${focusRing}`}
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
            <span className={`text-[11px] ${customError ? "font-semibold text-critical" : "text-muted"}`}>
              {customError ? `Enter ${customError}` : `Max ${maxPageSize}`}
            </span>
          </form>
        )}
      </div>

      <nav aria-label={`${itemLabel} pagination`} className="flex items-center gap-1.5 self-end sm:self-auto">
        <button
          type="button"
          aria-label="Previous page"
          disabled={disabled || safePage <= 1}
          onClick={() => onPageChange(Math.max(1, safePage - 1))}
          className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-surface text-body transition-colors hover:border-border-strong disabled:cursor-not-allowed disabled:opacity-45 ${focusRing}`}
        >
          <ChevronLeft className="h-4 w-4" aria-hidden="true" />
        </button>

        {getPaginationPageNumbers(totalPages, safePage).map((entry, idx) =>
          entry === "ellipsis" ? (
            <span key={`ellipsis-${idx}`} className="px-1.5 text-xs text-muted select-none">
              …
            </span>
          ) : (
            <button
              key={entry}
              type="button"
              disabled={disabled}
              onClick={() => onPageChange(entry)}
              aria-label={`Go to page ${entry}`}
              aria-current={safePage === entry ? "page" : undefined}
              className={`inline-flex h-8 min-w-8 items-center justify-center rounded-lg px-2 text-xs font-semibold disabled:opacity-60 ${focusRing} ${
                safePage === entry
                  ? "bg-primary text-white shadow-2xs"
                  : "border border-border bg-surface text-body hover:border-border-strong"
              }`}
            >
              {entry}
            </button>
          ),
        )}

        <button
          type="button"
          aria-label="Next page"
          disabled={disabled || safePage >= totalPages}
          onClick={() => onPageChange(Math.min(totalPages, safePage + 1))}
          className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-surface text-body transition-colors hover:border-border-strong disabled:cursor-not-allowed disabled:opacity-45 ${focusRing}`}
        >
          <ChevronRight className="h-4 w-4" aria-hidden="true" />
        </button>
      </nav>
    </div>
  );
}
