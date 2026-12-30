// DataTable.tsx - Renders dense responsive enterprise tables on desktop and cards on mobile.
import type { ReactNode } from "react";
import { Button } from "@/components/ui/Button";
import { IconChevronLeft, IconChevronRight } from "@/components/ui/Icons";

export interface ColumnDef<T> {
  key: string;
  header: string;
  align?: "left" | "right";
  widthClass?: string;
  render: (row: T) => ReactNode;
}

interface DataTableProps<T extends { id: string }> {
  rows: T[];
  columns: ColumnDef<T>[];
  offset?: number;
  limit?: number;
  hasMore?: boolean;
  onPageChange?: (nextOffset: number) => void;
  onRowClick?: (row: T) => void;
  dense?: boolean;
}

export function DataTable<T extends { id: string }>({
  rows,
  columns,
  offset = 0,
  limit = rows.length || 25,
  hasMore = false,
  onPageChange,
  onRowClick,
  dense = false,
}: DataTableProps<T>) {
  const rowHeight = dense ? "h-[36px]" : "h-[42px]";
  const showPagination = onPageChange !== undefined && (offset > 0 || hasMore);
  const start = rows.length === 0 ? 0 : offset + 1;
  const end = offset + rows.length;

  return (
    <div className="flex flex-col gap-3">
      <div className="hidden overflow-x-auto rounded-[8px] border border-line bg-surface md:block">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="h-[36px] border-b border-line bg-subtle/70 text-[11px] font-semibold tracking-wider text-muted uppercase">
              {columns.map((col) => (
                <th
                  key={col.key}
                  scope="col"
                  className={`px-3.5 whitespace-nowrap ${col.widthClass ?? ""} ${col.align === "right" ? "text-right" : "text-left"}`}
                >
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr
                key={row.id}
                onClick={onRowClick ? () => onRowClick(row) : undefined}
                tabIndex={onRowClick ? 0 : undefined}
                onKeyDown={
                  onRowClick
                    ? (event) => {
                        if (event.key === "Enter" || event.key === " ") {
                          event.preventDefault();
                          onRowClick(row);
                        }
                      }
                    : undefined
                }
                className={`${rowHeight} border-b border-line transition-colors duration-100 last:border-b-0 ${
                  onRowClick ? "cursor-pointer hover:bg-accent-soft/50" : "hover:bg-subtle/45"
                }`}
              >
                {columns.map((col) => (
                  <td
                    key={col.key}
                    className={`px-3.5 ${col.align === "right" ? "text-right tabular-nums" : "text-left"}`}
                  >
                    {col.render(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex flex-col gap-2 md:hidden">
        {rows.map((row) => (
          <div
            key={row.id}
            onClick={onRowClick ? () => onRowClick(row) : undefined}
            className={`rounded-[8px] border border-line bg-surface p-3.5 ${onRowClick ? "cursor-pointer active:bg-subtle" : ""}`}
          >
            <dl className="flex flex-col gap-1.5">
              {columns.map((col) => (
                <div key={col.key} className="flex items-start justify-between gap-3 text-sm">
                  <dt className="shrink-0 text-xs text-muted">{col.header}</dt>
                  <dd className={`min-w-0 text-right ${col.align === "right" ? "tabular-nums" : ""}`}>
                    {col.render(row)}
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        ))}
      </div>

      {showPagination ? (
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
          <span className="tabular-nums">
            Showing {start}–{end}
            {hasMore ? "+" : ""}
          </span>
          <div className="flex items-center gap-1.5">
            <Button
              variant="secondary"
              size="sm"
              disabled={offset === 0}
              onClick={() => onPageChange(Math.max(0, offset - limit))}
            >
              <IconChevronLeft className="h-3.5 w-3.5" />
              Previous
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={!hasMore}
              onClick={() => onPageChange(offset + limit)}
            >
              Next
              <IconChevronRight className="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
