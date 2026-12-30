// page.tsx - In-app notifications inbox and notification preference manager backed by operations API.
"use client";

import { useState } from "react";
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
import type { NotificationPreferenceRecord, NotificationRecord } from "@/lib/api/types";

type NotifTab = "inbox" | "preferences";

export default function NotificationsPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [tab, setTab] = useState<NotifTab>("inbox");
  const [prefOpen, setPrefOpen] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  async function markRead(id: string) {
    setError(null);
    try {
      await apiRequest(`/operations/notifications/${id}/read/`, { method: "POST", body: {} });
      notify({ tone: "success", title: "Marked as read" });
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(toApiError(err, "Could not update notification."));
    }
  }

  async function handleCreatePref(values: Record<string, string | boolean>) {
    await apiRequest("/operations/notification-preferences/", {
      method: "POST",
      body: {
        event_kind: String(values.event_kind).trim().toUpperCase(),
        channel: String(values.channel).trim().toUpperCase(),
        enabled: Boolean(values.enabled),
      },
    });
    notify({ tone: "success", title: "Preference saved" });
    setRefreshKey((k) => k + 1);
  }

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Notifications"
        description="Review system alerts, workflow notifications, and delivery channel preferences."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Notifications" }]}
        action={
          tab === "preferences" ? (
            <Button variant="primary" size="sm" onClick={() => setPrefOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              Add preference
            </Button>
          ) : null
        }
      />

      {error ? <ErrorBanner error={error} /> : null}

      <Tabs<NotifTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Notification sections"
        tabs={[
          { id: "inbox", label: "Inbox" },
          { id: "preferences", label: "Preferences" },
        ]}
      />

      {tab === "inbox" ? (
        <ResourceListScreen<NotificationRecord>
          embedded
          title=""
          endpoint="/operations/notifications/"
          refreshKey={refreshKey}
          searchPlaceholder="Search notification title or message..."
          getSearchText={(r) => `${r.title} ${r.message} ${r.kind}`}
          emptyTitle="No notifications"
          emptyDescription="Approval requests, security events, and workflow alerts appear here."
          columns={[
            {
              key: "title",
              header: "Notification",
              render: (r) => (
                <div className="max-w-md">
                  <p className={`text-sm ${r.read_at ? "font-normal text-ink" : "font-semibold text-ink"}`}>{r.title}</p>
                  <p className="truncate text-xs text-muted">{r.message}</p>
                </div>
              ),
            },
            { key: "kind", header: "Kind", render: (r) => r.kind },
            { key: "status", header: "State", render: (r) => <StatusBadge status={r.read_at ? "COMPLETED" : "PENDING"} label={r.read_at ? "Read" : "Unread"} /> },
            { key: "at", header: "Received", render: (r) => <span className="tabular-nums text-xs">{r.created_at.replace("T", " ").slice(0, 16)}</span> },
            {
              key: "actions",
              header: "",
              align: "right",
              render: (r) =>
                !r.read_at ? (
                  <Button variant="secondary" size="sm" onClick={() => void markRead(r.id)}>
                    Mark read
                  </Button>
                ) : null,
            },
          ]}
        />
      ) : (
        <ResourceListScreen<NotificationPreferenceRecord>
          embedded
          title=""
          endpoint="/operations/notification-preferences/"
          refreshKey={refreshKey}
          emptyTitle="No preferences configured"
          emptyDescription="Configure event kind and channel preferences for your membership."
          emptyActionLabel="Add preference"
          onEmptyAction={() => setPrefOpen(true)}
          columns={[
            { key: "kind", header: "Event Kind", render: (r) => <span className="font-medium text-ink">{r.event_kind}</span> },
            { key: "channel", header: "Channel", render: (r) => r.channel },
            { key: "enabled", header: "Status", render: (r) => <StatusBadge status={r.enabled ? "ACTIVE" : "INACTIVE"} label={r.enabled ? "Enabled" : "Disabled"} /> },
          ]}
        />
      )}

      <EntityFormModal
        open={prefOpen}
        title="Add notification preference"
        submitLabel="Save preference"
        fields={[
          { name: "event_kind", label: "Event kind", type: "text", required: true, placeholder: "APPROVAL_REQUESTED" },
          { name: "channel", label: "Channel", type: "select", required: true, options: [{ value: "IN_APP", label: "In-app" }, { value: "EMAIL", label: "Email" }] },
          { name: "enabled", label: "Enabled", type: "checkbox" },
        ]}
        initialValues={{ event_kind: "APPROVAL_REQUESTED", channel: "IN_APP", enabled: true }}
        onClose={() => setPrefOpen(false)}
        onSubmit={handleCreatePref}
      />
    </div>
  );
}
