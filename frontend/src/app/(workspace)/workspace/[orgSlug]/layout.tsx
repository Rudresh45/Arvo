// layout.tsx - Wraps workspace routes with noindex metadata and the shared AppShell navigation.
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AppShell } from "@/components/layouts/AppShell";

export const metadata: Metadata = {
  robots: { index: false, follow: false },
};

export default async function WorkspaceLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ orgSlug: string }>;
}) {
  const { orgSlug } = await params;
  return <AppShell orgSlug={orgSlug}>{children}</AppShell>;
}
