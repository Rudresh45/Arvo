// page.tsx - Organization settings editor and branch directory with optimistic-version updates.
"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { FormField, FormSection } from "@/components/forms/FormField";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { Button } from "@/components/ui/Button";
import { Input, Select } from "@/components/ui/Controls";
import { IconEdit, IconPlus } from "@/components/ui/Icons";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { BranchRecord, OrganizationSettingsRecord, PaginatedResponse } from "@/lib/api/types";

type OrgTab = "settings" | "branches";

export default function OrganizationSettingsPage() {
  const { notify } = useToast();
  const { basePath, branches, refreshMetadata } = useWorkspace();
  const [tab, setTab] = useState<OrgTab>("settings");
  const [settings, setSettings] = useState<OrganizationSettingsRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [saving, setSaving] = useState(false);

  const [timezone, setTimezone] = useState("Asia/Kolkata");
  const [fiscalMonth, setFiscalMonth] = useState("4");
  const [currency, setCurrency] = useState("INR");
  const [locale, setLocale] = useState("en-IN");
  const [defaultBranch, setDefaultBranch] = useState("");

  const [branchOpen, setBranchOpen] = useState(false);
  const [editingBranch, setEditingBranch] = useState<BranchRecord | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  const loadSettings = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<PaginatedResponse<OrganizationSettingsRecord>>("/configuration/settings/?limit=10");
      const first = res.results[0] ?? null;
      setSettings(first);
      if (first) {
        setTimezone(first.timezone);
        setFiscalMonth(String(first.fiscal_year_start_month));
        setCurrency(first.default_currency);
        setLocale(first.locale);
        setDefaultBranch(first.default_branch ?? "");
      }
    } catch (err) {
      setError(toApiError(err, "Could not load organization settings."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSettings();
  }, [loadSettings]);

  async function handleSaveSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!settings) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await apiRequest<OrganizationSettingsRecord>(`/configuration/settings/${settings.id}/`, {
        method: "PATCH",
        body: {
          version: settings.version,
          timezone: timezone.trim(),
          fiscal_year_start_month: Number(fiscalMonth),
          default_currency: currency.trim().toUpperCase(),
          locale: locale.trim(),
          default_branch: defaultBranch || null,
        },
      });
      setSettings(updated);
      notify({ tone: "success", title: "Organization settings saved" });
      await refreshMetadata();
    } catch (err) {
      setError(toApiError(err, "Could not save organization settings."));
    } finally {
      setSaving(false);
    }
  }

  async function handleSaveBranch(values: Record<string, string | boolean>) {
    const payload = {
      code: String(values.code).trim().toUpperCase(),
      name: String(values.name).trim(),
      state_code: values.state_code ? String(values.state_code).trim() : null,
      is_active: Boolean(values.is_active),
    };
    if (editingBranch) {
      await apiRequest(`/tenancy/branches/${editingBranch.id}/`, {
        method: "PATCH",
        body: { ...payload, version: editingBranch.version },
      });
      notify({ tone: "success", title: "Branch updated" });
    } else {
      await apiRequest("/tenancy/branches/", { method: "POST", body: payload });
      notify({ tone: "success", title: "Branch created" });
    }
    setEditingBranch(null);
    setRefreshKey((k) => k + 1);
    await refreshMetadata();
  }

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Organization & Branches"
        description="Configure legal entity defaults, fiscal year start, and operating branch locations."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Organization" }]}
        action={
          tab === "branches" ? (
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                setEditingBranch(null);
                setBranchOpen(true);
              }}
            >
              <IconPlus className="h-3.5 w-3.5" />
              New branch
            </Button>
          ) : null
        }
      />

      <Tabs<OrgTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Organization sections"
        tabs={[
          { id: "settings", label: "General Settings" },
          { id: "branches", label: "Branches", count: branches.length },
        ]}
      />

      {tab === "settings" ? (
        loading ? (
          <LoadingSkeleton rows={5} />
        ) : error && !settings ? (
          <ErrorBanner error={error} onRetry={() => void loadSettings()} />
        ) : !settings ? (
          <div className="rounded-[8px] border border-line bg-surface p-6 text-sm text-muted">
            No organization settings record was found for this tenant.
          </div>
        ) : (
          <form onSubmit={(e) => void handleSaveSettings(e)} className="flex flex-col gap-4">
            <FormSection
              title="Localization & Fiscal Defaults"
              description={`Settings version v${settings.version} · Last updated ${settings.updated_at.slice(0, 10)}`}
            >
              <FormField id="org-timezone" label="Timezone" required>
                <Input id="org-timezone" required value={timezone} onChange={(e) => setTimezone(e.target.value)} />
              </FormField>
              <FormField id="org-fiscal" label="Fiscal Year Start Month" helper="4 = April (India standard)" required>
                <Select id="org-fiscal" value={fiscalMonth} onChange={(e) => setFiscalMonth(e.target.value)}>
                  {Array.from({ length: 12 }).map((_, i) => (
                    <option key={i + 1} value={String(i + 1)}>
                      Month {i + 1}
                    </option>
                  ))}
                </Select>
              </FormField>
              <FormField id="org-currency" label="Default Currency" required>
                <Input id="org-currency" required value={currency} onChange={(e) => setCurrency(e.target.value)} />
              </FormField>
              <FormField id="org-locale" label="Locale" required>
                <Input id="org-locale" required value={locale} onChange={(e) => setLocale(e.target.value)} />
              </FormField>
              <FormField id="org-branch" label="Default Branch">
                <Select id="org-branch" value={defaultBranch} onChange={(e) => setDefaultBranch(e.target.value)}>
                  <option value="">None</option>
                  {branches.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.code} — {b.name}
                    </option>
                  ))}
                </Select>
              </FormField>
            </FormSection>

            {error ? <ErrorBanner error={error} onReload={() => void loadSettings()} /> : null}

            <div className="flex justify-end">
              <Button type="submit" variant="primary" busy={saving}>
                {saving ? "Saving..." : "Save settings"}
              </Button>
            </div>
          </form>
        )
      ) : (
        <ResourceListScreen<BranchRecord>
          embedded
          title=""
          endpoint="/tenancy/branches/"
          refreshKey={refreshKey}
          searchPlaceholder="Search branch code or name..."
          getSearchText={(r) => `${r.code} ${r.name} ${r.state_code ?? ""}`}
          emptyTitle="No branches yet"
          emptyDescription="Create branches to scope users, warehouses, orders, and legal documents."
          emptyActionLabel="New branch"
          onEmptyAction={() => {
            setEditingBranch(null);
            setBranchOpen(true);
          }}
          columns={[
            { key: "code", header: "Code", render: (r) => <span className="font-medium text-ink">{r.code}</span> },
            { key: "name", header: "Name", render: (r) => r.name },
            { key: "state", header: "State Code", render: (r) => r.state_code || "—" },
            { key: "version", header: "Version", render: (r) => <span className="tabular-nums">v{r.version}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "ACTIVE" : "INACTIVE"} /> },
            {
              key: "actions",
              header: "",
              align: "right",
              render: (r) => (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    setEditingBranch(r);
                    setBranchOpen(true);
                  }}
                >
                  <IconEdit className="h-3.5 w-3.5" />
                  Edit
                </Button>
              ),
            },
          ]}
        />
      )}

      <EntityFormModal
        open={branchOpen}
        title={editingBranch ? `Edit branch ${editingBranch.code}` : "Create branch"}
        submitLabel={editingBranch ? "Save changes" : "Create branch"}
        fields={[
          { name: "code", label: "Code", type: "text", required: true, placeholder: "BLR-HQ" },
          { name: "name", label: "Name", type: "text", required: true },
          { name: "state_code", label: "State Code", type: "text", placeholder: "29" },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={
          editingBranch
            ? { code: editingBranch.code, name: editingBranch.name, state_code: editingBranch.state_code ?? "", is_active: editingBranch.is_active }
            : { code: "", name: "", state_code: "", is_active: true }
        }
        onClose={() => {
          setBranchOpen(false);
          setEditingBranch(null);
        }}
        onSubmit={handleSaveBranch}
      />
    </div>
  );
}
