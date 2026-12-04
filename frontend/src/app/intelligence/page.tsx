import { getDashboardIntelligence } from "@/lib/api";
import { IntelligencePageClient } from "@/components/intelligence-page-client";

export default async function IntelligencePage() {
  const data = await getDashboardIntelligence(10000);
  return <IntelligencePageClient initialItems={data.items} />;
}
