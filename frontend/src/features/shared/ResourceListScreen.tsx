// ResourceListScreen.tsx - Renders paginated API tables with page-scoped search, status filters, and all states.
"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { PageHeader } from "@/components/layouts/PageHeader";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { IconSearch } from "@/components/ui/Icons";
import type { BreadcrumbItem } from "@/components/ui/Breadcrumb";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { PaginatedResponse } from "@/lib/api/types";

interface ResourceListScreenProps<T extends { id: string }> {
  title: string;
  description?: string;
  breadcrumbs?: BreadcrumbItem[];
  endpoint: string;
  columns: ColumnDef<T>[];
  emptyTitle: string;
  emptyDescription: string;
  emptyActionLabel?: string;
  onEmptyAction?: () => void;
  headerAction?: ReactNode;
  pageSize?: number;
  refreshKey?: number;
  onRowClick?: (row: T) => void;
  searchPlaceholder?: string;
  getSearchText?: (row: T) => string;
  statusOptions?: string[];
  getStatus?: (row: T) => string;
  filterPredicate?: (row: T) => boolean;
  toolbarExtra?: ReactNode;
  dense?: boolean;
  embedded?: boolean;
}

export function ResourceListScreen<T extends { id: string }>({
  title,
  description,
  breadcrumbs,
  endpoint,
  columns,
  emptyTitle,
  emptyDescription,
  emptyActionLabel,
  onEmptyAction,
  headerAction,
  pageSize = 25,
  refreshKey = 0,
  onRowClick,
  searchPlaceholder,
  getSearchText,
  statusOptions,
  getStatus,
  filterPredicate,
  toolbarExtra,
  dense = false,
  embedded = false,
}: ResourceListScreenProps<T>) {
  const router = useRouter();
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState<PaginatedResponse<T> | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const load = useCallback(
    async (targetOffset: number, signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const sep = endpoint.includes("?") ? "&" : "?";
        const res = await apiRequest<PaginatedResponse<T>>(
          `${endpoint}${sep}limit=${pageSize}&offset=${targetOffset}`,
          { signal }
        );
        setData(res);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        const apiErr = toApiError(err, "Could not reach the backend API.");
        if (apiErr.status === 401) {
          router.replace("/login");
          return;
        }
        setError(apiErr);
      } finally {
        setLoading(false);
      }
    },
    [endpoint, pageSize, router]
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(offset, controller.signal);
    return () => controller.abort();
  }, [load, offset, refreshKey]);

  const filteredRows = useMemo(() => {
    const base = data?.results ?? [];
    const term = search.trim().toLowerCase();
    return base.filter((row) => {
      if (filterPredicate && !filterPredicate(row)) {
        return false;
      }
      if (statusFilter && getStatus && getStatus(row).toUpperCase() !== statusFilter.toUpperCase()) {
        return false;
      }
      if (term && getSearchText) {
        return getSearchText(row).toLowerCase().includes(term);
      }
      return true;
    });
  }, [data, search, statusFilter, getSearchText, getStatus, filterPredicate]);

  const showToolbar = Boolean(getSearchText || (statusOptions && getStatus) || toolbarExtra);
  const hasActiveFilters = Boolean(search.trim() || statusFilter);

  return (
    <section>
      {!embedded ? (
        <PageHeader title={title} description={description} breadcrumbs={breadcrumbs} action={headerAction} />
      ) : headerAction ? (
        <div className="mb-3 flex items-center justify-between gap-3">
          {title ? <h2 className="text-sm font-semibold text-ink">{title}</h2> : <span />}
          {headerAction}
        </div>
      ) : null}

      {showToolbar && !error ? (
        <div className="mb-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-1 flex-wrap items-center gap-2">
            {getSearchText ? (
              <div className="relative w-full sm:max-w-xs">
                <IconSearch className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-muted" />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder={searchPlaceholder ?? "Filter loaded rows..."}
                  aria-label={searchPlaceholder ?? "Filter loaded rows"}
                  className="h-[36px] w-full rounded-[6px] border border-control bg-surface pr-3 pl-8 text-xs text-ink placeholder:text-muted/75 focus:border-accent"
                />
              </div>
            ) : null}
            {statusOptions && getStatus ? (
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                aria-label="Filter by status"
                className="h-[36px] rounded-[6px] border border-control bg-surface px-2.5 text-xs text-ink focus:border-accent"
              >
                <option value="">All statuses</option>
                {statusOptions.map((st) => (
                  <option key={st} value={st}>
                    {st.replaceAll("_", " ")}
                  </option>
                ))}
              </select>
            ) : null}
            {toolbarExtra}
          </div>
          {hasActiveFilters && data?.has_more ? (
            <span className="text-[11px] text-muted">
              Filtering current page ({data.results.length} rows); paginate to inspect more.
            </span>
          ) : null}
        </div>
      ) : null}

      {loading ? (
        <LoadingSkeleton rows={6} />
      ) : error ? (
        <ErrorBanner error={error} onRetry={() => void load(offset)} onReload={() => void load(0)} />
      ) : !data || data.results.length === 0 ? (
        <EmptyState
          title={emptyTitle}
          description={emptyDescription}
          actionLabel={emptyActionLabel}
          onAction={onEmptyAction}
        />
      ) : filteredRows.length === 0 ? (
        <EmptyState
          title="No matching rows on this page"
          description="Try clearing your search text or status filter, or load the next page."
          actionLabel="Clear filters"
          onAction={() => {
            setSearch("");
            setStatusFilter("");
          }}
        />
      ) : (
        <DataTable
          rows={filteredRows}
          columns={columns}
          offset={data.offset}
          limit={data.limit}
          hasMore={data.has_more}
          onPageChange={setOffset}
          onRowClick={onRowClick}
          dense={dense}
        />
      )}
    </section>
  );
}
