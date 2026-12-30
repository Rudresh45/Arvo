// page.tsx - Configuration versions, allowlisted modules, and business templates management hub.
"use client";

import { useEffect, useState } from "react";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type {
  BusinessTemplateRecord,
  ConfigurationVersionRecord,
  ModuleRegistryRecord,
  OrganizationModuleRecord,
  PaginatedResponse,
} from "@/lib/api/types";

type ConfigTab = "versions" | "modules" | "templates";

export default function ConfigurationSettingsPage() {
  const { notify } = useToast();
  const { basePath, configurations, refreshMetadata } = useWorkspace();
  const [tab, setTab] = useState<ConfigTab>("versions");
  const [modules, setModules] = useState<ModuleRegistryRecord[]>([]);
  const [templates, setTemplates] = useState<BusinessTemplateRecord[]>([]);
  const [selected, setSelected] = useState<{ row: ConfigurationVersionRecord; action: "validate" | "activate" } | null>(null);
  const [createVersionOpen, setCreateVersionOpen] = useState(false);
  const [addModuleOpen, setAddModuleOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void Promise.allSettled([
      apiRequest<PaginatedResponse<ModuleRegistryRecord>>("/configuration/modules/?limit=200"),
      apiRequest<PaginatedResponse<BusinessTemplateRecord>>("/configuration/templates/?limit=200"),
    ]).then(([mRes, tRes]) => {
      if (mRes.status === "fulfilled") setModules(mRes.value.results);
      if (tRes.status === "fulfilled") setTemplates(tRes.value.results);
    });
  }, [refreshKey]);

  const moduleMap = new Map(modules.map((m) => [m.id, `${m.code} — ${m.name}`]));
  const configMap = new Map(configurations.map((c) => [c.id, `v${c.number} (${c.status})`]));
  const nextNumber = configurations.reduce((max, c) => Math.max(max, c.number), 0) + 1;

  async function handleConfirm() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest(`/configuration/versions/${selected.row.id}/${selected.action}/`, { method: "POST", body: {} });
      notify({ tone: "success", title: selected.action === "validate" ? "Configuration validated" : "Configuration activated" });
      setSelected(null);
      setRefreshKey((k) => k + 1);
      await refreshMetadata();
    } catch (err) {
      setError(toApiError(err, "Configuration update failed."));
      setSelected(null);
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateVersion(values: Record<string, string | boolean>) {
    await apiRequest("/configuration/versions/", {
      method: "POST",
      body: {
        number: Number(values.number),
        template: values.template || null,
        previous: values.previous || null,
        config: {},
      },
    });
    notify({ tone: "success", title: "Draft configuration created" });
    setRefreshKey((k) => k + 1);
    await refreshMetadata();
  }

  async function handleCreateOrgModule(values: Record<string, string | boolean>) {
    await apiRequest("/configuration/org-modules/", {
      method: "POST",
      body: {
        configuration: values.configuration,
        module: values.module,
        enabled: Boolean(values.enabled),
        settings: {},
      },
    });
    notify({ tone: "success", title: "Module assignment saved" });
    setRefreshKey((k) => k + 1);
  }

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Configuration & Modules"
        description="Manage versioned tenant configurations, allowlisted module toggles, and industry templates."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Configuration" }]}
        action={
          tab === "versions" ? (
            <Button variant="primary" size="sm" onClick={() => setCreateVersionOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              New draft version
            </Button>
          ) : tab === "modules" ? (
            <Button variant="primary" size="sm" onClick={() => setAddModuleOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              Assign module
            </Button>
          ) : null
        }
      />

      {error ? <ErrorBanner error={error} /> : null}

      <Tabs<ConfigTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Configuration sections"
        tabs={[
          { id: "versions", label: "Versions" },
          { id: "modules", label: "Modules" },
          { id: "templates", label: "Templates" },
        ]}
      />

      {tab === "versions" ? (
        <ResourceListScreen<ConfigurationVersionRecord>
          embedded
          title=""
          endpoint="/configuration/versions/"
          refreshKey={refreshKey}
          statusOptions={["DRAFT", "VALIDATED", "ACTIVE", "RETIRED"]}
          getStatus={(r) => r.status}
          emptyTitle="No configuration versions"
          emptyDescription="Create and validate a draft configuration version before activating modules."
          emptyActionLabel="New draft version"
          onEmptyAction={() => setCreateVersionOpen(true)}
          columns={[
            { key: "number", header: "Version", render: (r) => <span className="font-medium tabular-nums">v{r.number}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
            { key: "checksum", header: "Checksum", render: (r) => <span className="font-mono text-xs text-muted">{r.checksum.slice(0, 12)}</span> },
            { key: "activated", header: "Activated", render: (r) => <span className="tabular-nums text-xs">{r.activated_at ? r.activated_at.slice(0, 10) : "—"}</span> },
            {
              key: "action",
              header: "Action",
              align: "right",
              render: (r) =>
                r.status === "DRAFT" ? (
                  <Button variant="secondary" size="sm" onClick={() => setSelected({ row: r, action: "validate" })}>
                    Validate
                  </Button>
                ) : r.status === "VALIDATED" ? (
                  <Button variant="primary" size="sm" onClick={() => setSelected({ row: r, action: "activate" })}>
                    Activate
                  </Button>
                ) : (
                  "—"
                ),
            },
          ]}
        />
      ) : null}

      {tab === "modules" ? (
        <ResourceListScreen<OrganizationModuleRecord>
          embedded
          title=""
          endpoint="/configuration/org-modules/"
          refreshKey={refreshKey}
          emptyTitle="No organization modules assigned"
          emptyDescription="Assign allowlisted modules from the registry to a configuration version."
          emptyActionLabel="Assign module"
          onEmptyAction={() => setAddModuleOpen(true)}
          columns={[
            { key: "module", header: "Module", render: (r) => moduleMap.get(r.module) ?? r.module.slice(0, 8) },
            { key: "config", header: "Configuration", render: (r) => configMap.get(r.configuration) ?? r.configuration.slice(0, 8) },
            { key: "enabled", header: "State", render: (r) => <StatusBadge status={r.enabled ? "ACTIVE" : "INACTIVE"} label={r.enabled ? "Enabled" : "Disabled"} /> },
            { key: "ver", header: "Version", render: (r) => <span className="tabular-nums">v{r.version}</span> },
          ]}
        />
      ) : null}

      {tab === "templates" ? (
        <ResourceListScreen<BusinessTemplateRecord>
          embedded
          title=""
          endpoint="/configuration/templates/"
          emptyTitle="No templates published"
          emptyDescription="Approved industry templates appear here as read-only baselines."
          columns={[
            { key: "code", header: "Code", render: (r) => <span className="font-medium text-ink">{r.code}</span> },
            { key: "name", header: "Name", render: (r) => r.name },
            { key: "industry", header: "Industry", render: (r) => r.industry },
            { key: "ver", header: "Template Ver", render: (r) => <span className="tabular-nums">v{r.template_version}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      ) : null}

      <EntityFormModal
        open={createVersionOpen}
        title="Create draft configuration version"
        submitLabel="Create draft"
        fields={[
          { name: "number", label: "Version number", type: "number", required: true },
          { name: "template", label: "Base template (optional)", type: "select", options: templates.map((t) => ({ value: t.id, label: `${t.code} v${t.template_version}` })) },
          { name: "previous", label: "Previous version (optional)", type: "select", options: configurations.map((c) => ({ value: c.id, label: `v${c.number} (${c.status})` })) },
        ]}
        initialValues={{ number: String(nextNumber), template: "", previous: configurations[0]?.id || "" }}
        onClose={() => setCreateVersionOpen(false)}
        onSubmit={handleCreateVersion}
      />

      <EntityFormModal
        open={addModuleOpen}
        title="Assign module to configuration"
        submitLabel="Save module"
        fields={[
          { name: "configuration", label: "Configuration version", type: "select", required: true, options: configurations.map((c) => ({ value: c.id, label: `v${c.number} (${c.status})` })) },
          { name: "module", label: "Module", type: "select", required: true, options: modules.map((m) => ({ value: m.id, label: `${m.code} — ${m.name}` })) },
          { name: "enabled", label: "Enabled", type: "checkbox" },
        ]}
        initialValues={{ configuration: configurations[0]?.id || "", module: modules[0]?.id || "", enabled: true }}
        onClose={() => setAddModuleOpen(false)}
        onSubmit={handleCreateOrgModule}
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
