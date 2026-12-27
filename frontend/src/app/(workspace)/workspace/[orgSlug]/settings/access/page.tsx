// page.tsx - Displays tenant roles and append-only audit log entries for access governance.
"use client";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";

interface RoleRow {
  id: string;
  code: string;
  name: string;
  is_system: boolean;
  is_active: boolean;
}

interface AuditRow {
  id: string;
  action: string;
  target_type: string;
  target_id: string;
  created_at: string;
}

export default function AccessSettingsPage() {
  return (
    <div className="flex flex-col gap-8">
      <ResourceListScreen<RoleRow>
        title="Access & roles"
        endpoint="/access/roles/"
        emptyTitle="No roles yet"
        emptyDescription="Configure tenant roles and location-scoped grants."
        columns={[
          { key: "code", header: "Code", render: (row) => <span className="font-medium">{row.code}</span> },
          { key: "name", header: "Name", render: (row) => row.name },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} /> },
        ]}
      />
      <ResourceListScreen<AuditRow>
        title="Audit log"
        endpoint="/access/audit-logs/"
        emptyTitle="No audit events yet"
        emptyDescription="Immutable security and write events appear here."
        columns={[
          { key: "action", header: "Action", render: (row) => <span className="font-medium">{row.action}</span> },
          { key: "target", header: "Target", render: (row) => `${row.target_type}:${row.target_id.slice(0, 8)}` },
          { key: "created_at", header: "Timestamp", render: (row) => row.created_at },
        ]}
      />
    </div>
  );
}
