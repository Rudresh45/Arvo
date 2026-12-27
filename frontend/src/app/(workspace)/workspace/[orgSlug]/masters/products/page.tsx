// page.tsx - Reference products screen with server-paginated list and validated create form.
"use client";

import { useState, type FormEvent } from "react";
import { FormField } from "@/components/forms/FormField";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, fieldErrorText } from "@/lib/api/client";
import type { ProductRecord } from "@/lib/api/types";

export default function ProductsPage() {
  const [formOpen, setFormOpen] = useState(false);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [itemKind, setItemKind] = useState("STOCK");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await apiRequest<ProductRecord>("/masters/products/", {
        method: "POST",
        body: { code: code.trim(), name: name.trim(), item_kind: itemKind },
      });
      setCode("");
      setName("");
      setFormOpen(false);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err
          : new ApiError(0, {
              error_code: "network_error",
              message: "Could not create product.",
              field_errors: {},
              request_id: "",
            })
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <ResourceListScreen<ProductRecord>
        title="Products"
        description="Catalog products scoped to your active organization."
        endpoint="/masters/products/"
        refreshKey={refreshKey}
        emptyTitle="No products yet"
        emptyDescription="Add your first product to start creating orders and stock balances."
        headerAction={
          <Button variant="primary" onClick={() => setFormOpen((open) => !open)}>
            {formOpen ? "Close form" : "New product"}
          </Button>
        }
        columns={[
          { key: "code", header: "Code", render: (row) => <span className="font-medium text-ink">{row.code}</span> },
          { key: "name", header: "Name", render: (row) => row.name },
          { key: "kind", header: "Type", render: (row) => row.item_kind },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} /> },
        ]}
      />

      {formOpen ? (
        <form onSubmit={handleCreate} className="rounded-[6px] border border-line bg-surface p-6">
          <h2 className="mb-4 text-base font-semibold text-ink">New product</h2>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <FormField id="product-code" label="Product code" error={fieldErrorText(error, "code")} required>
              <input
                id="product-code"
                required
                value={code}
                onChange={(e) => setCode(e.target.value)}
                className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
              />
            </FormField>
            <FormField id="product-name" label="Product name" error={fieldErrorText(error, "name")} required>
              <input
                id="product-name"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
              />
            </FormField>
            <FormField id="product-kind" label="Type" error={fieldErrorText(error, "item_kind")}>
              <select
                id="product-kind"
                value={itemKind}
                onChange={(e) => setItemKind(e.target.value)}
                className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
              >
                <option value="STOCK">Stock</option>
                <option value="SERVICE">Service</option>
              </select>
            </FormField>
          </div>
          {error ? <div className="mt-4"><ErrorBanner error={error} /></div> : null}
          <div className="mt-4 flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setFormOpen(false)}>Cancel</Button>
            <Button type="submit" variant="primary" busy={busy}>Create product</Button>
          </div>
        </form>
      ) : null}
    </div>
  );
}
