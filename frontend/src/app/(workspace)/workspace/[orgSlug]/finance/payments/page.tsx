// page.tsx - Displays server-paginated payments and open AR/AP items from the live API.
"use client";

import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { OpenItemRecord, PaymentRecord } from "@/lib/api/types";

export default function PaymentsPage() {
  return (
    <div className="flex flex-col gap-8">
      <ResourceListScreen<PaymentRecord>
        title="Payments"
        endpoint="/finance/payments/"
        emptyTitle="No payments yet"
        emptyDescription="Inbound customer receipts and outbound supplier payments appear here."
        columns={[
          { key: "number", header: "Payment", render: (row) => row.number ?? row.id.slice(0, 8) },
          { key: "direction", header: "Direction", render: (row) => row.direction },
          { key: "method", header: "Method", render: (row) => row.payment_method },
          { key: "value_date", header: "Value date", render: (row) => row.value_date },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
          { key: "amount", header: "Amount", align: "right", render: (row) => <MoneyText value={row.amount} /> },
        ]}
      />
      <ResourceListScreen<OpenItemRecord>
        title="Open items"
        endpoint="/finance/open-items/"
        emptyTitle="No open items"
        emptyDescription="Posted invoices and supplier bills create AR/AP open items."
        columns={[
          { key: "direction", header: "Type", render: (row) => row.direction },
          { key: "due", header: "Due date", render: (row) => row.due_date },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
          { key: "orig", header: "Original", align: "right", render: (row) => <MoneyText value={row.original_amount} /> },
          { key: "out", header: "Outstanding", align: "right", render: (row) => <MoneyText value={row.outstanding_amount} /> },
        ]}
      />
    </div>
  );
}
