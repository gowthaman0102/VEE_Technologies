import { GlobalCursorIllumination } from "@/components/kpi-spotlight";
import { redirect } from "next/navigation";
import { enabled, sessionToken } from "@/lib/web-session";
import type { Metadata } from "next";
import { Nunito_Sans } from "next/font/google";

import {
  DashboardHeader,
} from "@/components/dashboard-header";
import {
  Sidebar,
} from "@/components/sidebar";
import { AppToaster } from "@/components/ui/toast";
import { LiveDataProvider } from "@/components/live-data-provider";
import { RouteScrollReset } from "@/components/route-scroll-reset";

import "./globals.css";


const nunitoSans = Nunito_Sans({
  variable: "--font-nunito-sans",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
});

export const metadata: Metadata = {
  title: "Nova Cops · Media Intelligence",
  description:
    "Real-time AI-powered media monitoring and crisis intelligence dashboard.",
};


export const dynamic = "force-dynamic";

export default async function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const protectedMode = enabled();
  if (protectedMode && !(await sessionToken())) redirect("/auth/signin");
  return (
    <html data-motion="immersive"
      lang="en"
      className={nunitoSans.variable}
    >
      <body className="min-h-screen bg-canvas font-sans text-body antialiased">
          <LiveDataProvider>
            <RouteScrollReset />
            <div className="flex min-h-screen">
              <Sidebar />

              <div className="flex min-w-0 flex-1 flex-col">
                <DashboardHeader />
                {protectedMode && <form action="/auth/logout" method="post" className="px-4 text-right"><button type="submit">Sign out</button></form>}
                <main className="flex-1">
                  {children}
                </main>
              </div>
            </div>
            <AppToaster />
            <GlobalCursorIllumination />
          </LiveDataProvider>
      </body>
    </html>
  );
}
