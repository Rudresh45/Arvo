// page.tsx - Tabbed payments, open items, and read-only allocations hub with policy gate notice.
"use client";

import { useEffect, useState } from "react";
import { UnavailableNotice } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type {
  AccountRecord,
  CustomerRecord,
  OpenItemRecord,
  PaginatedResponse,
  PaymentAllocationRecord,
  PaymentRecord,
  SupplierRecord,
} from "@/lib/api/types";

type PaymentTab = "payments" | "open_items" | "allocations";

export default function PaymentsPage() {
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [tab, setTab] = useState<PaymentTab>("payments");
  const [directionFilter, setDirectionFilter] = useState<"" | "AR" | "AP">("");
  const [accounts, setAccounts] = useState<AccountRecord[]>([]);
  const [customers, setCustomers] = useState<CustomerRecord[]>([]);
  const [suppliers, setSuppliers] = useState<SupplierRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void Promise.allSettled([
      apiRequest<PaginatedResponse<AccountRecord>>("/finance/accounts/?limit=200"),
      apiRequest<PaginatedResponse<CustomerRecord>>("/masters/customers/?limit=200"),
      apiRequest<PaginatedResponse<SupplierRecord>>("/masters/suppliers/?limit=200"),
    ]).then(([accRes, custRes, supRes]) => {
      if (accRes.status === "fulfilled") setAccounts(accRes.value.results);
      if (custRes.status === "fulfilled") setCustomers(custRes.value.results);
      if (supRes.status === "fulfilled") setSuppliers(supRes.value.results);
    });
  }, []);

  const customerMap = new Map(customers.map((c) => [c.id, c.name]));
  const supplierMap = new Map(suppliers.map((s) => [s.id, s.name]));
  const today = new Date().toISOString().slice(0, 10);

  async function handleCreate(values: Record<string, string | boolean>) {
    const payload: Record<string, unknown> = {
      branch: values.branch,
      configuration: activeConfigId,
      direction: values.direction,
      document_date: values.document_date,
      value_date: values.value_date,
      currency: "INR",
      cash_bank_account: values.cash_bank_account,
      amount: String(values.amount),
      payment_method: String(values.payment_method).trim().toUpperCase(),
      external_ref: String(values.external_ref || ""),
    };
    if (values.direction === "INBOUND" && values.customer) payload.customer = values.customer;
    if (values.direction === "OUTBOUND" && values.supplier) payload.supplier = values.supplier;
    const created = await apiRequest<PaymentRecord>("/finance/payments/", { method: "POST", body: payload });
    notify({ tone: "success", title: "Draft payment recorded", description: created.number ?? created.id.slice(0, 8) });
    setRefreshKey((k) => k + 1);
  }

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Payments & Open Items"
        description="Track inbound receipts, outbound supplier payments, open AR/AP items, and allocation history."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Payments" }]}
        action={
          tab === "payments" ? (
            <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              Record payment
            </Button>
          ) : null
        }
      />

      <Tabs<PaymentTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Payments sections"
        tabs={[
          { id: "payments", label: "Payments" },
          { id: "open_items", label: "Open Items" },
          { id: "allocations", label: "Allocations" },
        ]}
      />

      {tab === "payments" ? (
        <ResourceListScreen<PaymentRecord>
          embedded
          title=""
          endpoint="/finance/payments/"
          refreshKey={refreshKey}
          searchPlaceholder="Search payment number or reference..."
          getSearchText={(r) => `${r.number ?? r.id} ${r.external_ref ?? ""} ${r.payment_method}`}
          statusOptions={["DRAFT", "APPROVED", "POSTED", "CANCELLED"]}
          getStatus={(r) => r.status}
          filterPredicate={(r) => !activeBranchId || r.branch === activeBranchId}
          emptyTitle="No payments recorded"
          emptyDescription="Draft inbound customer receipts and outbound supplier payments appear here."
          emptyActionLabel="Record payment"
          onEmptyAction={() => setCreateOpen(true)}
          columns={[
            { key: "number", header: "Payment", render: (r) => <span className="font-medium text-ink">{r.number ?? r.id.slice(0, 8)}</span> },
            { key: "direction", header: "Direction", render: (r) => <StatusBadge status={r.direction} /> },
            {
              key: "party",
              header: "Counterparty",
              render: (r) => (r.customer ? customerMap.get(r.customer) ?? r.customer.slice(0, 8) : r.supplier ? supplierMap.get(r.supplier) ?? r.supplier.slice(0, 8) : "—"),
            },
            { key: "method", header: "Method", render: (r) => r.payment_method },
            { key: "value_date", header: "Value date", render: (r) => <span className="tabular-nums">{r.value_date}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
            { key: "amount", header: "Amount", align: "right", render: (r) => <MoneyText value={r.amount} className="font-medium" /> },
          ]}
        />
      ) : null}

      {tab === "open_items" ? (
        <ResourceListScreen<OpenItemRecord>
          embedded
          title=""
          endpoint={directionFilter ? `/finance/open-items/?direction=${directionFilter}` : "/finance/open-items/"}
          statusOptions={["OPEN", "PARTIAL", "SETTLED"]}
          getStatus={(r) => r.status}
          toolbarExtra={
            <select
              value={directionFilter}
              onChange={(e) => setDirectionFilter(e.target.value as "" | "AR" | "AP")}
              aria-label="Filter by AR or AP"
              className="h-[36px] rounded-[6px] border border-control bg-surface px-2.5 text-xs text-ink focus:border-accent"
            >
              <option value="">All types (AR & AP)</option>
              <option value="AR">Receivables (AR)</option>
              <option value="AP">Payables (AP)</option>
            </select>
          }
          emptyTitle="No open items"
          emptyDescription="Posted invoices and supplier bills generate AR/AP open items."
          columns={[
            { key: "direction", header: "Type", render: (r) => <StatusBadge status={r.direction} /> },
            {
              key: "party",
              header: "Counterparty",
              render: (r) => (r.customer ? customerMap.get(r.customer) ?? r.customer.slice(0, 8) : r.supplier ? supplierMap.get(r.supplier) ?? r.supplier.slice(0, 8) : "—"),
            },
            { key: "issue", header: "Issue Date", render: (r) => <span className="tabular-nums">{r.issue_date}</span> },
            { key: "due", header: "Due Date", render: (r) => <span className="tabular-nums">{r.due_date}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
            { key: "orig", header: "Original", align: "right", render: (r) => <MoneyText value={r.original_amount} /> },
            { key: "out", header: "Outstanding", align: "right", render: (r) => <MoneyText value={r.outstanding_amount} className="font-medium" /> },
          ]}
        />
      ) : null}

      {tab === "allocations" ? (
        <div className="flex flex-col gap-4">
          <UnavailableNotice
            title="Payment allocation gated on M0-003 accounting policy"
            description="Interactive allocation (POST /api/v1/finance/payment-allocations/allocate/) is blocked by the backend until CA-approved GL posting and payment-posting commands are enabled together."
          />
          <ResourceListScreen<PaymentAllocationRecord>
            embedded
            title=""
            endpoint="/finance/payment-allocations/"
            emptyTitle="No allocations yet"
            emptyDescription="Posted payment allocations against open AR/AP items will appear here."
            columns={[
              { key: "date", header: "Allocation Date", render: (r) => <span className="tabular-nums">{r.allocation_date}</span> },
              { key: "action", header: "Action", render: (r) => <StatusBadge status={r.action} /> },
              { key: "payment", header: "Payment", render: (r) => r.payment.slice(0, 8) },
              { key: "item", header: "Open Item", render: (r) => r.open_item.slice(0, 8) },
              { key: "amount", header: "Amount", align: "right", render: (r) => <MoneyText value={r.amount} className="font-medium" /> },
            ]}
          />
        </div>
      ) : null}

      <EntityFormModal
        open={createOpen}
        title="Record draft payment"
        description="Creates a draft payment record. Posting and open-item allocation remain gated on M0-003 approval."
        submitLabel="Save draft"
        size="lg"
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "direction", label: "Direction", type: "select", required: true, options: [{ value: "INBOUND", label: "Inbound (Customer receipt)" }, { value: "OUTBOUND", label: "Outbound (Supplier payment)" }] },
          { name: "customer", label: "Customer (for Inbound)", type: "select", options: customers.map((c) => ({ value: c.id, label: `${c.code} — ${c.name}` })) },
          { name: "supplier", label: "Supplier (for Outbound)", type: "select", options: suppliers.map((s) => ({ value: s.id, label: `${s.code} — ${s.name}` })) },
          { name: "cash_bank_account", label: "Cash / Bank Account", type: "select", required: true, options: accounts.filter((a) => a.posting_allowed).map((a) => ({ value: a.id, label: `${a.code} — ${a.name}` })) },
          { name: "amount", label: "Amount (INR)", type: "number", step: "0.01", required: true },
          { name: "payment_method", label: "Method", type: "text", required: true, placeholder: "BANK_TRANSFER" },
          { name: "external_ref", label: "Reference / UTR", type: "text" },
          { name: "document_date", label: "Document Date", type: "date", required: true },
          { name: "value_date", label: "Value Date", type: "date", required: true },
        ]}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          direction: "INBOUND",
          customer: "",
          supplier: "",
          cash_bank_account: accounts.find((a) => a.posting_allowed)?.id || "",
          amount: "0.00",
          payment_method: "BANK_TRANSFER",
          external_ref: "",
          document_date: today,
          value_date: today,
        }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />
    </div>
  );
}
