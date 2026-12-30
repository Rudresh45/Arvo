// page.tsx - Customers master with create, versioned editing, contacts, and addresses drawer.
"use client";

import { useEffect, useState } from "react";
import { Modal } from "@/components/feedback/Modal";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { Button } from "@/components/ui/Button";
import { IconEdit, IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type { CustomerRecord, PaginatedResponse, PartyAddressRecord, PartyContactRecord, PriceListRecord } from "@/lib/api/types";

export default function CustomersPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [priceLists, setPriceLists] = useState<PriceListRecord[]>([]);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<CustomerRecord | null>(null);
  const [selected, setSelected] = useState<CustomerRecord | null>(null);
  const [contacts, setContacts] = useState<PartyContactRecord[]>([]);
  const [addresses, setAddresses] = useState<PartyAddressRecord[]>([]);
  const [contactOpen, setContactOpen] = useState(false);
  const [addressOpen, setAddressOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void apiRequest<PaginatedResponse<PriceListRecord>>("/masters/price-lists/?limit=200")
      .then((res) => setPriceLists(res.results))
      .catch(() => setPriceLists([]));
  }, []);

  async function openDrawer(customer: CustomerRecord) {
    setSelected(customer);
    const [cRes, aRes] = await Promise.allSettled([
      apiRequest<PaginatedResponse<PartyContactRecord>>("/masters/customer-contacts/?limit=200"),
      apiRequest<PaginatedResponse<PartyAddressRecord>>("/masters/customer-addresses/?limit=200"),
    ]);
    setContacts(cRes.status === "fulfilled" ? cRes.value.results.filter((c) => c.customer === customer.id) : []);
    setAddresses(aRes.status === "fulfilled" ? aRes.value.results.filter((a) => a.customer === customer.id) : []);
  }

  async function handleSave(values: Record<string, string | boolean>) {
    const payload: Record<string, unknown> = {
      code: String(values.code).trim(),
      name: String(values.name).trim(),
      legal_name: String(values.legal_name || ""),
      gstin: values.gstin ? String(values.gstin).trim().toUpperCase() : null,
      payment_terms_days: Number(values.payment_terms_days || 0),
      credit_limit: values.credit_limit ? String(values.credit_limit) : null,
      price_list: values.price_list || null,
      email: String(values.email || ""),
      phone: String(values.phone || ""),
      is_active: Boolean(values.is_active),
    };
    if (editing) {
      await apiRequest(`/masters/customers/${editing.id}/`, { method: "PATCH", body: { ...payload, version: editing.version } });
      notify({ tone: "success", title: "Customer updated" });
    } else {
      await apiRequest("/masters/customers/", { method: "POST", body: payload });
      notify({ tone: "success", title: "Customer created" });
    }
    setEditing(null);
    setRefreshKey((k) => k + 1);
  }

  async function handleAddContact(values: Record<string, string | boolean>) {
    if (!selected) return;
    await apiRequest("/masters/customer-contacts/", {
      method: "POST",
      body: {
        customer: selected.id,
        name: String(values.name).trim(),
        designation: String(values.designation || ""),
        email: String(values.email || ""),
        phone: String(values.phone || ""),
        is_primary: Boolean(values.is_primary),
        is_active: true,
      },
    });
    notify({ tone: "success", title: "Contact added" });
    await openDrawer(selected);
  }

  async function handleAddAddress(values: Record<string, string | boolean>) {
    if (!selected) return;
    await apiRequest("/masters/customer-addresses/", {
      method: "POST",
      body: {
        customer: selected.id,
        address_type: String(values.address_type),
        line1: String(values.line1).trim(),
        line2: String(values.line2 || ""),
        city: String(values.city).trim(),
        state_code: String(values.state_code).trim(),
        postal_code: String(values.postal_code).trim(),
        country: String(values.country || "IN"),
        gstin: values.gstin ? String(values.gstin).trim().toUpperCase() : null,
        is_default: Boolean(values.is_default),
      },
    });
    notify({ tone: "success", title: "Address added" });
    await openDrawer(selected);
  }

  return (
    <>
      <ResourceListScreen<CustomerRecord>
        title="Customers"
        description="Manage customer accounts, credit limits, GSTIN details, contacts, and addresses."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Customers" }]}
        endpoint="/masters/customers/"
        refreshKey={refreshKey}
        searchPlaceholder="Search customer code, name, or GSTIN..."
        getSearchText={(r) => `${r.code} ${r.name} ${r.gstin ?? ""} ${r.email}`}
        emptyTitle="No customers yet"
        emptyDescription="Add customers before raising quotations, sales orders, or invoices."
        emptyActionLabel="New customer"
        onEmptyAction={() => {
          setEditing(null);
          setFormOpen(true);
        }}
        onRowClick={(row) => void openDrawer(row)}
        headerAction={
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              setEditing(null);
              setFormOpen(true);
            }}
          >
            <IconPlus className="h-3.5 w-3.5" />
            New customer
          </Button>
        }
        columns={[
          { key: "code", header: "Code", render: (r) => <span className="font-medium text-accent">{r.code}</span> },
          { key: "name", header: "Name", render: (r) => r.name },
          { key: "gstin", header: "GSTIN", render: (r) => <span className="font-mono text-xs">{r.gstin || "—"}</span> },
          { key: "terms", header: "Terms", render: (r) => `${r.payment_terms_days}d` },
          { key: "credit", header: "Credit Limit", align: "right", render: (r) => (r.credit_limit ? <MoneyText value={r.credit_limit} /> : "—") },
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
                  setEditing(r);
                  setFormOpen(true);
                }}
              >
                <IconEdit className="h-3.5 w-3.5" />
                Edit
              </Button>
            ),
          },
        ]}
      />

      <EntityFormModal
        open={formOpen}
        title={editing ? `Edit customer ${editing.code}` : "Create customer"}
        submitLabel={editing ? "Save changes" : "Create customer"}
        size="lg"
        fields={[
          { name: "code", label: "Code", type: "text", required: true },
          { name: "name", label: "Display Name", type: "text", required: true },
          { name: "legal_name", label: "Legal Name", type: "text" },
          { name: "gstin", label: "GSTIN", type: "text" },
          { name: "payment_terms_days", label: "Payment Terms (days)", type: "number" },
          { name: "credit_limit", label: "Credit Limit (INR)", type: "number", step: "0.01" },
          { name: "price_list", label: "Price List", type: "select", options: priceLists.map((p) => ({ value: p.id, label: `${p.code} — ${p.name}` })) },
          { name: "email", label: "Email", type: "email" },
          { name: "phone", label: "Phone", type: "text" },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={
          editing
            ? {
                code: editing.code,
                name: editing.name,
                legal_name: editing.legal_name,
                gstin: editing.gstin ?? "",
                payment_terms_days: String(editing.payment_terms_days),
                credit_limit: editing.credit_limit ?? "",
                price_list: editing.price_list ?? "",
                email: editing.email,
                phone: editing.phone,
                is_active: editing.is_active,
              }
            : { code: "", name: "", legal_name: "", gstin: "", payment_terms_days: "30", credit_limit: "", price_list: "", email: "", phone: "", is_active: true }
        }
        onClose={() => {
          setFormOpen(false);
          setEditing(null);
        }}
        onSubmit={handleSave}
      />

      <Modal open={selected !== null} variant="drawer" size="lg" title={selected ? `${selected.code} — ${selected.name}` : "Customer"} description="Contacts and registered addresses" onClose={() => setSelected(null)}>
        {selected ? (
          <div className="flex flex-col gap-5">
            <div className="grid grid-cols-2 gap-3 rounded-[8px] border border-line bg-canvas p-3 text-xs">
              <div><span className="text-muted">Legal Name:</span> <span className="font-medium text-ink">{selected.legal_name || "—"}</span></div>
              <div><span className="text-muted">GSTIN:</span> <span className="font-mono text-ink">{selected.gstin || "—"}</span></div>
              <div><span className="text-muted">Email:</span> <span className="text-ink">{selected.email || "—"}</span></div>
              <div><span className="text-muted">Phone:</span> <span className="text-ink">{selected.phone || "—"}</span></div>
            </div>

            <div>
              <div className="mb-2 flex items-center justify-between">
                <h3 className="text-sm font-semibold text-ink">Contacts ({contacts.length})</h3>
                <Button variant="secondary" size="sm" onClick={() => setContactOpen(true)}><IconPlus className="h-3.5 w-3.5" />Add contact</Button>
              </div>
              {contacts.length === 0 ? (
                <p className="rounded-[6px] border border-dashed border-line p-3 text-xs text-muted">No contacts added.</p>
              ) : (
                <ul className="divide-y divide-line rounded-[8px] border border-line">
                  {contacts.map((c) => (
                    <li key={c.id} className="flex items-center justify-between gap-3 px-3 py-2.5 text-xs">
                      <div>
                        <p className="font-medium text-ink">{c.name} {c.designation ? `· ${c.designation}` : ""}</p>
                        <p className="text-muted">{c.email || "—"} {c.phone ? `· ${c.phone}` : ""}</p>
                      </div>
                      {c.is_primary ? <StatusBadge status="ACTIVE" label="Primary" /> : null}
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <div className="mb-2 flex items-center justify-between">
                <h3 className="text-sm font-semibold text-ink">Addresses ({addresses.length})</h3>
                <Button variant="secondary" size="sm" onClick={() => setAddressOpen(true)}><IconPlus className="h-3.5 w-3.5" />Add address</Button>
              </div>
              {addresses.length === 0 ? (
                <p className="rounded-[6px] border border-dashed border-line p-3 text-xs text-muted">No addresses added.</p>
              ) : (
                <ul className="divide-y divide-line rounded-[8px] border border-line">
                  {addresses.map((a) => (
                    <li key={a.id} className="px-3 py-2.5 text-xs">
                      <div className="flex items-center gap-2">
                        <StatusBadge status={a.address_type} />
                        {a.is_default ? <span className="text-[11px] font-medium text-accent">Default</span> : null}
                      </div>
                      <p className="mt-1 text-ink">{a.line1}{a.line2 ? `, ${a.line2}` : ""}, {a.city} — {a.postal_code} ({a.state_code})</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        ) : null}
      </Modal>

      <EntityFormModal
        open={contactOpen}
        title="Add customer contact"
        submitLabel="Add contact"
        fields={[
          { name: "name", label: "Name", type: "text", required: true },
          { name: "designation", label: "Designation", type: "text" },
          { name: "email", label: "Email", type: "email" },
          { name: "phone", label: "Phone", type: "text" },
          { name: "is_primary", label: "Primary contact", type: "checkbox" },
        ]}
        initialValues={{ name: "", designation: "", email: "", phone: "", is_primary: false }}
        onClose={() => setContactOpen(false)}
        onSubmit={handleAddContact}
      />

      <EntityFormModal
        open={addressOpen}
        title="Add customer address"
        submitLabel="Add address"
        size="lg"
        fields={[
          { name: "address_type", label: "Type", type: "select", required: true, options: [{ value: "BILLING", label: "Billing" }, { value: "SHIPPING", label: "Shipping" }] },
          { name: "line1", label: "Address Line 1", type: "text", required: true },
          { name: "line2", label: "Address Line 2", type: "text" },
          { name: "city", label: "City", type: "text", required: true },
          { name: "state_code", label: "State Code", type: "text", required: true, placeholder: "29" },
          { name: "postal_code", label: "Postal Code", type: "text", required: true },
          { name: "country", label: "Country", type: "text" },
          { name: "gstin", label: "Branch GSTIN", type: "text" },
          { name: "is_default", label: "Default address", type: "checkbox" },
        ]}
        initialValues={{ address_type: "BILLING", line1: "", line2: "", city: "", state_code: "", postal_code: "", country: "IN", gstin: "", is_default: false }}
        onClose={() => setAddressOpen(false)}
        onSubmit={handleAddAddress}
      />
    </>
  );
}
