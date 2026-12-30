// layout.tsx - Root Next.js layout configuring Inter, Noto Sans Kannada, and toast provider.
import type { Metadata } from "next";
import { Inter, Noto_Sans_Kannada } from "next/font/google";
import type { ReactNode } from "react";
import { ToastProvider } from "@/components/feedback/Toast";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const notoKannada = Noto_Sans_Kannada({ subsets: ["kannada"], variable: "--font-noto-kannada" });

export const metadata: Metadata = {
  title: "Arvo ERP",
  description: "Multi-tenant distribution and wholesale ERP workspace.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${notoKannada.variable}`}>
      <body className="min-h-screen bg-canvas text-ink antialiased">
        <ToastProvider>{children}</ToastProvider>
      </body>
    </html>
  );
}
