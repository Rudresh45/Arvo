// PageHeader.tsx - Displays breadcrumb, page title, status badge, metadata, and actions.
import type { ReactNode } from "react";
import { Breadcrumb, type BreadcrumbItem } from "@/components/ui/Breadcrumb";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface PageHeaderProps {
  title: string;
  description?: string;
  status?: string;
  breadcrumbs?: BreadcrumbItem[];
  action?: ReactNode;
}

export function PageHeader({ title, description, status, breadcrumbs, action }: PageHeaderProps) {
  return (
    <div className="mb-5 border-b border-line pb-4">
      {breadcrumbs && breadcrumbs.length > 0 ? <Breadcrumb items={breadcrumbs} /> : null}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="truncate text-[20px] font-semibold tracking-tight text-ink">{title}</h1>
            {status ? <StatusBadge status={status} /> : null}
          </div>
          {description ? <p className="mt-1 text-sm text-muted">{description}</p> : null}
        </div>
        {action ? <div className="flex shrink-0 flex-wrap items-center gap-2">{action}</div> : null}
      </div>
    </div>
  );
}
