import type { Metadata, Viewport } from "next";
import { Instrument_Serif, Inter, JetBrains_Mono } from "next/font/google";
import { Suspense } from "react";

import { ApiStatus, ApiStatusFallback } from "@/components/api-status";
import { Wordmark } from "@/components/wordmark";

import "./globals.css";

// next/font self-hosts the fonts at build time: no request to Google from the browser.
const inter = Inter({ variable: "--font-inter", subsets: ["latin"], display: "swap" });
const instrument = Instrument_Serif({
  variable: "--font-instrument",
  subsets: ["latin"],
  weight: "400",
  style: ["normal", "italic"],
  display: "swap",
});
const jetbrains = JetBrains_Mono({ variable: "--font-jetbrains", subsets: ["latin"], display: "swap" });

export const metadata: Metadata = {
  title: { default: "DisputeDesk", template: "%s · DisputeDesk" },
  description: "AI first pass for card disputes. Every reply is approved by a person.",
  robots: { index: false, follow: false }, // internal tool: keep out of search engines
};

export const viewport: Viewport = { themeColor: "#f7f8fb" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${inter.variable} ${instrument.variable} ${jetbrains.variable} h-full`}>
      <body className="min-h-full">
        <div className="glow" aria-hidden />
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-3 focus:py-2 focus:shadow"
        >
          Skip to content
        </a>
        <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 pt-6 sm:px-8">
          <Wordmark />
          <Suspense fallback={<ApiStatusFallback />}>
            <ApiStatus />
          </Suspense>
        </header>
        <main id="main" className="mx-auto w-full max-w-6xl px-6 pb-24 sm:px-8">
          {children}
        </main>
      </body>
    </html>
  );
}
