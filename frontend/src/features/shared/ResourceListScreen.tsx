// ResourceListScreen.tsx - Fetches and displays a server-paginated API collection with standard feedback states.
"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { PageHeader } from "@/components/layouts/PageHeader";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { ApiError, apiRequest } from "@/lib/api/client";
import type { PaginatedResponse } from "@/lib/api/types";

interface ResourceListScreenProps<T extends { id: string }> {
  title: string;
  description?: string;
  endpoint: string;
  columns: ColumnDef<T>[];
  emptyTitle: string;
  emptyDescription: string;
  headerAction?: ReactNode;
  pageSize?: number;
  refreshKey?: number;
  onRowClick?: (row: T) => void;
}

export function ResourceListScreen<T extends { id: string }>({
  title,
  description,
  endpoint,
  columns,
  emptyTitle,
  emptyDescription,
  headerAction,
  pageSize = 25,
  refreshKey = 0,
  onRowClick,
}: ResourceListScreenProps<T>) {
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState<PaginatedResponse<T> | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);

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
        setError(
          err instanceof ApiError
            ? err
            : new ApiError(0, {
                error_code: "network_error",
                message: "Could not reach the backend API.",
                field_errors: {},
                request_id: "",
              })
        );
      } finally {
        setLoading(false);
      }
    },
    [endpoint, pageSize]
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(offset, controller.signal);
    return () => controller.abort();
  }, [load, offset, refreshKey]);

  return (
    <section>
      <PageHeader title={title} description={description} action={headerAction} />
      {loading ? (
        <LoadingSkeleton rows={6} />
      ) : error ? (
        <ErrorBanner error={error} onRetry={() => void load(offset)} onReload={() => void load(0)} />
      ) : !data || data.results.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : (
        <DataTable
          rows={data.results}
          columns={columns}
          offset={data.offset}
          limit={data.limit}
          hasMore={data.has_more}
          onPageChange={setOffset}
          onRowClick={onRowClick}
        />
      )}
    </section>
  );
}
