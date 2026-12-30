// page.tsx - Access control hub covering memberships, roles, scoped grants, audit logs, and invitations.
"use client";

import { useEffect, useState } from "react";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner, UnavailableNotice } from "@/components/feedback/Feedback";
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
  AuditLogRecord,
  InvitationRecord,
  MembershipRecord,
  PaginatedResponse,
  RoleRecord,
  UserRoleRecord,
  WarehouseRecord,
} from "@/lib/api/types";

type AccessTab = "memberships" | "roles" | "grants" | "audit" | "invitations";

export default function AccessSettingsPage() {
  const { notify } = useToast();
  const { basePath, branches } = useWorkspace();
  const [tab, setTab] = useState<AccessTab>("roles");
  const [memberships, setMemberships] = useState<MembershipRecord[]>([]);
  const [roles, setRoles] = useState<RoleRecord[]>([]);
  const [warehouses, setWarehouses] = useState<WarehouseRecord[]>([]);
  const [roleOpen, setRoleOpen] = useState(false);
  const [grantOpen, setGrantOpen] = useState(false);
  const [revokeTarget, setRevokeTarget] = useState<UserRoleRecord | null>(null);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void Promise.allSettled([
      apiRequest<PaginatedResponse<MembershipRecord>>("/tenancy/memberships/?limit=200"),
      apiRequest<PaginatedResponse<RoleRecord>>("/access/roles/?limit=200"),
      apiRequest<PaginatedResponse<WarehouseRecord>>("/tenancy/warehouses/?limit=200"),
    ]).then(([mRes, rRes, wRes]) => {
      if (mRes.status === "fulfilled") setMemberships(mRes.value.results);
      if (rRes.status === "fulfilled") setRoles(rRes.value.results);
      if (wRes.status === "fulfilled") setWarehouses(wRes.value.results);
    });
  }, [refreshKey]);

  const roleMap = new Map(roles.map((r) => [r.id, `${r.code} — ${r.name}`]));
  const memberMap = new Map(memberships.map((m) => [m.id, m.staff_username || m.user.slice(0, 8)]));
  const branchMap = new Map(branches.map((b) => [b.id, b.name]));
  const warehouseMap = new Map(warehouses.map((w) => [w.id, w.name]));

  async function handleCreateRole(values: Record<string, string | boolean>) {
    await apiRequest("/access/roles/", {
      method: "POST",
      body: {
        code: String(values.code).trim().toUpperCase(),
        name: String(values.name).trim(),
        description: String(values.description || ""),
        is_active: Boolean(values.is_active),
      },
    });
    notify({ tone: "success", title: "Role created" });
    setRefreshKey((k) => k + 1);
  }

  async function handleGrantRole(values: Record<string, string | boolean>) {
    const scope = String(values.scope_type);
    const payload: Record<string, unknown> = {
      membership: values.membership,
      role: values.role,
      scope_type: scope,
      branch: scope === "BRANCH" || scope === "WAREHOUSE" ? values.branch || null : null,
      warehouse: scope === "WAREHOUSE" ? values.warehouse || null : null,
    };
    await apiRequest("/access/user-roles/", { method: "POST", body: payload });
    notify({ tone: "success", title: "Role grant assigned" });
    setRefreshKey((k) => k + 1);
  }

  async function handleRevoke() {
    if (!revokeTarget) return;
    setBusy(true);
    setActionError(null);
    try {
      await apiRequest(`/access/user-roles/${revokeTarget.id}/revoke/`, { method: "POST", body: {} });
      notify({ tone: "success", title: "Role grant revoked" });
      setRevokeTarget(null);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setActionError(toApiError(err, "Could not revoke role grant."));
      setRevokeTarget(null);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Access, Roles & Audit"
        description="Inspect tenant memberships, manage least-privilege scoped role grants, and review immutable audit logs."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Access & Roles" }]}
        action={
          tab === "roles" ? (
            <Button variant="primary" size="sm" onClick={() => setRoleOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              New role
            </Button>
          ) : tab === "grants" ? (
            <Button variant="primary" size="sm" onClick={() => setGrantOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              Grant role
            </Button>
          ) : null
        }
      />

      {actionError ? <ErrorBanner error={actionError} /> : null}

      <Tabs<AccessTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Access governance sections"
        tabs={[
          { id: "roles", label: "Roles" },
          { id: "grants", label: "Role Grants" },
          { id: "memberships", label: "Memberships" },
          { id: "audit", label: "Audit Logs" },
          { id: "invitations", label: "Invitations" },
        ]}
      />

      {tab === "roles" ? (
        <ResourceListScreen<RoleRecord>
          embedded
          title=""
          endpoint="/access/roles/"
          refreshKey={refreshKey}
          searchPlaceholder="Search role code or name..."
          getSearchText={(r) => `${r.code} ${r.name} ${r.description}`}
          emptyTitle="No roles yet"
          emptyDescription="Create tenant roles before assigning branch or warehouse-scoped grants."
          emptyActionLabel="New role"
          onEmptyAction={() => setRoleOpen(true)}
          columns={[
            { key: "code", header: "Code", render: (r) => <span className="font-medium text-ink">{r.code}</span> },
            { key: "name", header: "Name", render: (r) => r.name },
            { key: "system", header: "Origin", render: (r) => (r.is_system ? "System" : "Custom") },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "ACTIVE" : "INACTIVE"} /> },
          ]}
        />
      ) : null}

      {tab === "grants" ? (
        <ResourceListScreen<UserRoleRecord>
          embedded
          title=""
          endpoint="/access/user-roles/"
          refreshKey={refreshKey}
          emptyTitle="No role grants"
          emptyDescription="Assign roles scoped to Organization, Branch, or Warehouse."
          emptyActionLabel="Grant role"
          onEmptyAction={() => setGrantOpen(true)}
          columns={[
            { key: "member", header: "Member", render: (r) => memberMap.get(r.membership) ?? r.membership.slice(0, 8) },
            { key: "role", header: "Role", render: (r) => roleMap.get(r.role) ?? r.role.slice(0, 8) },
            { key: "scope", header: "Scope", render: (r) => <StatusBadge status={r.scope_type} /> },
            {
              key: "target",
              header: "Location",
              render: (r) => (r.warehouse ? warehouseMap.get(r.warehouse) ?? r.warehouse.slice(0, 8) : r.branch ? branchMap.get(r.branch) ?? r.branch.slice(0, 8) : "All locations"),
            },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.revoked_at ? "REVOKED" : "ACTIVE"} /> },
            {
              key: "actions",
              header: "",
              align: "right",
              render: (r) =>
                !r.revoked_at ? (
                  <Button variant="danger" size="sm" onClick={() => setRevokeTarget(r)}>
                    Revoke
                  </Button>
                ) : (
                  <span className="text-xs text-muted">{r.revoked_at.slice(0, 10)}</span>
                ),
            },
          ]}
        />
      ) : null}

      {tab === "memberships" ? (
        <ResourceListScreen<MembershipRecord>
          embedded
          title=""
          endpoint="/tenancy/memberships/"
          refreshKey={refreshKey}
          statusOptions={["INVITED", "ACTIVE", "SUSPENDED", "REVOKED"]}
          getStatus={(r) => r.status}
          emptyTitle="No memberships"
          emptyDescription="Active and invited organization members appear here."
          columns={[
            { key: "staff", header: "Staff Username", render: (r) => r.staff_username || "Owner / email login" },
            { key: "user", header: "User ID", render: (r) => <span className="font-mono text-xs">{r.user.slice(0, 8)}</span> },
            { key: "joined", header: "Joined", render: (r) => <span className="tabular-nums">{r.joined_at ? r.joined_at.slice(0, 10) : "—"}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      ) : null}

      {tab === "audit" ? (
        <ResourceListScreen<AuditLogRecord>
          embedded
          title=""
          endpoint="/access/audit-logs/"
          searchPlaceholder="Search action or target type..."
          getSearchText={(r) => `${r.action} ${r.target_type} ${r.reason} ${r.request_id}`}
          emptyTitle="No audit events yet"
          emptyDescription="Immutable security and write events recorded by the backend appear here."
          columns={[
            { key: "action", header: "Action", render: (r) => <span className="font-medium text-ink">{r.action}</span> },
            { key: "target", header: "Target", render: (r) => `${r.target_type}:${r.target_id.slice(0, 8)}` },
            { key: "reason", header: "Reason", render: (r) => r.reason || "—" },
            { key: "req", header: "Request ID", render: (r) => <span className="font-mono text-[11px] text-muted">{r.request_id.slice(0, 8)}</span> },
            { key: "at", header: "Timestamp", render: (r) => <span className="tabular-nums text-xs">{r.created_at.replace("T", " ").slice(0, 19)}</span> },
          ]}
        />
      ) : null}

      {tab === "invitations" ? (
        <div className="flex flex-col gap-4">
          <UnavailableNotice
            title="Invitation sending and acceptance pending"
            description="Existing invitation records are read-only here until email delivery and token acceptance endpoints are added to the backend."
          />
          <ResourceListScreen<InvitationRecord>
            embedded
            title=""
            endpoint="/tenancy/invitations/"
            emptyTitle="No invitations"
            emptyDescription="No member invitations have been recorded."
            columns={[
              { key: "email", header: "Email", render: (r) => r.email || "—" },
              { key: "staff", header: "Staff Username", render: (r) => r.staff_username || "—" },
              { key: "exp", header: "Expires", render: (r) => <span className="tabular-nums">{r.expires_at.slice(0, 10)}</span> },
              { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      ) : null}

      <EntityFormModal
        open={roleOpen}
        title="Create tenant role"
        submitLabel="Create role"
        fields={[
          { name: "code", label: "Code", type: "text", required: true, placeholder: "SALES_EXEC" },
          { name: "name", label: "Name", type: "text", required: true },
          { name: "description", label: "Description", type: "textarea" },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={{ code: "", name: "", description: "", is_active: true }}
        onClose={() => setRoleOpen(false)}
        onSubmit={handleCreateRole}
      />

      <EntityFormModal
        open={grantOpen}
        title="Grant scoped role"
        description="Warehouse scope requires matching branch assignment."
        submitLabel="Grant role"
        fields={[
          { name: "membership", label: "Member", type: "select", required: true, options: memberships.map((m) => ({ value: m.id, label: m.staff_username || m.user.slice(0, 8) })) },
          { name: "role", label: "Role", type: "select", required: true, options: roles.map((r) => ({ value: r.id, label: `${r.code} — ${r.name}` })) },
          { name: "scope_type", label: "Scope", type: "select", required: true, options: [{ value: "ORG", label: "Organization-wide" }, { value: "BRANCH", label: "Branch" }, { value: "WAREHOUSE", label: "Warehouse" }] },
          { name: "branch", label: "Branch (if scoped)", type: "select", options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "warehouse", label: "Warehouse (if scoped)", type: "select", options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
        ]}
        initialValues={{ membership: memberships[0]?.id || "", role: roles[0]?.id || "", scope_type: "ORG", branch: "", warehouse: "" }}
        onClose={() => setGrantOpen(false)}
        onSubmit={handleGrantRole}
      />

      <ConfirmDialog
        open={revokeTarget !== null}
        title="Revoke role grant?"
        description="This immediately removes the scoped permissions granted to the member."
        confirmLabel="Revoke grant"
        destructive
        busy={busy}
        onConfirm={() => void handleRevoke()}
        onCancel={() => setRevokeTarget(null)}
      />
    </div>
  );
}
