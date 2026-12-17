import { apiFetch } from "#api-fetch";

export type DashboardOverview = {
  total_articles: number;
  processed_articles: number;
  total_companies: number;
  high_risk_items: number;
  critical_risk_items: number;
  last_hour_articles: number;
  last_hour_processed: number;
};

export type DashboardArticleMetric =
  | "total"
  | "processed"
  | "high-risk"
  | "critical-risk";

export type DashboardArticleItem = {
  article_id: number;
  title: string;
  publisher_name: string;
  publisher_country_code?: string | null;
  publisher_country_name?: string | null;
  source_name: string;
  url: string;
  published_at: string | null;
  collected_at: string;
  event_type: string | null;
  sentiment: string | null;
  risk_level: string | null;
  risk_score: number | null;
  business_impact: string | null;
};

export type DashboardArticleResponse = {
  count: number;
  items: DashboardArticleItem[];
};

export type DashboardIntelligenceItem = {
  article_id: number;
  company_id: number;
  company_name: string;

  title: string;
  publisher_name: string;
  publisher_country_code?: string | null;
  publisher_country_name?: string | null;
  source_name: string;
  url: string;
  published_at: string | null;
  collected_at: string;

  event_type: string;
  urgency: string;
  confidence: number;

  summary: string;
  why_it_matters: string;

  risk_score: number;
  risk_level: string;
  escalation_action: string;
  monitoring_topic: string | null;

  headline: string;
  executive_summary: string;
  recommended_action: string;
  attention_level: string;

  sentiment: string | null;
  business_impact: string | null;
  competitor_mentions: string[];

  updated_at: string;
};

export type DashboardIntelligenceResponse = {
  count: number;
  items: DashboardIntelligenceItem[];
};

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_NOVA_PROTECTED === "true" ? "/api/backend" : process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://127.0.0.1:8000/api/v1";

export type ActiveCompany = {
  id: number;
  name: string;
};

export async function getActiveCompany(): Promise<ActiveCompany> {
  const response = await apiFetch(`${API_BASE_URL}/companies/active`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Active company API failed with status ${response.status}`);
  }
  return response.json();
}

export type ClientConfiguration = {
  configuration_version: string;
  company_id: number;
  company_name: string;
  aliases: string[];
  monitoring_topics: string[];
  competitors: string[];
  geographies: string[];
  regulators: string[];
  sources: {
    google_news_enabled: boolean;
    newsapi_enabled: boolean;
    official_sources: string[];
    preferred_sources: string[];
    excluded_sources: string[];
  };
  risk: {
    medium_threshold: number;
    high_threshold: number;
    critical_threshold: number;
  };
  alerts: {
    enabled: boolean;
    minimum_risk_level: "low" | "medium" | "high" | "critical";
    immediate_alert_level: "low" | "medium" | "high" | "critical";
    sla_minutes: number;
    enabled_channels: string[];
  };
  reports: {
    enabled_sections: string[];
    top_article_limit: number;
    highest_risk_limit: number;
    report_title_template: string;
  };
  features: Record<string, boolean>;
  branding: {
    display_name: string | null;
    logo_reference: string | null;
    primary_accent: string | null;
    report_header_name: string | null;
  };
};

export async function getCompanyConfiguration(companyId: number): Promise<ClientConfiguration> {
  const response = await apiFetch(`${API_BASE_URL}/companies/${companyId}/configuration`, { cache: "no-store" });
  if (!response.ok) throw new Error(`Company configuration API failed with status ${response.status}`);
  return response.json();
}

export class ConfigurationConflict extends Error {}

export async function updateCompanyConfiguration(
  companyId: number,
  update: Partial<Pick<ClientConfiguration, "sources" | "risk" | "alerts" | "reports" | "features" | "branding">> & { expected_version?: string },
): Promise<ClientConfiguration> {
  const response = await apiFetch(`${API_BASE_URL}/companies/${companyId}/configuration`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(update),
  });
  if (response.status === 409) throw new ConfigurationConflict();
  if (!response.ok) throw new Error(`Company configuration save failed with status ${response.status}`);
  return response.json();
}

export type EscalationHistoryItem = Pick<DashboardIntelligenceItem,
  "article_id" | "title" | "risk_level" | "escalation_action" | "updated_at">;

async function activeCompanyQuery(separator: "?" | "&") {
  if (process.env.NEXT_PUBLIC_NOVA_PROTECTED !== "true") return "";
  return separator + "company_id=" + (await getActiveCompany()).id;
}

export async function getEscalationHistory(): Promise<EscalationHistoryItem[]> {
  const response = await apiFetch(`${API_BASE_URL}/dashboard/escalations${await activeCompanyQuery("?")}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`Escalation history request failed (${response.status})`);
  return response.json();
}

export async function getDashboardOverview(companyId?: number): Promise<DashboardOverview> {
  const response = await apiFetch(
    `${API_BASE_URL}/dashboard/overview${companyId ? `?company_id=${companyId}` : ""}`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Dashboard API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export type AnalyticsOverview = {
  company_id: number;
  start: string;
  end: string;
  total_articles: number;
  total_events: number;
  sentiment: Record<string, number>;
  risk: Record<string, number>;
  business_impact: Record<string, number>;
  competitors: Array<Record<string, unknown>>;
  comparison: Record<string, number>;
  publisher_country_distribution?: Array<{ country_code: string | null, country_name: string | null, article_count: number }>;
};

export async function getAnalyticsOverview(
  companyId?: number,
  start?: string,
  end?: string,
): Promise<AnalyticsOverview> {
  const params = new URLSearchParams();
  if (companyId) params.set("company_id", String(companyId));
  if (start) params.set("start", start);
  if (end) params.set("end", end);

  const response = await apiFetch(
    `${API_BASE_URL}/analytics/overview?${params}`,
    { cache: "no-store" },
  );

  if (!response.ok) {
    throw new Error(`Analytics overview API failed with status ${response.status}`);
  }

  return response.json();
}

const MAX_BACKEND_PAGE_SIZE = 100;

async function fetchChunkedPage<T extends { total: number; items: DashboardArticleItem[] }>(
  page: number,
  pageSize: number,
  fetchPage: (chunkPage: number, chunkSize: number) => Promise<T>,
): Promise<T> {
  if (pageSize <= MAX_BACKEND_PAGE_SIZE) {
    return fetchPage(page, pageSize);
  }
  const startIdx = (page - 1) * pageSize;
  const endIdx = page * pageSize;
  const firstChunkPage = Math.floor(startIdx / MAX_BACKEND_PAGE_SIZE) + 1;
  const firstRes = await fetchPage(firstChunkPage, MAX_BACKEND_PAGE_SIZE);
  const effectiveEndIdx = Math.min(endIdx, firstRes.total);
  const lastChunkPage =
    effectiveEndIdx <= firstChunkPage * MAX_BACKEND_PAGE_SIZE
      ? firstChunkPage
      : Math.floor((effectiveEndIdx - 1) / MAX_BACKEND_PAGE_SIZE) + 1;

  let combinedItems = firstRes.items;
  if (lastChunkPage > firstChunkPage) {
    const rest = await Promise.all(
      Array.from({ length: lastChunkPage - firstChunkPage }, (_, offset) =>
        fetchPage(firstChunkPage + offset + 1, MAX_BACKEND_PAGE_SIZE),
      ),
    );
    combinedItems = [...combinedItems, ...rest.flatMap((res) => res.items)];
  }

  const chunkBaseIdx = (firstChunkPage - 1) * MAX_BACKEND_PAGE_SIZE;
  return {
    ...firstRes,
    items: combinedItems.slice(startIdx - chunkBaseIdx, endIdx - chunkBaseIdx),
  };
}

export async function getBusinessImpactArticles(args: {
  company_id: number;
  category: string;
  start: string;
  end: string;
  page?: number;
  page_size?: number;
}): Promise<{ total: number; items: DashboardArticleItem[] }> {
  const page = Math.max(1, args.page ?? 1);
  const pageSize = Math.max(1, args.page_size ?? 50);
  return fetchChunkedPage(page, pageSize, async (chunkPage, chunkSize) => {
    const params = new URLSearchParams({
      company_id: String(args.company_id),
      category: args.category,
      start: args.start,
      end: args.end,
      page: String(chunkPage),
      page_size: String(chunkSize),
    });
    const response = await apiFetch(
      `${API_BASE_URL}/analytics/business-impact/articles?${params}`,
      { cache: "no-store" },
    );
    if (!response.ok) {
      throw new Error(`Business impact articles API failed with status ${response.status}`);
    }
    return response.json();
  });
}

export type EventAnalyticsResponse = {
  company_id: number;
  total_events: number;
  largest_events: Array<{ label: string; count: number }>;
};

export async function getEventAnalytics(
  start: string,
  end: string,
  companyId?: number,
): Promise<EventAnalyticsResponse> {
  const params = new URLSearchParams();
  if (companyId) params.set("company_id", String(companyId));
  params.set("start", start);
  params.set("end", end);

  const response = await apiFetch(
    `${API_BASE_URL}/analytics/events?${params}`,
    { cache: "no-store" },
  );

  if (!response.ok) {
    throw new Error(`Event analytics API failed with status ${response.status}`);
  }

  return response.json();
}

export type SourceAnalyticsResponse = {
  company_id: number;
  sources: Array<{
    source_name: string;
    publisher_domain?: string | null;
    article_count: number;
    average_risk_score: number | null;
    risk_assessed_count: number;
    critical_risk_count: number;
    high_risk_count: number;
    medium_risk_count: number;
    low_risk_count: number;
    event_count: number;
  }>;
};

export async function getSourceAnalytics(
  start: string,
  end: string,
  companyId?: number,
): Promise<SourceAnalyticsResponse> {
  const params = new URLSearchParams();
  if (companyId) params.set("company_id", String(companyId));
  params.set("start", start);
  params.set("end", end);

  const response = await apiFetch(
    `${API_BASE_URL}/analytics/sources?${params}`,
    { cache: "no-store" },
  );

  if (!response.ok) {
    throw new Error(`Source analytics API failed with status ${response.status}`);
  }

  return response.json();
}

export type CompetitorAnalyticsResponse = {
  company_id: number;
  competitors: Array<{
    name: string;
    mention_count: number;
    mentions_by_period: Record<string, number>;
    sentiment: Record<string, number>;
    risk: Record<string, number>;
    business_impact: Record<string, number>;
    sources: Record<string, number>;
  }>;
};

export async function getCompetitorAnalytics(
  start: string,
  end: string,
  companyId?: number,
): Promise<CompetitorAnalyticsResponse> {
  const params = new URLSearchParams();
  if (companyId) params.set("company_id", String(companyId));
  params.set("start", start);
  params.set("end", end);

  const response = await apiFetch(
    `${API_BASE_URL}/analytics/competitors?${params}`,
    { cache: "no-store" },
  );

  if (!response.ok) {
    throw new Error(`Competitor analytics API failed with status ${response.status}`);
  }

  return response.json();
}

export type ArticleTrendPoint = {
  bucket: string | null;
  article_count: number;
};

export type RiskTrendResponse = {
  company_id: number;
  summary: Record<string, number>;
  average_risk_score: number;
  highest_risk_score: number;
  high_risk_count: number;
  medium_risk_count: number;
  low_risk_count: number;
  series: Array<{
    period?: string | null;
    bucket?: string | null;
    average_risk_score: number;
    maximum_risk_score?: number;
    highest_risk_score?: number;
    high_count?: number;
    medium_count?: number;
    low_count?: number;
  }>;
};

export async function getRiskTrend(
  start: string,
  end: string,
  companyId?: number,
): Promise<RiskTrendResponse> {
  const params = new URLSearchParams({ start, end });
  if (companyId !== undefined) params.append("company_id", companyId.toString());
  else if (process.env.NEXT_PUBLIC_NOVA_PROTECTED === "true") {
    params.set("company_id", String((await getActiveCompany()).id));
  }

  const response = await apiFetch(`${API_BASE_URL}/analytics/risk/trend?${params.toString()}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Risk trend API failed with status ${response.status}`);
  }

  return response.json();
}

export async function getArticleTrend(
  start: string,
  end: string,
  bucket: "hour" | "day" | "week" | "month" = "hour",
  companyId?: number,
  tz?: string,
): Promise<ArticleTrendPoint[]> {
  const resolvedTz =
    tz ??
    (typeof Intl !== "undefined"
      ? Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC"
      : "UTC");
  const params = new URLSearchParams({
    start,
    end,
    bucket,
    tz: resolvedTz,
  });
  if (companyId) params.set("company_id", String(companyId));

  const response = await apiFetch(
    `${API_BASE_URL}/analytics/articles/trend?${params}`,
    { cache: "no-store" },
  );

  if (!response.ok) {
    throw new Error(`Article trend API failed with status ${response.status}`);
  }

  const data = await response.json();
  return data.points ?? [];
}

export type SentimentTrendResponse = {
  company_id: number;
  positive: number;
  neutral: number;
  negative: number;
  summary: { positive: number; neutral: number; negative: number };
};

export async function getSentimentTrend(
  start: string,
  end: string,
  companyId?: number,
): Promise<SentimentTrendResponse> {
  const params = new URLSearchParams({ start, end });
  if (companyId) params.set("company_id", String(companyId));
  const response = await apiFetch(
    `${API_BASE_URL}/analytics/sentiment/trend?${params}`,
    { cache: "no-store" },
  );
  if (!response.ok) {
    throw new Error(`Sentiment trend API failed with status ${response.status}`);
  }
  return response.json();
}

export type BusinessImpactResponse = {
  company_id: number;
  category_distribution: Record<string, number>;
};

export async function getBusinessImpact(
  start: string,
  end: string,
  companyId?: number,
): Promise<BusinessImpactResponse> {
  const params = new URLSearchParams({ start, end });
  if (companyId) params.set("company_id", String(companyId));
  const response = await apiFetch(
    `${API_BASE_URL}/analytics/business-impact?${params}`,
    { cache: "no-store" },
  );
  if (!response.ok) {
    throw new Error(`Business impact API failed with status ${response.status}`);
  }
  return response.json();
}

export async function getDashboardIntelligence(
  limit = 20,
  companyId?: number,
  riskLevels?: Array<"critical" | "high">,
): Promise<DashboardIntelligenceResponse> {
  if (process.env.NEXT_PUBLIC_NOVA_PROTECTED === "true" && companyId === undefined) companyId = (await getActiveCompany()).id;
  const params = new URLSearchParams({ limit: String(limit) });
  if (companyId !== undefined) params.set("company_id", String(companyId));
  riskLevels?.forEach((riskLevel) => params.append("risk_levels", riskLevel));

  const response = await apiFetch(
    `${API_BASE_URL}/dashboard/intelligence?${params}`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Intelligence API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export async function getDashboardArticles(
  metric: DashboardArticleMetric,
): Promise<DashboardArticleResponse> {
  const response = await apiFetch(
    `${API_BASE_URL}/dashboard/articles?metric=${metric}${await activeCompanyQuery("&")}`,
    { cache: "no-store" },
  );

  if (!response.ok) {
    throw new Error(
      `Dashboard article API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export type DashboardRiskBucket = {
  label: string;
  count: number;
};

export type DashboardRiskAnalytics = {
  total_assessments: number;
  average_risk_score: number;
  highest_risk_score: number;
  human_review_count: number;
  immediate_alert_count: number;
  risk_levels: DashboardRiskBucket[];
  event_types: DashboardRiskBucket[];
};

export async function getDashboardRiskAnalytics(): Promise<DashboardRiskAnalytics> {
  const response = await apiFetch(
    `${API_BASE_URL}/dashboard/risk-analytics${await activeCompanyQuery("?")}`,
    {
      cache: "no-store",
    },
  );
  if (!response.ok) {
    throw new Error("Failed to fetch risk analytics");
  }
  return response.json();
}

export type RiskDrilldownResponse = {
  metric: string;
  value?: string;
  total: number;
  page: number;
  page_size: number;
  items: DashboardArticleItem[];
};

export async function getRiskDrilldown(
  metric: string,
  value?: string,
  page: number = 1,
  search?: string,
  pageSize: number = 20,
): Promise<RiskDrilldownResponse> {
  const safePage = Math.max(1, page);
  const safeSize = Math.max(1, pageSize);
  const companyParam = await activeCompanyQuery("&");
  const result = await fetchChunkedPage(safePage, safeSize, async (chunkPage, chunkSize) => {
    const params = new URLSearchParams({
      metric,
      page: String(chunkPage),
      page_size: String(chunkSize),
    });
    if (value) params.append("value", value);
    if (search) params.append("search", search);

    const response = await apiFetch(
      `${API_BASE_URL}/dashboard/risk-analytics/drilldown?${params}${companyParam}`,
      { cache: "no-store" },
    );
    if (!response.ok) {
      throw new Error("Failed to load drilldown data");
    }
    return response.json();
  });

  return {
    ...result,
    page: safePage,
    page_size: safeSize,
  };
}

export type DashboardMonitoringTopic = {
  topic: string;
  priority: string;
  is_active: boolean;
};

export type DashboardCompanyRelationship = {
  related_company_name: string;
  relationship_type: string;
};

export type DashboardCompanyItem = {
  id: number;
  name: string;
  website: string | null;
  industry: string | null;
  is_active: boolean;

  aliases: string[];
  geographies: string[];
  regulators: string[];
  relationships: DashboardCompanyRelationship[];
  monitoring_topics: DashboardMonitoringTopic[];

  triage_count: number;
  risk_assessment_count: number;
  high_risk_count: number;
  critical_risk_count: number;
  alert_count: number;
};

export type DashboardCompaniesResponse = {
  count: number;
  items: DashboardCompanyItem[];
};

export type ArticleCategory = {
  id: number;
  company_id: number;
  name: string;
  description: string | null;
  priority: string;
  is_active: boolean;
};

export type ArticleCategoryResponse = {
  count: number;
  items: ArticleCategory[];
};

export type WatchlistItem = {
  id: number;
  company_id: number;
  item_type: string;
  item_name: string;
  value: string;
  is_active: boolean;
};

export type WatchlistResponse = {
  count: number;
  items: WatchlistItem[];
};

export type WatchlistMatch = {
  watchlist_item_id: number;
  item_type: string;
  item_name: string;
  value: string;
  article_id: number;
  title: string;
  publisher_name: string;
  publisher_country_code?: string | null;
  publisher_country_name?: string | null;
  source_name: string;
  url: string;
  published_at: string | null;
  collected_at: string;
  event_type: string | null;
  monitoring_topic: string | null;
  risk_level: string | null;
  risk_score: number | null;
  business_impact: string | null;
};

export type WatchlistMatchResponse = {
  count: number;
  matches: WatchlistMatch[];
};

export type ReportMetric = {
  label: string;
  value: string | number;
};

export type ReportSummary = {
  company_id: number;
  start_date: string;
  end_date: string;
  total_articles: number;
  total_events: number;
  critical_risk_count: number;
  high_risk_count: number;
  medium_risk_count: number;
  low_risk_count: number;
  sentiment_balance: {
    positive: number;
    neutral: number;
    negative: number;
  };
  metrics: ReportMetric[];
};

export type ReportHistoryItem = {
  id: number;
  company_id: number;
  report_type: string;
  report_template?: string;
  report_scope?: string | null;
  scope_metadata?: Record<string, unknown> | null;
  file_format: string;
  filename: string | null;
  content_type: string | null;
  period_start: string;
  period_end: string;
  status: string;
  generated_at: string | null;
  error: string | null;
  created_at: string;
};

export type ReportBatchHistoryItem = {
  batch_id: string;
  company_id: number;
  report_type: string;
  report_template: "executive" | "detailed" | "board_ready";
  report_scope?: string | null;
  scope_metadata?: Record<string, unknown> | null;
  period_start: string;
  period_end: string;
  status: string;
  generated_at: string | null;
  error: string | null;
  formats: Record<string, ReportHistoryItem>;
};

export type SearchFilters = {
  start?: string;
  end?: string;
  source_name?: string;
  publisher_country_code?: string;
  sentiment?: string;
  risk_level?: string;
  business_impact?: string;
  event_type?: string;
  event_cluster_id?: number;
};

export type SearchResult = {
  article_id: number;
  title: string;
  publisher_name: string;
  publisher_country_code?: string | null;
  publisher_country_name?: string | null;
  source_name: string;
  url: string;
  published_at: string | null;
  collected_at: string;
  event_type: string | null;
  sentiment: string | null;
  risk_level: string | null;
  risk_score: number | null;
  business_impact: string | null;
  event_cluster_id: number | null;
  distance?: number;
  similarity?: number;
};

export type KeywordSearchResult = SearchResult;

export type KeywordSearchResponse = {
  query: string;
  count: number;
  results: KeywordSearchResult[];
};

export type SemanticSearchResponse = {
  query: string;
  count: number;
  results: SearchResult[];
};

export async function getDashboardCompanies(): Promise<DashboardCompaniesResponse> {
  const response = await apiFetch(
    `${API_BASE_URL}/dashboard/companies`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Companies API failed with status ${response.status}`,
    );
  }

  return response.json();
}

// ── Company Overview (globe + health + profile) ────────────────────────────

export type CompanyOverviewLocation = {
  label: string;
  city: string;
  country: string;
  latitude: number;
  longitude: number;
  location_type: string;
  image_url?: string | null;
  image_alt?: string | null;
  image_kind?: string | null;
  image_source?: string | null;
  image_license?: string | null;
};

export type CompanyOverviewCountry = {
  country: string;
  locations: CompanyOverviewLocation[];
};

export type CompanyOverviewHealth = {
  total_articles: number;
  active_alerts: number;
  high_risk_count: number;
  critical_risk_count: number;
  sentiment: { positive: number; neutral: number; negative: number };
};

export type CompanyOverviewCompany = {
  id: number;
  name: string;
  website: string | null;
  industry: string | null;
  is_active: boolean;
  aliases: string[];
};

export type CompanyOverview = {
  company: CompanyOverviewCompany;
  health: CompanyOverviewHealth;
  headquarters: CompanyOverviewLocation[];
  official_locations: CompanyOverviewCountry[];
};

export async function getCompanyOverview(companyId: number): Promise<CompanyOverview> {
  const response = await apiFetch(
    `${API_BASE_URL}/dashboard/companies/${companyId}/overview`,
    { cache: "no-store" },
  );
  if (!response.ok) {
    throw new Error(`Company overview API failed with status ${response.status}`);
  }
  return response.json();
}


export async function getArticleCategories(
  companyId: number,
): Promise<ArticleCategoryResponse> {
  const response = await apiFetch(
    `${API_BASE_URL}/article-settings/categories?company_id=${companyId}`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Article settings API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export async function createArticleCategory(args: {
  company_id: number;
  name: string;
  priority?: string;
}): Promise<ArticleCategory> {
  const response = await apiFetch(`${API_BASE_URL}/article-settings/categories`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      company_id: args.company_id,
      name: args.name,
      priority: args.priority ?? "medium",
    }),
  });

  if (!response.ok) {
    throw new Error(`Article settings create failed with status ${response.status}`);
  }

  return response.json();
}

export async function updateArticleCategory(id: number, values: Partial<ArticleCategory>): Promise<ArticleCategory> {
  const response = await apiFetch(`${API_BASE_URL}/article-settings/categories/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(values),
  });

  if (!response.ok) {
    throw new Error(`Article settings update failed with status ${response.status}`);
  }

  return response.json();
}

export async function deleteArticleCategory(id: number): Promise<void> {
  const response = await apiFetch(`${API_BASE_URL}/article-settings/categories/${id}`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(`Article settings delete failed with status ${response.status}`);
  }
}

export async function getWatchlist(
  companyId: number,
): Promise<WatchlistResponse> {
  const response = await apiFetch(
    `${API_BASE_URL}/watchlist?company_id=${companyId}`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Watchlist API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export async function getWatchlistMatches(
  companyId: number,
  start: string,
  end: string,
  limit = 100,
): Promise<WatchlistMatchResponse> {
  const params = new URLSearchParams({
    company_id: String(companyId),
    start,
    end,
    limit: String(limit),
  });

  const response = await apiFetch(
    `${API_BASE_URL}/watchlist/matches?${params}`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Watchlist matches API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export async function getReportSummary(args: {
  company_id: number;
  start_date: string;
  end_date: string;
}): Promise<ReportSummary> {
  const params = new URLSearchParams({
    company_id: String(args.company_id),
    start_date: args.start_date,
    end_date: args.end_date,
  });

  const response = await apiFetch(
    `${API_BASE_URL}/reports?${params.toString()}`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Reports API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export async function getReportHistory(companyId: number, limit = 200): Promise<{ count: number; items: ReportBatchHistoryItem[] }> {
  const response = await apiFetch(`${API_BASE_URL}/reports/history?company_id=${companyId}&limit=${limit}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`Report history API failed with status ${response.status}`);
  return response.json();
}

export type ReportTemplate = "executive" | "detailed" | "board_ready";
export type ReportScheduleType = "daily" | "weekly" | "monthly" | "custom";
export type ReportFormat = "pdf" | "xlsx" | "csv";

export type ReportSchedule = {
  id: number;
  company_id: number;
  name: string;
  report_type: ReportScheduleType;
  time_mode: "media" | "ingestion";
  report_scope: "standard" | "business_impact" | "search_results" | "intelligence_export" | "analytics_snapshot";
  business_impact_category: string | null;
  report_template: ReportTemplate;
  formats: ReportFormat[];
  run_time_utc: string;
  day_of_week: number;
  day_of_month: number;
  custom_period_days: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_run_at: string | null;
  next_run_at: string;
};

export type ReportSchedulePayload = Omit<ReportSchedule, "id" | "company_id" | "created_at" | "updated_at" | "last_run_at" | "next_run_at">;

export type ReportRecipientState = {
  count: number;
  emails: string[];
  delivery_configured: boolean;
};

export async function getReportSchedules(companyId: number): Promise<{ count: number; items: ReportSchedule[] }> {
  const response = await apiFetch(`${API_BASE_URL}/companies/${companyId}/report-schedules`, { cache: "no-store" });
  if (!response.ok) throw new Error(`Report schedules API failed with status ${response.status}`);
  return response.json();
}

export async function createReportSchedule(companyId: number, payload: ReportSchedulePayload): Promise<ReportSchedule> {
  const response = await apiFetch(`${API_BASE_URL}/companies/${companyId}/report-schedules`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(`Create report schedule failed with status ${response.status}`);
  return response.json();
}

export async function updateReportSchedule(scheduleId: number, payload: ReportSchedulePayload): Promise<ReportSchedule> {
  const response = await apiFetch(`${API_BASE_URL}/report-schedules/${scheduleId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(`Update report schedule failed with status ${response.status}`);
  return response.json();
}

export async function deleteReportSchedule(scheduleId: number): Promise<void> {
  const response = await apiFetch(`${API_BASE_URL}/report-schedules/${scheduleId}`, { method: "DELETE" });
  if (!response.ok) throw new Error(`Delete report schedule failed with status ${response.status}`);
}

export async function getReportRecipients(companyId: number): Promise<ReportRecipientState> {
  const response = await apiFetch(`${API_BASE_URL}/companies/${companyId}/report-recipients`, { cache: "no-store" });
  if (!response.ok) throw new Error(`Report recipients API failed with status ${response.status}`);
  return response.json();
}

export async function saveReportRecipients(companyId: number, emails: string[]): Promise<ReportRecipientState> {
  const response = await apiFetch(`${API_BASE_URL}/companies/${companyId}/report-recipients`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ emails }),
  });
  if (!response.ok) throw new Error(`Save report recipients failed with status ${response.status}`);
  return response.json();
}

export type GenerateReportResponse = {
  report_id: number;
  status: string;
  filename: string | null;
  content_type: string | null;
  error: string | null;
  batch_id: string | null;
};

export async function generateReport(args: {
  company_id: number;
  report_type: "daily" | "weekly" | "monthly" | "custom" | "all_history";
  time_mode?: "media" | "ingestion";
  start_date?: string;
  end_date?: string;
  report_scope?: "standard" | "search_results" | "business_impact" | "intelligence_export" | "analytics_snapshot";
  report_template?: ReportTemplate;
  include_details?: boolean;
  article_ids?: number[];
  business_impact_category?: string;
  search_query?: string;
  search_mode?: "keyword" | "semantic";
  search_filters?: SearchFilters;
  minimum_similarity?: number;
  scope_metadata?: Record<string, unknown>;
}): Promise<GenerateReportResponse> {
  const response = await apiFetch(`${API_BASE_URL}/reports/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(args),
  });
  if (!response.ok) throw new Error(`Report generation failed with status ${response.status}`);
  return response.json();
}

export async function exportAnalyticsSnapshot(args: {
  company_id: number;
  start_date: string;
  end_date: string;
  preset: string;
  image_data: string;
}): Promise<{ filename: string }> {
  const formData = new FormData();
  formData.append("company_id", args.company_id.toString());
  formData.append("period_start", args.start_date);
  formData.append("period_end", args.end_date);
  formData.append("time_mode", "media");
  formData.append("preset", args.preset);

  // Convert base64 data URL to Blob
  const byteString = atob(args.image_data.split(',')[1]);
  const mimeString = args.image_data.split(',')[0].split(':')[1].split(';')[0];
  const ab = new ArrayBuffer(byteString.length);
  const ia = new Uint8Array(ab);
  for (let i = 0; i < byteString.length; i++) {
    ia[i] = byteString.charCodeAt(i);
  }
  const blob = new Blob([ab], { type: mimeString });
  
  formData.append("snapshot", blob, "snapshot.png");

  const response = await apiFetch(`${API_BASE_URL}/reports/analytics-snapshot`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`Analytics snapshot failed with status ${response.status}`);
  }

  return response.json();
}

export async function downloadReport(args: {
  company_id: number;
  report_type: "daily" | "weekly" | "monthly" | "custom" | "all_history";
  time_mode?: "media" | "ingestion";
  report_scope?: "standard" | "search_results" | "business_impact" | "analytics_snapshot";
  article_ids?: number[];
  start_date?: string;
  end_date?: string;
}, format: "pdf" | "xlsx" | "csv" = "pdf"): Promise<void> {
  const response = await apiFetch(`${API_BASE_URL}/reports/export?file_format=${format}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(args),
  });

  if (!response.ok) {
    throw new Error(`Report export failed with status ${response.status}`);
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = args.report_scope === "search_results"
    ? `Search_Results.${format}`
    : `Analytics_Snapshot_${args.start_date?.split("T")[0]}_to_${args.end_date?.split("T")[0]}.${format}`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}

export async function deleteReport(id: number, companyId: number): Promise<void> {
  const response = await apiFetch(`${API_BASE_URL}/reports/${id}?company_id=${companyId}`, {
    method: "DELETE",
  });
  if (!response.ok) throw new Error(`Report deletion failed with status ${response.status}`);
}

export async function deleteReportsBulk(companyId: number, reportIds: number[]): Promise<{ deleted: number }> {
  const response = await apiFetch(`${API_BASE_URL}/reports/bulk`, {
    method: "DELETE",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ company_id: companyId, report_ids: reportIds }),
  });
  if (!response.ok) throw new Error(`Bulk report deletion failed with status ${response.status}`);
  return response.json();
}

export async function createWatchlistItem(args: {
  company_id: number;
  item_type: string;
  item_name: string;
  value: string;
}): Promise<WatchlistItem> {
  const response = await apiFetch(`${API_BASE_URL}/watchlist`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(args),
  });
  if (!response.ok) throw new Error(`Watchlist create failed with status ${response.status}`);
  return response.json();
}

export async function updateWatchlistItem(id: number, values: Partial<WatchlistItem>): Promise<WatchlistItem> {
  const response = await apiFetch(`${API_BASE_URL}/watchlist/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(values),
  });
  if (!response.ok) throw new Error(`Watchlist update failed with status ${response.status}`);
  return response.json();
}

export async function deleteWatchlistItem(id: number): Promise<void> {
  const response = await apiFetch(`${API_BASE_URL}/watchlist/${id}`, { method: "DELETE" });
  if (!response.ok) throw new Error(`Watchlist delete failed with status ${response.status}`);
}

function appendSearchFilters(
  params: URLSearchParams,
  filters: SearchFilters,
): void {
  if (filters.start) params.set("start", filters.start);
  if (filters.end) params.set("end", filters.end);
  if (filters.source_name) params.set("source_name", filters.source_name);
  if (filters.publisher_country_code) {
    params.set("publisher_country_code", filters.publisher_country_code);
  }
  if (filters.sentiment) params.set("sentiment", filters.sentiment);
  if (filters.risk_level) params.set("risk_level", filters.risk_level);
  if (filters.business_impact) {
    params.set("business_impact", filters.business_impact);
  }
  if (filters.event_type) params.set("event_type", filters.event_type);
  if (filters.event_cluster_id !== undefined) {
    params.set(
      "event_cluster_id",
      String(filters.event_cluster_id),
    );
  }
}

export async function searchKeyword(
  companyId: number,
  query: string,
  filters: SearchFilters = {},
  limit = 200,
  offset = 0,
): Promise<KeywordSearchResponse> {
  const params = new URLSearchParams({
    company_id: String(companyId),
    q: query,
    limit: String(limit),
  });
  if (offset > 0) {
    params.set("offset", String(offset));
  }

  appendSearchFilters(params, filters);

  const response = await apiFetch(
    `${API_BASE_URL}/search/keyword?${params}`,
    {
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Keyword search API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export async function searchSemantic(
  companyId: number,
  query: string,
  filters: SearchFilters = {},
  limit = 100,
  minimumSimilarity?: number,
  offset = 0,
): Promise<SemanticSearchResponse> {
  const params = new URLSearchParams({
    company_id: String(companyId),
  });

  appendSearchFilters(params, filters);

  const body: {
    query: string;
    limit: number;
    offset?: number;
    minimum_similarity?: number;
  } = {
    query,
    limit,
  };
  if (offset > 0) {
    body.offset = offset;
  }

  if (minimumSimilarity !== undefined) {
    body.minimum_similarity = minimumSimilarity;
  }

  const response = await apiFetch(
    `${API_BASE_URL}/semantic-search?${params}`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
      cache: "no-store",
    },
  );

  if (!response.ok) {
    throw new Error(
      `Semantic search API failed with status ${response.status}`,
    );
  }

  return response.json();
}

// ─── Article Detail (for ArticleReaderModal) ────────────────────────────────

export type ArticleDetail = {
  id: number;
  title: string;
  publisher_name: string;
  publisher_country_code?: string | null;
  publisher_country_name?: string | null;
  source_name: string;
  url: string | null;
  canonical_url: string | null;
  publisher_url: string | null;
  published_at: string | null;
  collected_at: string;

  // Content fields – use in priority order
  cleaned_content: string | null;
  extracted_content: string | null;
  raw_content: string | null;
  description: string | null;

  extraction_status: string;

  // Optional intelligence fields (populated separately from intelligence endpoint)
  risk_level?: string | null;
  risk_score?: number | null;
  sentiment?: string | null;
  business_impact?: string | null;
  event_type?: string | null;
  executive_summary?: string | null;
  summary?: string | null;
  why_it_matters?: string | null;
  recommended_action?: string | null;
  urgency?: string | null;
  escalation_action?: string | null;
  monitoring_topic?: string | null;
  confidence?: number | null;
  competitor_mentions?: string[];
};

export async function getArticleDetail(articleId: number): Promise<ArticleDetail> {
  const response = await apiFetch(
    `${API_BASE_URL}/articles/${articleId}${await activeCompanyQuery("?")}`,
    { cache: "no-store" },
  );

  if (!response.ok) {
    throw new Error(
      `Article detail API failed with status ${response.status}`,
    );
  }

  return response.json();
}

export type LiveCoverageSummary = {
  company_id: number;
  attempted: number;
  attempted_retrying: number;
  outcomes: number;
  discovered: number;
  duplicates: number;
  rejected: number;
  processed: number;
  eligible: number;
  current_day: string;
  last_attempt: string | null;
  prior_total: number;
  prior_pending: number;
  processing_failed: number;
  processing_retry: number;
  processing_active: number;
  skipped_processing: number;
  last_processed_at: string | null;
  last_recovery_at: string | null;
  activity: string;
  percent: number;
  recovering_date: string | null;
  contiguous_date: string | null;
  pending: number;
  partial: number;
  failed: number;
  unavailable: number;
  retrying: number;
  inserted: number;
  processing_backlog: number;
  covered_through: string | null;
  gap_seconds: number | null;
  oldest_covered: string | null;
  windows_total: number;
  windows_done: number;
};

export type LiveStatusPayload = {
  server_time: string;
  status: "live" | "processing" | "catching_up" | "delayed" | "offline";
  coverage?: LiveCoverageSummary | null;
  last_poll_started_at: string | null;
  last_poll_completed_at: string | null;
  last_successful_poll_at: string | null;
  last_article_inserted_at: string | null;
  last_article_processed_at: string | null;
  data_version: number;
};

export type IngestionCoverageResponse = {
  company_id: number;
  days: number;
  sources: Array<{
    source_key: string;
    status: string;
    covered_through: string | null;
    backfill_floor: string | null;
    last_success_at: string | null;
    last_error: string | null;
    windows_total: number;
    windows_done: number;
  }>;
  coverage: Array<{
    date: string;
    article_count: number;
    processed_count: number;
    status: string;
  }>;
};

export async function triggerIngestionCatchUp(days?: number): Promise<{
  status: string;
  task_id?: string | null;
  message: string;
}> {
  const response = await apiFetch(`${API_BASE_URL}/ingestion/catch-up`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(days ? { days } : {}),
  });
  if (!response.ok) {
    throw new Error(`Catch-up request failed with status ${response.status}`);
  }
  return response.json();
}

export async function getIngestionCoverage(days = 90): Promise<IngestionCoverageResponse> {
  const response = await apiFetch(`${API_BASE_URL}/ingestion/coverage?days=${days}`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Coverage API failed with status ${response.status}`);
  }
  return response.json();
}
