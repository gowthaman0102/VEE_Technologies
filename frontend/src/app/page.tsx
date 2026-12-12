
import { OverviewContent } from "@/components/overview-content";
import { PageAmbient } from "@/components/page-ambient";
import { 
  getActiveCompany, 
  getDashboardOverview,
  getArticleTrend,
  getBusinessImpact,
  getSentimentTrend,
} from "@/lib/api";

export default async function Home() {
  const end = new Date();
  const start = new Date();
  start.setDate(start.getDate() - 7); // Last 7 days

  const endStr = end.toISOString();
  const startStr = start.toISOString();

  const company = await getActiveCompany();
  const companyId = process.env.NEXT_PUBLIC_NOVA_PROTECTED === "true" ? company.id : undefined;
  const [
    overview,
    trendPoints,
    sentimentTrend,
    businessImpact,
  ] = await Promise.all([
    getDashboardOverview(companyId),
    getArticleTrend(startStr, endStr, "day", companyId),
    getSentimentTrend(startStr, endStr, companyId),
    getBusinessImpact(startStr, endStr, companyId),
  ]);

  return (
    <main className="relative overflow-hidden bg-canvas px-6 py-8 lg:px-8">
      <PageAmbient kind="overview" />
      <div className="relative z-10 mx-auto w-full max-w-[1400px]">
        <OverviewContent 
          initialOverview={overview}
          companyId={company.id}
          companyName={company.name}
          initialTrendPoints={trendPoints}
          initialSentiment={{
            positive: sentimentTrend.positive,
            neutral: sentimentTrend.neutral,
            negative: sentimentTrend.negative,
          }}
          initialCategoryDistribution={businessImpact.category_distribution}
          timeWindow={{ start: startStr, end: endStr }}
        />
      </div>
    </main>
  );
}
