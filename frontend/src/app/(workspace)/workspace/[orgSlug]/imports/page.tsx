// page.tsx - CSV import preview staging form and server-paginated import batch history.
"use client";

import { useState, type FormEvent } from "react";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { FormField } from "@/components/forms/FormField";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { Button } from "@/components/ui/Button";
import { Input, Select, Textarea } from "@/components/ui/Controls";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { ImportBatchRecord } from "@/lib/api/types";

interface PreviewResponse {
  batch: { id: string; row_count: number; error_count: number; status: string };
  valid_row_count: number;
  errors: { row: number; error: string }[];
}

type ImportTab = "preview" | "history";

export default function ImportsPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [tab, setTab] = useState<ImportTab>("preview");
  const [entityKind, setEntityKind] = useState("CUSTOMER");
  const [fileName, setFileName] = useState("customers.csv");
  const [requiredCols, setRequiredCols] = useState("code,name");
  const [csvContent, setCsvContent] = useState("");
  const [result, setResult] = useState<PreviewResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  async function handlePreview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const res = await apiRequest<PreviewResponse>("/masters/import-batches/preview-csv/", {
        method: "POST",
        body: {
          entity_kind: entityKind,
          file_name: fileName.trim(),
          required_columns: requiredCols.split(",").map((c) => c.trim()).filter(Boolean),
          csv_content: csvContent,
        },
      });
      setResult(res);
      setRefreshKey((k) => k + 1);
      notify({
        tone: res.batch.error_count === 0 ? "success" : "warning",
        title: "CSV preview staged",
        description: `${res.valid_row_count} valid, ${res.batch.error_count} invalid.`,
      });
    } catch (err) {
      setError(toApiError(err, "Could not preview CSV import."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="flex flex-col gap-5">
      <PageHeader
        title="Data Imports"
        description="Stage and validate CSV files against backend schema rules before master data commit (max 2 MB / 5,000 rows)."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Imports" }]}
      />

      <Tabs<ImportTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Import sections"
        tabs={[
          { id: "preview", label: "Validate CSV" },
          { id: "history", label: "Batch History" },
        ]}
      />

      {tab === "preview" ? (
        <div className="flex flex-col gap-4">
          <form onSubmit={(e) => void handlePreview(e)} className="flex flex-col gap-4 rounded-[8px] border border-line bg-surface p-5">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <FormField id="entity-kind" label="Entity">
                <Select id="entity-kind" value={entityKind} onChange={(e) => setEntityKind(e.target.value)}>
                  <option value="CUSTOMER">Customers</option>
                  <option value="SUPPLIER">Suppliers</option>
                  <option value="PRODUCT">Products</option>
                </Select>
              </FormField>
              <FormField id="file-name" label="File name" required>
                <Input id="file-name" required value={fileName} onChange={(e) => setFileName(e.target.value)} />
              </FormField>
              <FormField id="required-cols" label="Required columns" helper="Comma-separated headers." required>
                <Input id="required-cols" required value={requiredCols} onChange={(e) => setRequiredCols(e.target.value)} />
              </FormField>
            </div>
            <FormField id="csv-content" label="CSV content" required>
              <Textarea
                id="csv-content"
                required
                rows={8}
                placeholder={"code,name\nCUST-01,Acme Distributors"}
                value={csvContent}
                onChange={(e) => setCsvContent(e.target.value)}
                className="font-mono text-xs"
              />
            </FormField>
            {error ? <ErrorBanner error={error} /> : null}
            <div className="flex justify-end">
              <Button type="submit" variant="primary" busy={busy}>
                {busy ? "Validating..." : "Validate & stage CSV"}
              </Button>
            </div>
          </form>

          {result ? (
            <div className="rounded-[8px] border border-line bg-surface p-4 text-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-semibold text-ink">
                  Batch {result.batch.id.slice(0, 8)} staged: {result.valid_row_count} valid, {result.batch.error_count} invalid
                </p>
                <StatusBadge status={result.batch.status} />
              </div>
              {result.errors.length > 0 ? (
                <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-danger">
                  {result.errors.map((err, idx) => (
                    <li key={idx}>Row {err.row}: {err.error}</li>
                  ))}
                </ul>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : (
        <ResourceListScreen<ImportBatchRecord>
          embedded
          title=""
          endpoint="/masters/import-batches/"
          refreshKey={refreshKey}
          statusOptions={["STAGED", "VALIDATED", "FAILED"]}
          getStatus={(r) => r.status}
          emptyTitle="No import batches yet"
          emptyDescription="Staged CSV validation runs appear here."
          columns={[
            { key: "file", header: "File", render: (r) => <span className="font-medium text-ink">{r.file_name}</span> },
            { key: "entity", header: "Entity", render: (r) => r.entity_kind },
            { key: "rows", header: "Rows", align: "right", render: (r) => <span className="tabular-nums">{r.row_count}</span> },
            { key: "errs", header: "Errors", align: "right", render: (r) => <span className={`tabular-nums ${r.error_count > 0 ? "font-medium text-danger" : "text-muted"}`}>{r.error_count}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
            { key: "at", header: "Created", render: (r) => <span className="tabular-nums text-xs">{r.created_at.slice(0, 10)}</span> },
          ]}
        />
      )}
    </section>
  );
}
