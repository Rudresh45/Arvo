// page.tsx - Previews staged CSV imports against the backend validator without committing writes.
"use client";

import { useState, type FormEvent } from "react";
import { FormField } from "@/components/forms/FormField";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layouts/PageHeader";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";

interface PreviewResponse {
  batch: { id: string; row_count: number; error_count: number; status: string };
  valid_row_count: number;
  errors: { row: number; error: string }[];
}

export default function ImportsPage() {
  const [entityKind, setEntityKind] = useState("CUSTOMER");
  const [fileName, setFileName] = useState("customers.csv");
  const [requiredCols, setRequiredCols] = useState("code,name");
  const [csvContent, setCsvContent] = useState("");
  const [result, setResult] = useState<PreviewResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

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
    } catch (err) {
      setError(toApiError(err, "Could not preview CSV import."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="flex flex-col gap-6">
      <PageHeader
        title="Imports"
        description="Stage and validate CSV rows before master data commit (max 2 MB / 5,000 rows)."
      />
      <form onSubmit={handlePreview} className="flex flex-col gap-4 rounded-[6px] border border-line bg-surface p-6">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <FormField id="entity-kind" label="Entity">
            <select
              id="entity-kind"
              value={entityKind}
              onChange={(e) => setEntityKind(e.target.value)}
              className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
            >
              <option value="CUSTOMER">Customers</option>
              <option value="SUPPLIER">Suppliers</option>
              <option value="PRODUCT">Products</option>
            </select>
          </FormField>
          <FormField id="file-name" label="File name" required>
            <input
              id="file-name"
              required
              value={fileName}
              onChange={(e) => setFileName(e.target.value)}
              className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
            />
          </FormField>
          <FormField id="required-cols" label="Required columns" helper="Comma-separated header names." required>
            <input
              id="required-cols"
              required
              value={requiredCols}
              onChange={(e) => setRequiredCols(e.target.value)}
              className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
            />
          </FormField>
        </div>
        <FormField id="csv-content" label="CSV content" required>
          <textarea
            id="csv-content"
            required
            rows={6}
            value={csvContent}
            onChange={(e) => setCsvContent(e.target.value)}
            className="rounded-[6px] border border-control bg-surface p-3 font-mono text-xs text-ink"
          />
        </FormField>
        {error ? <ErrorBanner error={error} /> : null}
        <div className="flex justify-end">
          <Button type="submit" variant="primary" busy={busy}>Validate CSV</Button>
        </div>
      </form>

      {result ? (
        <div className="rounded-[6px] border border-line bg-surface p-4 text-sm">
          <p className="font-semibold text-ink">
            Batch {result.batch.id.slice(0, 8)} staged: {result.valid_row_count} valid, {result.batch.error_count} invalid
          </p>
          {result.errors.length > 0 ? (
            <ul className="mt-2 list-disc pl-5 text-xs text-danger">
              {result.errors.map((err, idx) => (
                <li key={idx}>Row {err.row}: {err.error}</li>
              ))}
            </ul>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
