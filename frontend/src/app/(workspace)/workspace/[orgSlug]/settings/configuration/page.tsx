// page.tsx - Lists versioned organization configurations with atomic activation confirmation.
"use client";

import { useState } from "react";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";

interface ConfigVersionRow {
  id: string;
  number: number;
  status: string;
  checksum: string;
  created_at: string;
}

export default function ConfigurationSettingsPage() {
  const [selected, setSelected] = useState<{ row: ConfigVersionRow; action: "validate" | "activate" } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  async function handleConfirm() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest(`/configuration/versions/${selected.row.id}/${selected.action}/`, {
        method: "POST",
        body: {},
      });
      setSelected(null);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(toApiError(err, "Configuration update failed."));
      setSelected(null);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {error ? <ErrorBanner error={error} /> : null}
      <ResourceListScreen<ConfigVersionRow>
        title="Configuration versions"
        endpoint="/configuration/versions/"
        refreshKey={refreshKey}
        emptyTitle="No configuration versions"
        emptyDescription="Create and validate a draft configuration version before activating modules."
        columns={[
          { key: "number", header: "Version", render: (row) => `v${row.number}` },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
          { key: "checksum", header: "Checksum", render: (row) => <span className="font-mono text-xs">{row.checksum.slice(0, 12)}</span> },
          {
            key: "action",
            header: "Action",
            align: "right",
            render: (row) =>
              row.status === "DRAFT" ? (
                <Button variant="secondary" onClick={() => setSelected({ row, action: "validate" })}>Validate</Button>
              ) : row.status === "VALIDATED" ? (
                <Button variant="secondary" onClick={() => setSelected({ row, action: "activate" })}>Activate</Button>
              ) : (
                "–"
              ),
          },
        ]}
      />
      <ConfirmDialog
        open={selected !== null}
        title={selected?.action === "validate" ? "Validate configuration version?" : "Activate configuration version?"}
        description={
          selected
            ? selected.action === "validate"
              ? `Validate configuration v${selected.row.number} before activation?`
              : `Activate version v${selected.row.number}? The currently active version will be retired atomically.`
            : ""
        }
        confirmLabel={selected?.action === "validate" ? "Validate version" : "Activate version"}
        busy={busy}
        onConfirm={() => void handleConfirm()}
        onCancel={() => setSelected(null)}
      />
    </div>
  );
}
