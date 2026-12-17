"use client";

import {
  FormEvent,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  BarChart3,
  CalendarClock,
  CalendarRange,
  CheckCircle2,
  Clock,
  Download,
  Eye,
  FileText,
  GitCompareArrows,
  Layers,
  LayoutGrid,
  LayoutList,
  Plus,
  RefreshCcw,
  Search,
  ShieldAlert,
  Trash2,
  X,
} from "lucide-react";

import {
  API_BASE_URL,
  createReportSchedule,
  deleteReportsBulk,
  deleteReportSchedule,
  generateReport,
  getActiveCompany,
  getReportHistory,
  getReportRecipients,
  getReportSchedules,
  getReportSummary,
  ReportBatchHistoryItem,
  ReportSchedule,
  ReportSchedulePayload,
  ReportTemplate,
  saveReportRecipients,
  updateReportSchedule,
} from "@/lib/api";
import { focusRing, inputClasses, primaryButton, secondaryButton } from "@/components/ui/button-styles";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { PaginationFooter } from "@/components/ui/pagination-footer";
import { toast } from "@/components/ui/toast";
import { PageAmbient } from "@/components/page-ambient";
import { CosmicPageHero } from "@/components/cosmic-page-hero";
import { useAutoRefresh } from "@/lib/use-auto-refresh";
import { GenerateReportModal } from "@/components/reports/generate-report-modal";
import { ReportDetailModal } from "@/components/reports/report-detail-modal";
import { ReportSchedulesPanel } from "@/components/reports/report-schedules-panel";
import {
  ReportComparisonPanel,
  type ReportComparisonState,
} from "@/components/reports/report-comparison-panel";
import {
  describeBatch,
  FORMAT_LABELS,
  formatCompactDateTime,
  formatShortDate,
  formatStatusLabel,
  getBatchScopeKey,
  getFormatIcon,
  getStatusDotClass,
  getStatusPillClass,
  type ReportScopeKey,
  type ReportTypeOption,
  type SortOption,
  type StatusFilter,
  type TimeModeOption,
} from "@/components/reports/report-utils";

type WorkspaceTab = "archive" | "schedules" | "compare";
type ViewMode = "table" | "grid";

export function ReportsPageClient() {
  const [companyId, setCompanyId] = useState<number | null>(null);
  const [companyName, setCompanyName] = useState("");

  // Workspace state
  const [workspaceTab, setWorkspaceTab] = useState<WorkspaceTab>("archive");
  const [viewMode, setViewMode] = useState<ViewMode>("table");
  const [generateOpen, setGenerateOpen] = useState(false);
  const [detailBatch, setDetailBatch] = useState<ReportBatchHistoryItem | null>(null);

  // Generation form state
  const [reportType, setReportType] = useState<ReportTypeOption>("daily");
  const [reportTemplate, setReportTemplate] = useState<ReportTemplate>("detailed");
  const [timeMode, setTimeMode] = useState<TimeModeOption>("media");
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState("");
  const [generateSuccess, setGenerateSuccess] = useState("");

  // History & filter state
  const [history, setHistory] = useState<ReportBatchHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [scopeTab, setScopeTab] = useState<ReportScopeKey>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [sortBy, setSortBy] = useState<SortOption>("newest");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState<number>(10);

  // Selection & deletion state
  const [deleteSelection, setDeleteSelection] = useState<string[]>([]);
  const [pendingBatch, setPendingBatch] = useState<ReportBatchHistoryItem | null>(null);
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false);
  const [bulkDeleting, setBulkDeleting] = useState(false);
  const selectAllRef = useRef<HTMLInputElement>(null);

  // Schedules & delivery state
  const [reportSchedules, setReportSchedules] = useState<ReportSchedule[]>([]);
  const [scheduleDraft, setScheduleDraft] = useState<ReportSchedulePayload>({
    name: "",
    report_type: "daily",
    time_mode: "media",
    report_scope: "standard",
    business_impact_category: null,
    report_template: "detailed",
    formats: ["pdf", "xlsx", "csv"],
    run_time_utc: "09:00",
    day_of_week: 1,
    day_of_month: 1,
    custom_period_days: 7,
    is_active: true,
  });
  const [creatingSchedule, setCreatingSchedule] = useState(false);
  const [showScheduleForm, setShowScheduleForm] = useState(false);
  const [savingScheduleId, setSavingScheduleId] = useState<number | null>(null);
  const [deletingScheduleId, setDeletingScheduleId] = useState<number | null>(null);
  const [recipients, setRecipients] = useState<string[]>([]);
  const [deliveryConfigured, setDeliveryConfigured] = useState(false);
  const [recipientsLoading, setRecipientsLoading] = useState(false);
  const [savingRecipients, setSavingRecipients] = useState(false);

  // Period comparison state
  const [selectedCompareIds, setSelectedCompareIds] = useState<string[]>([]);
  const [comparison, setComparison] = useState<ReportComparisonState | null>(null);
  const [comparing, setComparing] = useState(false);
  const [comparisonError, setComparisonError] = useState("");

  const loadReports = useCallback(async (resolvedCompanyId: number) => {
    const reports = await getReportHistory(resolvedCompanyId, 200);
    setHistory(reports.items);
    setDeleteSelection((current) =>
      current.filter((batchId) => reports.items.some((item) => item.batch_id === batchId)),
    );
    setSelectedCompareIds((current) =>
      current.filter((batchId) => reports.items.some((item) => item.batch_id === batchId)),
    );
  }, []);

  const loadSchedules = useCallback(async (resolvedCompanyId: number) => {
    const response = await getReportSchedules(resolvedCompanyId);
    setReportSchedules(response.items);
  }, []);

  const loadRecipients = useCallback(async (resolvedCompanyId: number) => {
    setRecipientsLoading(true);
    try {
      const response = await getReportRecipients(resolvedCompanyId);
      setRecipients(response.emails);
      setDeliveryConfigured(response.delivery_configured);
    } catch {
      // Keep UI functional even if delivery settings fail to load.
    } finally {
      setRecipientsLoading(false);
    }
  }, []);

  const autoRefreshHistory = useCallback(async () => {
    if (companyId === null || generateOpen || bulkDeleteOpen || pendingBatch !== null) return;
    try {
      await loadReports(companyId);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to refresh report history.");
    }
  }, [companyId, generateOpen, bulkDeleteOpen, pendingBatch, loadReports]);

  useAutoRefresh(autoRefreshHistory, { enabled: companyId !== null, intervalMs: 60_000 });

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void (async () => {
        try {
          const company = await getActiveCompany();
          setCompanyId(company.id);
          setCompanyName(company.name);
          await Promise.all([
            loadReports(company.id),
            loadSchedules(company.id).catch((cause) =>
              setError(cause instanceof Error ? cause.message : "Unable to load schedules."),
            ),
            loadRecipients(company.id),
          ]);
        } catch (cause) {
          setError(cause instanceof Error ? cause.message : "Unable to load reports.");
        } finally {
          setLoading(false);
        }
      })();
    }, 0);
    return () => {
      window.clearTimeout(timer);
    };
  }, [loadReports, loadSchedules, loadRecipients]);

  // Pre-compute scope counts and described items
  const describedBatches = useMemo(() => {
    return history.map((batch) => ({
      batch,
      meta: describeBatch(batch),
    }));
  }, [history]);

  const scopeCounts = useMemo(() => {
    const counts: Record<ReportScopeKey, number> = {
      all: history.length,
      standard: 0,
      analytics: 0,
      search: 0,
      intelligence: 0,
      impact: 0,
    };
    for (const { meta } of describedBatches) {
      counts[meta.scopeKey] += 1;
    }
    return counts;
  }, [describedBatches, history.length]);

  const filteredBatches = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    const filtered = describedBatches.filter(({ batch, meta }) => {
      if (scopeTab !== "all" && meta.scopeKey !== scopeTab) return false;
      if (statusFilter !== "all") {
        const normalized = formatStatusLabel(batch.status).toLowerCase();
        if (statusFilter === "processing") {
          if (normalized !== "processing" && normalized !== "pending") return false;
        } else if (normalized !== statusFilter) {
          return false;
        }
      }
      if (query && !meta.searchCorpus.includes(query)) return false;
      return true;
    });

    const sorted = [...filtered];
    sorted.sort((left, right) => {
      if (sortBy === "oldest") {
        const lt = new Date(left.batch.generated_at ?? left.batch.period_end).getTime();
        const rt = new Date(right.batch.generated_at ?? right.batch.period_end).getTime();
        return lt - rt;
      }
      if (sortBy === "period_newest") {
        return new Date(right.batch.period_start).getTime() - new Date(left.batch.period_start).getTime();
      }
      const lt = new Date(left.batch.generated_at ?? left.batch.period_end).getTime();
      const rt = new Date(right.batch.generated_at ?? right.batch.period_end).getTime();
      return rt - lt;
    });
    return sorted;
  }, [describedBatches, scopeTab, statusFilter, searchQuery, sortBy]);

  const totalPages = Math.max(1, Math.ceil(filteredBatches.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const paginatedBatches = useMemo(() => {
    const start = (safePage - 1) * pageSize;
    return filteredBatches.slice(start, start + pageSize);
  }, [filteredBatches, safePage, pageSize]);

  const pageBatchIds = useMemo(
    () => paginatedBatches.map(({ batch }) => batch.batch_id),
    [paginatedBatches],
  );
  const pageSelectedCount = pageBatchIds.filter((id) => deleteSelection.includes(id)).length;
  const allPageSelected = pageBatchIds.length > 0 && pageSelectedCount === pageBatchIds.length;
  const somePageSelected = pageSelectedCount > 0 && !allPageSelected;

  useEffect(() => {
    if (selectAllRef.current) {
      selectAllRef.current.indeterminate = somePageSelected;
    }
  }, [somePageSelected]);

  const comparableBatches = useMemo(
    () =>
      history.filter(
        (batch) => getBatchScopeKey(batch) === "standard" && batch.status === "success",
      ),
    [history],
  );

  // Selected items that can be compared directly from bulk selection
  const selectedComparableIds = useMemo(() => {
    if (deleteSelection.length !== 2) return [];
    const comparableSet = new Set(comparableBatches.map((item) => item.batch_id));
    return deleteSelection.every((id) => comparableSet.has(id)) ? deleteSelection : [];
  }, [deleteSelection, comparableBatches]);

  const activeSchedulesCount = useMemo(
    () => reportSchedules.filter((item) => item.is_active).length,
    [reportSchedules],
  );

  async function refreshAll() {
    if (companyId === null) return;
    setError("");
    setRefreshing(true);
    try {
      await Promise.all([loadReports(companyId), loadSchedules(companyId)]);
      toast.success("Report archive refreshed.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to refresh reports.");
    } finally {
      setRefreshing(false);
    }
  }

  async function compareSelectedBatches(nextIds: string[]) {
    setSelectedCompareIds(nextIds);
    setComparison(null);
    setComparisonError("");
    if (nextIds.length !== 2) return;

    const selected = history
      .filter((batch) => nextIds.includes(batch.batch_id))
      .sort(
        (left, right) =>
          new Date(left.period_start).getTime() - new Date(right.period_start).getTime(),
      );
    if (selected.length !== 2) return;

    setComparing(true);
    try {
      const [previous, current] = await Promise.all(
        selected.map((batch) =>
          getReportSummary({
            company_id: batch.company_id,
            start_date: batch.period_start,
            end_date: batch.period_end,
          }),
        ),
      );
      setComparison({
        previousBatch: selected[0],
        currentBatch: selected[1],
        previous,
        current,
      });
    } catch (cause) {
      setComparisonError(
        cause instanceof Error ? cause.message : "Unable to compare these report periods.",
      );
    } finally {
      setComparing(false);
    }
  }

  function handleQuickCompareBatch(batch: ReportBatchHistoryItem) {
    if (selectedCompareIds.includes(batch.batch_id)) {
      const next = selectedCompareIds.filter((id) => id !== batch.batch_id);
      void compareSelectedBatches(next);
      return;
    }

    if (selectedCompareIds.length >= 2) {
      void compareSelectedBatches([batch.batch_id]);
      toast.info("First comparison period selected. Pick one more Standard report.");
      return;
    }

    const next = [...selectedCompareIds, batch.batch_id];
    void compareSelectedBatches(next);
    if (next.length === 2) {
      setWorkspaceTab("compare");
    } else {
      toast.info("1 of 2 periods selected. Pick one more Standard report to compare.");
    }
  }

  async function submitGenerateReport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (companyId === null) return;

    setGenerateError("");
    setGenerateSuccess("");

    const payload: {
      company_id: number;
      report_type: ReportTypeOption;
      time_mode: TimeModeOption;
      report_scope: "standard";
      report_template: ReportTemplate;
      include_details: boolean;
      start_date?: string;
      end_date?: string;
    } = {
      company_id: companyId,
      report_type: reportType,
      time_mode: timeMode,
      report_scope: "standard",
      report_template: reportTemplate,
      include_details: reportTemplate === "detailed",
    };

    if (reportType === "custom") {
      if (!customStart || !customEnd) {
        setGenerateError("Choose both a custom start and end date.");
        return;
      }
      const start = new Date(customStart);
      const end = new Date(customEnd);
      if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
        setGenerateError("Choose a valid custom date range.");
        return;
      }
      if (start >= end) {
        setGenerateError("Custom start must be earlier than the end.");
        return;
      }
      payload.start_date = start.toISOString();
      payload.end_date = end.toISOString();
    }

    setGenerating(true);
    try {
      const result = await generateReport(payload);
      await loadReports(companyId);

      if (result.error || result.status === "failed") {
        const errText = result.error ?? "Report generation failed.";
        setGenerateError(errText);
        toast.error(errText);
      } else {
        const message =
          result.status === "success"
            ? "Report generated. Available formats are listed in the Report Archive."
            : "Report processing. Check the Report Archive for available formats.";
        setGenerateSuccess(message);
        toast.success(message);
        setScopeTab("all");
        setPage(1);
        setWorkspaceTab("archive");
        setGenerateOpen(false);
      }
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Unable to generate report.";
      setGenerateError(message);
      toast.error(message);
      try {
        await loadReports(companyId);
      } catch {
        // Keep the original error message.
      }
    } finally {
      setGenerating(false);
    }
  }

  async function createSchedule(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (companyId === null) return;
    setError("");
    setCreatingSchedule(true);
    try {
      const created = await createReportSchedule(companyId, {
        ...scheduleDraft,
        name: scheduleDraft.name.trim(),
        business_impact_category:
          scheduleDraft.report_scope === "business_impact"
            ? scheduleDraft.business_impact_category
            : null,
      });
      setReportSchedules((current) => [created, ...current]);
      setScheduleDraft((current) => ({ ...current, name: "" }));
      setShowScheduleForm(false);
      toast.success("Report schedule created.");
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Unable to create report schedule.";
      setError(message);
      toast.error(message);
    } finally {
      setCreatingSchedule(false);
    }
  }

  async function toggleSchedule(schedule: ReportSchedule) {
    setSavingScheduleId(schedule.id);
    setError("");
    const payload: ReportSchedulePayload = {
      name: schedule.name,
      report_type: schedule.report_type,
      time_mode: schedule.time_mode,
      report_scope: schedule.report_scope,
      business_impact_category: schedule.business_impact_category,
      report_template: schedule.report_template,
      formats: schedule.formats,
      run_time_utc: schedule.run_time_utc,
      day_of_week: schedule.day_of_week,
      day_of_month: schedule.day_of_month,
      custom_period_days: schedule.custom_period_days,
      is_active: !schedule.is_active,
    };
    try {
      const saved = await updateReportSchedule(schedule.id, payload);
      setReportSchedules((current) => current.map((item) => (item.id === saved.id ? saved : item)));
      toast.success(`Schedule ${saved.is_active ? "activated" : "paused"}.`);
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Unable to update report schedule.";
      setError(message);
      toast.error(message);
    } finally {
      setSavingScheduleId(null);
    }
  }

  async function removeSchedule(schedule: ReportSchedule) {
    setDeletingScheduleId(schedule.id);
    setError("");
    try {
      await deleteReportSchedule(schedule.id);
      setReportSchedules((current) => current.filter((item) => item.id !== schedule.id));
      toast.success("Schedule deleted.");
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Unable to delete report schedule.";
      setError(message);
      toast.error(message);
    } finally {
      setDeletingScheduleId(null);
    }
  }

  async function handleSaveRecipients(emails: string[]) {
    if (companyId === null) return;
    setSavingRecipients(true);
    try {
      const saved = await saveReportRecipients(companyId, emails);
      setRecipients(saved.emails);
      setDeliveryConfigured(saved.delivery_configured);
      toast.success("Distribution list updated.");
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Unable to save recipients.";
      toast.error(message);
    } finally {
      setSavingRecipients(false);
    }
  }

  async function confirmRemoveBatch() {
    if (!pendingBatch || companyId === null) return;
    const batch = pendingBatch;
    setPendingBatch(null);
    setError("");

    const reportIds = Object.values(batch.formats).map((item) => item.id);
    try {
      if (reportIds.length > 0) {
        await deleteReportsBulk(companyId, reportIds);
      }
      setHistory((current) => current.filter((record) => record.batch_id !== batch.batch_id));
      setDeleteSelection((current) => current.filter((batchId) => batchId !== batch.batch_id));
      setSelectedCompareIds((current) => current.filter((batchId) => batchId !== batch.batch_id));
      if (
        comparison &&
        (comparison.previousBatch.batch_id === batch.batch_id ||
          comparison.currentBatch.batch_id === batch.batch_id)
      ) {
        setComparison(null);
      }
      toast.success("Report batch deleted.");
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Unable to delete report batch.";
      setError(message);
      toast.error(message);
    }
  }

  async function confirmBulkDelete() {
    if (companyId === null || bulkDeleting || deleteSelection.length === 0) return;
    setBulkDeleting(true);
    setError("");
    const selected = history.filter((batch) => deleteSelection.includes(batch.batch_id));
    const deletedBatchIds = new Set(selected.map((batch) => batch.batch_id));
    const reportIds = selected.flatMap((batch) =>
      Object.values(batch.formats).map((item) => item.id),
    );
    try {
      await deleteReportsBulk(companyId, reportIds);
      setHistory((current) => current.filter((batch) => !deletedBatchIds.has(batch.batch_id)));
      setDeleteSelection((current) => current.filter((batchId) => !deletedBatchIds.has(batchId)));
      setSelectedCompareIds((current) =>
        current.filter((batchId) => !deletedBatchIds.has(batchId)),
      );
      if (
        comparison &&
        (deletedBatchIds.has(comparison.previousBatch.batch_id) ||
          deletedBatchIds.has(comparison.currentBatch.batch_id))
      ) {
        setComparison(null);
      }
      setBulkDeleteOpen(false);
      toast.success(
        `Deleted ${selected.length} selected report ${selected.length === 1 ? "batch" : "batches"}.`,
      );
    } catch (cause) {
      setBulkDeleteOpen(false);
      const message =
        cause instanceof Error ? cause.message : "Unable to delete selected reports.";
      setError(message);
      toast.error(message);
    } finally {
      setBulkDeleting(false);
    }
  }

  const toggleBatchSelection = (batchId: string) => {
    setDeleteSelection((current) =>
      current.includes(batchId)
        ? current.filter((id) => id !== batchId)
        : [...current, batchId],
    );
  };

  const toggleSelectAllOnPage = (checked: boolean) => {
    setDeleteSelection((current) =>
      checked
        ? Array.from(new Set([...current, ...pageBatchIds]))
        : current.filter((id) => !pageBatchIds.includes(id)),
    );
  };

  const SCOPE_TABS: Array<{
    id: ReportScopeKey;
    label: string;
    count: number;
    Icon: typeof FileText;
  }> = [
    { id: "all", label: "All Reports", count: scopeCounts.all, Icon: FileText },
    { id: "standard", label: "Standard", count: scopeCounts.standard, Icon: FileText },
    { id: "analytics", label: "Analytics Snapshots", count: scopeCounts.analytics, Icon: BarChart3 },
    { id: "search", label: "Search Reports", count: scopeCounts.search, Icon: Search },
    { id: "intelligence", label: "Intelligence Exports", count: scopeCounts.intelligence, Icon: Layers },
    { id: "impact", label: "Business Impact", count: scopeCounts.impact, Icon: ShieldAlert },
  ];

  const hasActiveArchiveFilters =
    scopeTab !== "all" || statusFilter !== "all" || searchQuery.trim().length > 0;

  return (
    <div className="relative min-h-[calc(100vh-74px)] overflow-x-clip bg-canvas px-4 pt-6 pb-10 sm:px-6 lg:px-8">
      <PageAmbient kind="reports" />
      <div className="relative z-10 mx-auto w-full max-w-[1400px]">
        <CosmicPageHero
          variant="reports"
          eyebrow="REPORT CENTER"
          imageSrc="/reports-hero.png"
          title={companyName ? `${companyName} Reports` : "Report Center"}
          description="Central archive for executive briefings, analytics snapshots, search exports, intelligence feeds, and business-impact reports."
        />

        {/* Primary Workspace Switcher + Global Actions (relocated cleanly below hero) */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
          <div
            role="tablist"
            aria-label="Report module sections"
            className="inline-flex flex-wrap gap-1 rounded-xl border border-border bg-surface p-1 shadow-xs"
          >
            {(
              [
                {
                  id: "archive",
                  label: "Report Archive",
                  badge: history.length,
                  Icon: FileText,
                },
                {
                  id: "schedules",
                  label: "Automated Schedules",
                  badge: reportSchedules.length,
                  Icon: CalendarClock,
                },
                {
                  id: "compare",
                  label: "Compare Periods",
                  badge: selectedCompareIds.length === 2 ? "Ready" : undefined,
                  Icon: GitCompareArrows,
                },
              ] as const
            ).map((tab) => {
              const active = workspaceTab === tab.id;
              const Icon = tab.Icon;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setWorkspaceTab(tab.id)}
                  className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-semibold transition-colors ${focusRing} ${
                    active
                      ? "bg-primary text-white shadow-xs"
                      : "text-muted hover:bg-surface-raised hover:text-text"
                  }`}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  <span>{tab.label}</span>
                  {tab.badge !== undefined && (
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                        active ? "bg-white/20 text-white" : "bg-surface-raised text-muted"
                      }`}
                    >
                      {tab.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => setWorkspaceTab("schedules")}
              className={`inline-flex min-h-10 items-center gap-2 rounded-lg border border-border bg-surface px-3.5 py-2 text-xs font-semibold text-text-body shadow-2xs transition-colors hover:border-primary-border hover:text-text ${focusRing}`}
            >
              <CalendarClock className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
              <span>
                {history.length} Stored {history.length === 1 ? "Batch" : "Batches"} · {activeSchedulesCount} Active {activeSchedulesCount === 1 ? "Schedule" : "Schedules"}
              </span>
            </button>
            <button
              type="button"
              onClick={() => void refreshAll()}
              disabled={loading || companyId === null || refreshing}
              className={`${secondaryButton} min-h-10 px-3.5 text-xs`}
            >
              <RefreshCcw
                className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              {refreshing ? "Refreshing..." : "Refresh"}
            </button>
            <button
              type="button"
              onClick={() => {
                setGenerateError("");
                setGenerateSuccess("");
                setGenerateOpen(true);
              }}
              className={`${primaryButton} min-h-10 px-4 text-xs`}
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Generate Report
            </button>
          </div>
        </div>

        {/* Global Error Banner */}
        {error && (
          <div role="alert" className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-critical-border bg-critical-bg px-4 py-3 text-sm text-critical">
            <span>{error}</span>
            <button
              type="button"
              onClick={() => void refreshAll()}
              className="rounded-lg border border-critical-border bg-white/80 px-3 py-1 text-xs font-semibold text-critical hover:bg-white"
            >
              Retry
            </button>
          </div>
        )}

        {/* Comparison Selection Status Pill when 1 batch is queued from archive */}
        {workspaceTab === "archive" && selectedCompareIds.length > 0 && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-primary-border bg-primary-soft/55 px-4 py-2.5 text-xs">
            <div className="flex items-center gap-2 text-text">
              <GitCompareArrows className="h-4 w-4 text-primary" aria-hidden="true" />
              <span>
                {selectedCompareIds.length === 1
                  ? "1 Standard report queued for period comparison. Pick one more Standard report to compare."
                  : "2 Standard reports selected for period comparison."}
              </span>
            </div>
            <div className="flex items-center gap-2">
              {selectedCompareIds.length === 2 && (
                <button
                  type="button"
                  onClick={() => setWorkspaceTab("compare")}
                  className="rounded-lg bg-primary px-3 py-1.5 font-semibold text-white hover:bg-primary-hover"
                >
                  Open Comparison
                </button>
              )}
              <button
                type="button"
                onClick={() => void compareSelectedBatches([])}
                className="rounded-lg border border-border bg-surface px-2.5 py-1.5 font-medium text-muted hover:text-text"
              >
                Clear
              </button>
            </div>
          </div>
        )}

        {/* WORKSPACE 1: REPORT ARCHIVE */}
        {workspaceTab === "archive" && (
          <section className="mt-4 rounded-2xl border border-border bg-surface shadow-[0_1px_2px_rgba(28,23,52,0.06)]">
            {/* Source Module Filter Strip */}
            <div className="border-b border-border px-4 pt-3.5 sm:px-5">
              <div
                role="tablist"
                aria-label="Filter reports by source module"
                className="flex gap-1.5 overflow-x-auto pb-3"
              >
                {SCOPE_TABS.map((tab) => {
                  const active = scopeTab === tab.id;
                  const Icon = tab.Icon;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      onClick={() => {
                        setScopeTab(tab.id);
                        setPage(1);
                      }}
                      className={`inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-lg border px-3 py-2 text-xs font-semibold transition-colors ${focusRing} ${
                        active
                          ? "border-primary-border bg-primary-soft text-primary shadow-2xs"
                          : "border-transparent bg-surface-raised text-muted hover:border-border hover:text-text"
                      }`}
                    >
                      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                      <span>{tab.label}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold tabular-nums ${
                          active ? "bg-surface text-primary" : "bg-surface text-muted"
                        }`}
                      >
                        {tab.count}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Search, Filter, Sort & View Controls */}
            <div className="flex flex-col gap-3 border-b border-border bg-surface-raised/60 px-4 py-3.5 sm:px-5 lg:flex-row lg:items-center lg:justify-between">
              <div className="relative flex-1 lg:max-w-md">
                <Search
                  className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-muted"
                  aria-hidden="true"
                />
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(event) => {
                    setSearchQuery(event.target.value);
                    setPage(1);
                  }}
                  placeholder="Search report title, query, category, template, or batch ID..."
                  aria-label="Search report archive"
                  className={`${inputClasses} pl-9 pr-8 py-2`}
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => {
                      setSearchQuery("");
                      setPage(1);
                    }}
                    aria-label="Clear search"
                    className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded p-0.5 text-muted hover:text-text"
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2.5">
                <select
                  aria-label="Filter by status"
                  value={statusFilter}
                  onChange={(event) => {
                    setStatusFilter(event.target.value as StatusFilter);
                    setPage(1);
                  }}
                  className="rounded-lg border border-border bg-surface px-3 py-2 text-xs font-medium text-text focus:border-primary focus:outline-none"
                >
                  <option value="all">All Statuses</option>
                  <option value="success">Success</option>
                  <option value="processing">Processing</option>
                  <option value="failed">Failed</option>
                </select>

                <select
                  aria-label="Sort reports"
                  value={sortBy}
                  onChange={(event) => {
                    setSortBy(event.target.value as SortOption);
                    setPage(1);
                  }}
                  className="rounded-lg border border-border bg-surface px-3 py-2 text-xs font-medium text-text focus:border-primary focus:outline-none"
                >
                  <option value="newest">Newest Generated</option>
                  <option value="oldest">Oldest Generated</option>
                  <option value="period_newest">Latest Coverage Period</option>
                </select>

                <div
                  role="group"
                  aria-label="View layout"
                  className="inline-flex rounded-lg border border-border bg-surface p-0.5"
                >
                  <button
                    type="button"
                    onClick={() => setViewMode("table")}
                    aria-pressed={viewMode === "table"}
                    aria-label="Table view"
                    title="Compact Table View"
                    className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                      viewMode === "table"
                        ? "bg-primary-soft text-primary"
                        : "text-muted hover:text-text"
                    }`}
                  >
                    <LayoutList className="h-3.5 w-3.5" aria-hidden="true" />
                    <span className="hidden sm:inline">Table</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setViewMode("grid")}
                    aria-pressed={viewMode === "grid"}
                    aria-label="Card grid view"
                    title="Card Grid View"
                    className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                      viewMode === "grid"
                        ? "bg-primary-soft text-primary"
                        : "text-muted hover:text-text"
                    }`}
                  >
                    <LayoutGrid className="h-3.5 w-3.5" aria-hidden="true" />
                    <span className="hidden sm:inline">Cards</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Contextual Bulk Action Bar */}
            {(deleteSelection.length > 0 || viewMode === "grid") && paginatedBatches.length > 0 && (
              <div
                className={`flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-2.5 sm:px-5 ${
                  deleteSelection.length > 0 ? "bg-critical-bg/25" : "bg-surface-raised/35"
                }`}
              >
                <div className="flex flex-wrap items-center gap-3">
                  {viewMode === "grid" && (
                    <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-text">
                      <input
                        ref={selectAllRef}
                        type="checkbox"
                        checked={allPageSelected}
                        onChange={(event) => toggleSelectAllOnPage(event.target.checked)}
                        aria-label="Select all reports on current page"
                        className="h-4 w-4 accent-[var(--color-primary)]"
                      />
                      <span>Select page ({paginatedBatches.length})</span>
                    </label>
                  )}
                  {deleteSelection.length > 0 && (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-primary-soft px-2.5 py-1 text-xs font-semibold text-primary">
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      {deleteSelection.length} selected
                    </span>
                  )}
                </div>

                {deleteSelection.length > 0 && (
                  <div className="flex flex-wrap items-center gap-2">
                    {selectedComparableIds.length === 2 && (
                      <button
                        type="button"
                        onClick={() => {
                          void compareSelectedBatches(selectedComparableIds);
                          setWorkspaceTab("compare");
                        }}
                        className="inline-flex min-h-8 items-center gap-1.5 rounded-lg border border-primary-border bg-primary-soft px-3 text-xs font-semibold text-primary transition-colors hover:bg-primary hover:text-white"
                      >
                        <GitCompareArrows className="h-3.5 w-3.5" aria-hidden="true" />
                        Compare Selected (2)
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => setDeleteSelection([])}
                      className="inline-flex min-h-8 items-center rounded-lg border border-border bg-surface px-3 text-xs font-medium text-body hover:border-border-strong"
                    >
                      Clear
                    </button>
                    <button
                      type="button"
                      onClick={() => setBulkDeleteOpen(true)}
                      disabled={bulkDeleting}
                      className="inline-flex min-h-8 items-center gap-1.5 rounded-lg bg-critical px-3 text-xs font-semibold text-white transition-colors hover:bg-critical/90 disabled:opacity-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      {bulkDeleting ? "Deleting..." : `Delete Selected (${deleteSelection.length})`}
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* Archive Body */}
            {loading ? (
              <div className="space-y-3 p-5">
                {Array.from({ length: 6 }).map((_, index) => (
                  <div key={index} className="h-14 animate-pulse rounded-xl bg-surface-raised" />
                ))}
              </div>
            ) : filteredBatches.length === 0 ? (
              <div className="px-6 py-14 text-center">
                <FileText className="mx-auto mb-3 h-8 w-8 text-muted" aria-hidden="true" />
                <p className="text-base font-semibold text-text">
                  {history.length === 0
                    ? "No reports generated yet"
                    : "No reports match your current filters"}
                </p>
                <p className="mx-auto mt-1.5 max-w-md text-xs leading-relaxed text-muted">
                  {history.length === 0
                    ? "Generate an executive briefing here, or export intelligence feeds, analytics snapshots, and search reports from other modules."
                    : "Try adjusting your search query, status filter, or module scope tab."}
                </p>
                <div className="mt-5 flex flex-wrap justify-center gap-2.5">
                  {hasActiveArchiveFilters && (
                    <button
                      type="button"
                      onClick={() => {
                        setScopeTab("all");
                        setStatusFilter("all");
                        setSearchQuery("");
                        setPage(1);
                      }}
                      className={secondaryButton}
                    >
                      Reset Filters
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => setGenerateOpen(true)}
                    className={primaryButton}
                  >
                    <Plus className="h-4 w-4" aria-hidden="true" />
                    Generate Report
                  </button>
                </div>
              </div>
            ) : viewMode === "table" ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-border bg-surface-raised/80 text-[11px] font-semibold uppercase tracking-[0.08em] text-muted">
                    <tr>
                      <th className="w-10 py-3 pl-4 pr-2 sm:pl-5">
                        <input
                          ref={selectAllRef}
                          type="checkbox"
                          checked={allPageSelected}
                          onChange={(event) => toggleSelectAllOnPage(event.target.checked)}
                          aria-label="Select all reports on current page"
                          className="h-4 w-4 accent-[var(--color-primary)]"
                        />
                      </th>
                      <th className="py-3 pr-3">Report & Source</th>
                      <th className="hidden py-3 pr-3 md:table-cell">Coverage Period</th>
                      <th className="hidden py-3 pr-3 xl:table-cell">Generated</th>
                      <th className="py-3 pr-3">Status</th>
                      <th className="py-3 pr-3">Downloads</th>
                      <th className="py-3 pl-2 pr-4 text-right sm:pr-5">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {paginatedBatches.map(({ batch, meta }) => {
                      const Icon = meta.Icon;
                      const isSelected = deleteSelection.includes(batch.batch_id);
                      const inCompare = selectedCompareIds.includes(batch.batch_id);

                      return (
                        <tr
                          key={batch.batch_id}
                          className={`group transition-colors ${
                            isSelected
                              ? "bg-primary-soft/35"
                              : "hover:bg-surface-raised/80"
                          }`}
                        >
                          <td className="py-3.5 pl-4 pr-2 align-top sm:pl-5">
                            <input
                              type="checkbox"
                              checked={isSelected}
                              onChange={() => toggleBatchSelection(batch.batch_id)}
                              aria-label={`Select ${meta.title}`}
                              className="mt-1 h-4 w-4 accent-[var(--color-primary)]"
                            />
                          </td>

                          {/* Report & Source */}
                          <td className="py-3.5 pr-4 align-top">
                            <div className="flex items-start gap-3">
                              <div
                                className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border ${meta.accentClass}`}
                              >
                                <Icon className="h-4 w-4" aria-hidden="true" />
                              </div>
                              <div className="min-w-0">
                                <div className="flex flex-wrap items-center gap-2">
                                  <button
                                    type="button"
                                    onClick={() => setDetailBatch(batch)}
                                    className={`text-left text-sm font-bold text-text hover:text-primary hover:underline ${focusRing}`}
                                  >
                                    {meta.title}
                                  </button>
                                  <span
                                    className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-semibold ${meta.badgeClass}`}
                                  >
                                    {meta.scopeLabel}
                                  </span>
                                </div>
                                <div className="mt-1 flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-xs text-muted">
                                  <span>{meta.detailLine}</span>
                                  <span>·</span>
                                  <code className="font-mono text-[11px] text-muted">
                                    #{batch.batch_id.slice(0, 8)}
                                  </code>
                                  <span className="xl:hidden">
                                    · {formatCompactDateTime(batch.generated_at)}
                                  </span>
                                </div>
                                <div className="mt-1 text-[11px] text-muted md:hidden">
                                  {formatShortDate(batch.period_start)} → {formatShortDate(batch.period_end)}
                                </div>
                                {batch.error && (
                                  <p className="mt-1 text-xs font-medium text-critical">{batch.error}</p>
                                )}
                              </div>
                            </div>
                          </td>

                          {/* Coverage Period */}
                          <td className="hidden py-3.5 pr-3 align-top text-xs text-body md:table-cell">
                            <p className="font-medium text-text whitespace-nowrap">
                              {formatCompactDateTime(batch.period_start)}
                            </p>
                            <p className="mt-0.5 text-muted whitespace-nowrap">
                              → {formatCompactDateTime(batch.period_end)}
                            </p>
                          </td>

                          {/* Generated */}
                          <td className="hidden py-3.5 pr-3 align-top text-xs text-muted whitespace-nowrap xl:table-cell">
                            {formatCompactDateTime(batch.generated_at)}
                          </td>

                          {/* Status */}
                          <td className="py-3.5 pr-3 align-top">
                            <span
                              className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-1 text-[11px] font-semibold ${getStatusPillClass(batch.status)}`}
                            >
                              <span
                                className={`h-1.5 w-1.5 rounded-full ${getStatusDotClass(batch.status)}`}
                                aria-hidden="true"
                              />
                              {formatStatusLabel(batch.status)}
                            </span>
                          </td>

                          {/* Downloads */}
                          <td className="py-3.5 pr-3 align-top">
                            <div className="flex flex-wrap items-center gap-1.5 xl:flex-nowrap">
                              {meta.visibleFormats.map((formatKey) => {
                                const item = batch.formats[formatKey];
                                if (!item) return null;
                                const isReady =
                                  item.status === "success" &&
                                  Boolean(item.filename) &&
                                  Boolean(item.content_type);
                                const label = FORMAT_LABELS[formatKey] ?? formatKey.toUpperCase();
                                const FormatIcon = getFormatIcon(formatKey);

                                if (isReady) {
                                  return (
                                    <a
                                      key={formatKey}
                                      data-report-format={formatKey}
                                      href={`${API_BASE_URL}/reports/${item.id}/download`}
                                      aria-label={`Download ${label} for ${meta.title}`}
                                      className={`inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-border bg-surface px-2 py-1 text-[11px] font-semibold text-body transition-colors hover:border-primary-border hover:bg-primary-soft/60 hover:text-primary ${focusRing}`}
                                    >
                                      <Download className="h-3 w-3 shrink-0" aria-hidden="true" />
                                      {label}
                                    </a>
                                  );
                                }

                                return (
                                  <span
                                    key={formatKey}
                                    aria-label={`${label} unavailable`}
                                    className="inline-flex cursor-not-allowed items-center gap-1 whitespace-nowrap rounded-lg border border-border bg-surface-raised px-2 py-1 text-[11px] font-medium text-muted opacity-60"
                                  >
                                    <FormatIcon className="h-3 w-3 shrink-0" aria-hidden="true" />
                                    {label}
                                  </span>
                                );
                              })}
                            </div>
                          </td>

                          {/* Row Actions */}
                          <td className="py-3.5 pl-2 pr-4 align-top text-right sm:pr-5">
                            <div className="inline-flex items-center justify-end gap-1.5">
                              <button
                                type="button"
                                onClick={() => setDetailBatch(batch)}
                                title="Inspect report details"
                                aria-label={`Inspect details for ${meta.title}`}
                                className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-surface text-muted transition-colors hover:border-primary-border hover:text-primary ${focusRing}`}
                              >
                                <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                              </button>

                              {meta.canCompare && (
                                <button
                                  type="button"
                                  onClick={() => handleQuickCompareBatch(batch)}
                                  title={inCompare ? "Remove from comparison" : "Compare period"}
                                  aria-label={
                                    inCompare
                                      ? `Remove ${meta.title} from period comparison`
                                      : `Add ${meta.title} to period comparison`
                                  }
                                  aria-pressed={inCompare}
                                  className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border transition-colors ${focusRing} ${
                                    inCompare
                                      ? "border-primary bg-primary text-white"
                                      : "border-border bg-surface text-muted hover:border-primary-border hover:text-primary"
                                  }`}
                                >
                                  <GitCompareArrows className="h-3.5 w-3.5" aria-hidden="true" />
                                </button>
                              )}

                              <button
                                type="button"
                                onClick={() => setPendingBatch(batch)}
                                title="Delete batch"
                                aria-label={`Delete ${meta.title}`}
                                className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-surface text-muted transition-colors hover:border-critical-border hover:bg-critical-bg hover:text-critical ${focusRing}`}
                              >
                                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              /* Clean Card Grid View */
              <div className="grid gap-4 p-4 sm:p-5 lg:grid-cols-2">
                {paginatedBatches.map(({ batch, meta }) => {
                  const Icon = meta.Icon;
                  const isSelected = deleteSelection.includes(batch.batch_id);
                  const inCompare = selectedCompareIds.includes(batch.batch_id);

                  return (
                    <article
                      key={batch.batch_id}
                      className={`flex flex-col justify-between rounded-xl border p-4 transition-all ${
                        isSelected
                          ? "border-primary bg-primary-soft/25 ring-2 ring-primary/15"
                          : "border-border bg-surface-raised/60 hover:border-border-strong hover:bg-surface hover:shadow-sm"
                      }`}
                    >
                      <div>
                        {/* Card top meta row (badges & selection separated from title!) */}
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <span
                              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${meta.badgeClass}`}
                            >
                              <Icon className="h-3 w-3" aria-hidden="true" />
                              {meta.scopeLabel}
                            </span>
                            <span
                              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getStatusPillClass(batch.status)}`}
                            >
                              <span
                                className={`h-1.5 w-1.5 rounded-full ${getStatusDotClass(batch.status)}`}
                                aria-hidden="true"
                              />
                              {formatStatusLabel(batch.status)}
                            </span>
                          </div>

                          <div className="flex items-center gap-2">
                            {meta.canCompare && (
                              <button
                                type="button"
                                onClick={() => handleQuickCompareBatch(batch)}
                                aria-pressed={inCompare}
                                className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[11px] font-semibold transition-colors ${focusRing} ${
                                  inCompare
                                    ? "border-primary bg-primary text-white"
                                    : "border-border bg-surface text-muted hover:border-primary-border hover:text-primary"
                                }`}
                              >
                                <GitCompareArrows className="h-3 w-3" aria-hidden="true" />
                                {inCompare ? "Queued" : "Compare"}
                              </button>
                            )}
                            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-border bg-surface px-2 py-1 text-[11px] font-medium text-muted hover:text-text">
                              <input
                                type="checkbox"
                                checked={isSelected}
                                onChange={() => toggleBatchSelection(batch.batch_id)}
                                aria-label={`Select ${meta.title}`}
                                className="h-3.5 w-3.5 accent-[var(--color-primary)]"
                              />
                              Select
                            </label>
                          </div>
                        </div>

                        {/* Full readable title */}
                        <button
                          type="button"
                          onClick={() => setDetailBatch(batch)}
                          className={`mt-3 block text-left text-[15px] font-bold leading-snug text-text hover:text-primary hover:underline ${focusRing}`}
                        >
                          {meta.title}
                        </button>

                        {/* Clean details grid */}
                        <div className="mt-2.5 grid gap-1.5 text-xs text-muted sm:grid-cols-2">
                          <p className="flex items-center gap-1.5">
                            <CalendarRange className="h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
                            <span>
                              {formatShortDate(batch.period_start)} → {formatShortDate(batch.period_end)}
                            </span>
                          </p>
                          <p className="flex items-center gap-1.5">
                            <Clock className="h-3.5 w-3.5 shrink-0 text-muted" aria-hidden="true" />
                            <span>{formatCompactDateTime(batch.generated_at)}</span>
                          </p>
                        </div>

                        {/* Chips */}
                        <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                          <code className="rounded-md border border-border bg-surface px-2 py-0.5 font-mono text-[10px] text-muted">
                            #{batch.batch_id.slice(0, 8)}
                          </code>
                          {meta.chips.slice(0, 3).map((chip) => (
                            <span
                              key={chip}
                              className="rounded-md border border-border bg-surface px-2 py-0.5 text-[11px] font-medium text-text-body"
                            >
                              {chip}
                            </span>
                          ))}
                        </div>

                        {batch.error && (
                          <div className="mt-3 rounded-lg border border-critical-border bg-critical-bg px-3 py-2 text-xs text-critical">
                            {batch.error}
                          </div>
                        )}
                      </div>

                      {/* Card footer actions */}
                      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          {meta.visibleFormats.map((formatKey) => {
                            const item = batch.formats[formatKey];
                            if (!item) return null;
                            const isReady =
                              item.status === "success" &&
                              Boolean(item.filename) &&
                              Boolean(item.content_type);
                            const label = FORMAT_LABELS[formatKey] ?? formatKey.toUpperCase();
                            const FormatIcon = getFormatIcon(formatKey);

                            if (isReady) {
                              return (
                                <a
                                  key={formatKey}
                                  data-report-format={formatKey}
                                  href={`${API_BASE_URL}/reports/${item.id}/download`}
                                  aria-label={`Download ${label} for ${meta.title}`}
                                  className={`inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-semibold text-body transition-colors hover:border-primary-border hover:bg-primary-soft/60 hover:text-primary ${focusRing}`}
                                >
                                  <Download className="h-3.5 w-3.5" aria-hidden="true" />
                                  {label}
                                </a>
                              );
                            }

                            return (
                              <span
                                key={formatKey}
                                className="inline-flex cursor-not-allowed items-center gap-1.5 rounded-lg border border-border bg-surface-raised px-2.5 py-1.5 text-xs font-medium text-muted opacity-60"
                              >
                                <FormatIcon className="h-3.5 w-3.5" aria-hidden="true" />
                                {label}
                              </span>
                            );
                          })}
                        </div>

                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => setDetailBatch(batch)}
                            className={`inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-semibold text-body transition-colors hover:border-primary-border hover:text-primary ${focusRing}`}
                          >
                            <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                            Details
                          </button>
                          <button
                            type="button"
                            onClick={() => setPendingBatch(batch)}
                            aria-label={`Delete ${meta.title}`}
                            className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-surface text-muted transition-colors hover:border-critical-border hover:bg-critical-bg hover:text-critical ${focusRing}`}
                          >
                            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                          </button>
                        </div>
                      </div>
                    </article>
                  );
                })}
              </div>
            )}

            {/* Pagination Footer */}
            {filteredBatches.length > 0 && (
              <PaginationFooter
                totalItems={filteredBatches.length}
                page={safePage}
                pageSize={pageSize}
                onPageChange={setPage}
                onPageSizeChange={(nextSize) => {
                  setPageSize(nextSize);
                  setPage(1);
                }}
                itemLabel={filteredBatches.length === 1 ? "batch" : "batches"}
                pageSizeOptions={[10, 25, 50, 100]}
                maxPageSize={200}
              />
            )}
          </section>
        )}

        {/* WORKSPACE 2: AUTOMATED SCHEDULES & DELIVERY */}
        {workspaceTab === "schedules" && (
          <div className="mt-4">
            <ReportSchedulesPanel
              schedules={reportSchedules}
              draft={scheduleDraft}
              showForm={showScheduleForm}
              creating={creatingSchedule}
              savingScheduleId={savingScheduleId}
              deletingScheduleId={deletingScheduleId}
              recipients={recipients}
              deliveryConfigured={deliveryConfigured}
              recipientsLoading={recipientsLoading}
              savingRecipients={savingRecipients}
              onToggleForm={() => setShowScheduleForm((open) => !open)}
              onDraftChange={(updater) => setScheduleDraft(updater)}
              onCreateSchedule={createSchedule}
              onToggleSchedule={(schedule) => void toggleSchedule(schedule)}
              onDeleteSchedule={(schedule) => void removeSchedule(schedule)}
              onSaveRecipients={handleSaveRecipients}
            />
          </div>
        )}

        {/* WORKSPACE 3: PERIOD COMPARISON */}
        {workspaceTab === "compare" && (
          <div className="mt-4">
            <ReportComparisonPanel
              comparableBatches={comparableBatches}
              selectedBatchIds={selectedCompareIds}
              comparison={comparison}
              comparing={comparing}
              comparisonError={comparisonError}
              onSelectPair={(nextIds) => void compareSelectedBatches(nextIds)}
            />
          </div>
        )}
      </div>

      {/* Modals */}
      <GenerateReportModal
        open={generateOpen}
        companyName={companyName}
        companyId={companyId}
        loading={loading}
        generating={generating}
        reportType={reportType}
        timeMode={timeMode}
        reportTemplate={reportTemplate}
        customStart={customStart}
        customEnd={customEnd}
        error={generateError}
        successMessage={generateSuccess}
        onReportTypeChange={(value) => {
          setReportType(value);
          setGenerateError("");
          setGenerateSuccess("");
        }}
        onTimeModeChange={setTimeMode}
        onTemplateChange={setReportTemplate}
        onCustomStartChange={setCustomStart}
        onCustomEndChange={setCustomEnd}
        onSubmit={submitGenerateReport}
        onClose={() => setGenerateOpen(false)}
      />

      <ReportDetailModal
        batch={detailBatch}
        onClose={() => setDetailBatch(null)}
        onDelete={(batch) => setPendingBatch(batch)}
        onStartCompare={(batch) => handleQuickCompareBatch(batch)}
      />

      <ConfirmDialog
        open={pendingBatch !== null}
        title="Delete report batch"
        description={
          pendingBatch
            ? `Delete "${describeBatch(pendingBatch).title}"? This will permanently remove all generated deliverable files in this batch.`
            : undefined
        }
        confirmLabel="Delete"
        tone="danger"
        onConfirm={confirmRemoveBatch}
        onCancel={() => setPendingBatch(null)}
      />

      <ConfirmDialog
        open={bulkDeleteOpen}
        title={`Delete ${deleteSelection.length} selected report ${deleteSelection.length === 1 ? "batch" : "batches"}`}
        description="This permanently deletes the selected generated report files. Original source articles, intelligence assessments, risk classifications, recovery records, company configurations, and report schedules are preserved."
        confirmLabel={bulkDeleting ? "Deleting..." : "Delete selected"}
        tone="danger"
        onConfirm={confirmBulkDelete}
        onCancel={() => setBulkDeleteOpen(false)}
      />
    </div>
  );
}
