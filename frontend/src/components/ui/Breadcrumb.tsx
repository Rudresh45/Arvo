// Breadcrumb.tsx - Displays concise hierarchical route breadcrumbs for enterprise detail pages.
import Link from "next/link";
import { IconChevronRight } from "@/components/ui/Icons";

export interface BreadcrumbItem {
  label: string;
  href?: string;
}

export function Breadcrumb({ items }: { items: BreadcrumbItem[] }) {
  return (
    <nav aria-label="Breadcrumb" className="mb-2">
      <ol className="flex flex-wrap items-center gap-1 text-xs text-muted">
        {items.map((item, idx) => {
          const isLast = idx === items.length - 1;
          return (
            <li key={`${item.label}-${idx}`} className="flex items-center gap-1">
              {item.href && !isLast ? (
                <Link href={item.href} className="hover:text-accent hover:underline">
                  {item.label}
                </Link>
              ) : (
                <span className={isLast ? "font-medium text-ink" : ""}>{item.label}</span>
              )}
              {!isLast ? <IconChevronRight className="h-3.5 w-3.5 text-muted/70" /> : null}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
