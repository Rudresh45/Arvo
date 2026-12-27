// PageHeader.tsx - Displays the page title, optional status badge, and single primary action button.
import type { ReactNode } from "react";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface PageHeaderProps {
  title: string;
  description?: string;
  status?: string;
  action?: ReactNode;
}

export function PageHeader({ title, description, status, action }: PageHeaderProps) {
  return (
    <div className="mb-6 flex flex-col gap-3 border-b border-line pb-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-[22px] font-semibold leading-tight text-ink">{title}</h1>
          {status ? <StatusBadge status={status} /> : null}
        </div>
        {description ? <p className="mt-1 text-sm text-muted">{description}</p> : null}
      </div>
      {action ? <div className="flex shrink-0 items-center gap-2">{action}</div> : null}
    </div>
  );
}
