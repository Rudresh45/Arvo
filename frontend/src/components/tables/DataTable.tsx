// DataTable.tsx - Renders responsive server-paginated tables on desktop and card rows on phones.
import type { ReactNode } from "react";
import { Button } from "@/components/ui/Button";

export interface ColumnDef<T> {
  key: string;
  header: string;
  align?: "left" | "right";
  render: (row: T) => ReactNode;
}

interface DataTableProps<T extends { id: string }> {
  rows: T[];
  columns: ColumnDef<T>[];
  offset: number;
  limit: number;
  hasMore: boolean;
  onPageChange: (nextOffset: number) => void;
  onRowClick?: (row: T) => void;
}

export function DataTable<T extends { id: string }>({
  rows,
  columns,
  offset,
  limit,
  hasMore,
  onPageChange,
  onRowClick,
}: DataTableProps<T>) {
  return (
    <div className="flex flex-col gap-3">
      <div className="hidden overflow-x-auto rounded-[6px] border border-line bg-surface md:block">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="h-[40px] border-b border-line bg-canvas text-xs font-medium text-muted">
              {columns.map((col) => (
                <th
                  key={col.key}
                  scope="col"
                  className={`px-3 ${col.align === "right" ? "text-right" : "text-left"}`}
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
                className={`h-[40px] border-b border-line last:border-b-0 ${onRowClick ? "cursor-pointer hover:bg-canvas" : ""}`}
              >
                {columns.map((col) => (
                  <td
                    key={col.key}
                    className={`px-3 ${col.align === "right" ? "text-right tabular-nums" : "text-left"}`}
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
            className="rounded-[6px] border border-line bg-surface p-3"
          >
            <dl className="flex flex-col gap-1.5">
              {columns.map((col) => (
                <div key={col.key} className="flex items-center justify-between gap-2 text-sm">
                  <dt className="text-xs text-muted">{col.header}</dt>
                  <dd className={col.align === "right" ? "text-right tabular-nums" : "text-right"}>
                    {col.render(row)}
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-between text-xs text-muted">
        <span className="tabular-nums">
          Showing {rows.length === 0 ? 0 : offset + 1}–{offset + rows.length}
        </span>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            disabled={offset === 0}
            onClick={() => onPageChange(Math.max(0, offset - limit))}
          >
            Previous
          </Button>
          <Button
            variant="secondary"
            disabled={!hasMore}
            onClick={() => onPageChange(offset + limit)}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}
