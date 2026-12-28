import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "HN DataPulse — Enterprise ETL & Observability",
  description:
    "Medallion Architecture ETL Pipeline, Data Quality Governance Gate, and Hybrid Anomaly Detection Dashboard.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-[#f5f5f7] font-sans text-[#1d1d1f] dark:bg-[#000000] dark:text-[#f5f5f7]">
        {children}
      </body>
    </html>
  );
}
