import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agentic Infra - AI-Powered Infrastructure Platform",
  description: "Enterprise-grade LLM-powered Kubernetes infrastructure deployment and operations",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body className="antialiased">{children}</body>
    </html>
  );
}
