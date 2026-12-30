// page.tsx - Enterprise business overview powered exclusively by live Arvo ERP API responses.
"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AgingBarChart } from "@/components/charts/AgingBarChart";
import { ErrorBanner, LoadingSkeleton, UnavailableNotice } from "@/components/feedback/Feedback";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { IconArrowRight } from "@/components/ui/Icons";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type {
  AgingReportResponse,
  ApprovalRecord,
  InvoiceRecord,
  PaginatedResponse,
  PurchaseOrderRecord,
  SalesOrderRecord,
  StockBalanceRecord,
  SupplierBillRecord,
} from "@/lib/api/types";

type RecentTab = "sales_orders" | "purchase_orders" | "invoices" | "bills";

export default function WorkspaceHomePage() {
  const router = useRouter();
  const { me, basePath, activeBranchId } = useWorkspace();
  const [arAging, setArAging] = useState<AgingReportResponse | null>(null);
  const [apAging, setApAging] = useState<AgingReportResponse | null>(null);
  const [approvals, setApprovals] = useState<ApprovalRecord[]>([]);
  const [stockRows, setStockRows] = useState<StockBalanceRecord[]>([]);
  const [stockHasMore, setStockHasMore] = useState(false);
  const [salesOrders, setSalesOrders] = useState<SalesOrderRecord[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<PurchaseOrderRecord[]>([]);
  const [invoices, setInvoices] = useState<InvoiceRecord[]>([]);
  const [bills, setBills] = useState<SupplierBillRecord[]>([]);
  const [recentTab, setRecentTab] = useState<RecentTab>("sales_orders");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (!me) {
      return;
    }
    const controller = new AbortController();
    async function load() {
      setLoading(true);
      setError(null);
      const s = controller.signal;
      const results = await Promise.allSettled([
        apiRequest<AgingReportResponse>("/finance/reports/aging/?direction=AR", { signal: s }),
        apiRequest<AgingReportResponse>("/finance/reports/aging/?direction=AP", { signal: s }),
        apiRequest<PaginatedResponse<ApprovalRecord>>("/workflow/approvals/?limit=20", { signal: s }),
        apiRequest<PaginatedResponse<StockBalanceRecord>>("/inventory/balances/?limit=50", { signal: s }),
        apiRequest<PaginatedResponse<SalesOrderRecord>>("/sales/orders/?limit=8", { signal: s }),
        apiRequest<PaginatedResponse<PurchaseOrderRecord>>("/procurement/orders/?limit=8", { signal: s }),
        apiRequest<PaginatedResponse<InvoiceRecord>>("/finance/invoices/?limit=8", { signal: s }),
        apiRequest<PaginatedResponse<SupplierBillRecord>>("/finance/supplier-bills/?limit=8", { signal: s }),
      ]);
      for (const r of results) {
        if (r.status === "rejected") {
          if (r.reason instanceof DOMException && r.reason.name === "AbortError") {
            return;
          }
          const apiErr = toApiError(r.reason, "Could not load workspace summary.");
          if (apiErr.status === 401) {
            router.replace("/login");
            return;
          }
          if (apiErr.status !== 403 && apiErr.status !== 404) {
            setError(apiErr);
          }
        }
      }
      if (results[0].status === "fulfilled") setArAging(results[0].value);
      if (results[1].status === "fulfilled") setApAging(results[1].value);
      if (results[2].status === "fulfilled") setApprovals(results[2].value.results);
      if (results[3].status === "fulfilled") {
        setStockRows(results[3].value.results);
        setStockHasMore(results[3].value.has_more);
      }
      if (results[4].status === "fulfilled") setSalesOrders(results[4].value.results);
      if (results[5].status === "fulfilled") setPurchaseOrders(results[5].value.results);
      if (results[6].status === "fulfilled") setInvoices(results[6].value.results);
      if (results[7].status === "fulfilled") setBills(results[7].value.results);
      setLoading(false);
    }
    void load();
    return () => controller.abort();
  }, [me, router]);

  const byBranch = <T extends { branch: string }>(rows: T[]) =>
    activeBranchId ? rows.filter((r) => r.branch === activeBranchId) : rows;
  const pendingApprovals = approvals.filter((a) => a.state === "PENDING");
  const visibleSOs = byBranch(salesOrders);
  const visiblePOs = byBranch(purchaseOrders);
  const visibleInvoices = byBranch(invoices);
  const visibleBills = byBranch(bills);

  return (
    <section className="flex flex-col gap-5">
      <PageHeader
        title={me ? `Overview` : "Workspace"}
        description={me ? `Signed in as ${me.display_name}. Live figures from verified ERP records.` : undefined}
        action={
          <div className="flex flex-wrap gap-2">
            <Link
              href={`${basePath}/sales/orders`}
              className="inline-flex min-h-[34px] items-center rounded-[6px] border border-control bg-surface px-3 text-xs font-medium text-ink hover:bg-subtle"
            >
              Sales orders
            </Link>
            <Link
              href={`${basePath}/purchases/orders`}
              className="inline-flex min-h-[34px] items-center rounded-[6px] border border-accent bg-accent px-3 text-xs font-medium text-surface hover:bg-accent-hover"
            >
              Purchase orders
            </Link>
          </div>
        }
      />

      {loading ? (
        <LoadingSkeleton rows={6} />
      ) : error ? (
        <ErrorBanner error={error} />
      ) : (
        <>
          <div className="grid grid-cols-1 overflow-hidden rounded-[8px] border border-line bg-surface sm:grid-cols-2 lg:grid-cols-4">
            <Link href={`${basePath}/reports`} className="border-b border-line p-4 transition-colors hover:bg-subtle/40 sm:border-r lg:border-b-0">
              <p className="text-[11px] font-semibold tracking-wider text-muted uppercase">Receivables Open</p>
              <p className="mt-2 text-xl font-semibold text-ink tabular-nums">
                {arAging ? <MoneyText value={arAging.total_outstanding} /> : <span className="text-sm font-normal text-muted">No access</span>}
              </p>
              <p className="mt-1 text-xs text-muted">{arAging ? `As of ${arAging.as_of}` : "Requires finance report permission"}</p>
            </Link>

            <Link href={`${basePath}/reports`} className="border-b border-line p-4 transition-colors hover:bg-subtle/40 lg:border-r lg:border-b-0">
              <p className="text-[11px] font-semibold tracking-wider text-muted uppercase">Payables Open</p>
              <p className="mt-2 text-xl font-semibold text-ink tabular-nums">
                {apAging ? <MoneyText value={apAging.total_outstanding} /> : <span className="text-sm font-normal text-muted">No access</span>}
              </p>
              <p className="mt-1 text-xs text-muted">{apAging ? `As of ${apAging.as_of}` : "Requires finance report permission"}</p>
            </Link>

            <Link href={`${basePath}/approvals`} className="border-b border-line p-4 transition-colors hover:bg-subtle/40 sm:border-r sm:border-b-0">
              <p className="text-[11px] font-semibold tracking-wider text-muted uppercase">Pending Approvals</p>
              <p className="mt-2 text-xl font-semibold text-ink tabular-nums">{pendingApprovals.length}</p>
              <p className="mt-1 text-xs text-muted">From latest 20 requests</p>
            </Link>

            <Link href={`${basePath}/inventory`} className="p-4 transition-colors hover:bg-subtle/40">
              <p className="text-[11px] font-semibold tracking-wider text-muted uppercase">Stock Positions</p>
              <p className="mt-2 text-xl font-semibold text-ink tabular-nums">
                {stockRows.length}{stockHasMore ? "+" : ""}
              </p>
              <p className="mt-1 text-xs text-muted">Active warehouse-SKU balances</p>
            </Link>
          </div>

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            <div className="rounded-[8px] border border-line bg-surface lg:col-span-2">
              <div className="px-4 pt-3">
                <div className="mb-1 flex items-center justify-between gap-2">
                  <h2 className="text-sm font-semibold text-ink">Recent transactions</h2>
                  {activeBranchId ? <span className="text-[11px] text-muted">Filtered by selected branch</span> : null}
                </div>
                <Tabs<RecentTab>
                  ariaLabel="Recent transaction type"
                  activeTab={recentTab}
                  onChange={setRecentTab}
                  tabs={[
                    { id: "sales_orders", label: "Sales Orders", count: visibleSOs.length },
                    { id: "purchase_orders", label: "Purchase Orders", count: visiblePOs.length },
                    { id: "invoices", label: "Invoices", count: visibleInvoices.length },
                    { id: "bills", label: "Supplier Bills", count: visibleBills.length },
                  ]}
                />
              </div>

              <div className="overflow-x-auto">
                {recentTab === "sales_orders" ? (
                  visibleSOs.length === 0 ? (
                    <p className="px-4 py-8 text-center text-xs text-muted">No sales orders recorded yet.</p>
                  ) : (
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-line bg-subtle/50 text-[11px] font-semibold tracking-wider text-muted uppercase">
                        <tr className="h-[34px]">
                          <th className="px-4">Order</th>
                          <th className="px-4">Date</th>
                          <th className="px-4">Status</th>
                          <th className="px-4 text-right">Total</th>
                        </tr>
                      </thead>
                      <tbody>
                        {visibleSOs.map((row) => (
                          <tr key={row.id} onClick={() => router.push(`${basePath}/sales/orders/${row.id}`)} className="h-[40px] cursor-pointer border-b border-line last:border-b-0 hover:bg-accent-soft/40">
                            <td className="px-4 font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</td>
                            <td className="px-4 text-xs text-muted tabular-nums">{row.document_date}</td>
                            <td className="px-4"><StatusBadge status={row.status} /></td>
                            <td className="px-4 text-right font-medium"><MoneyText value={row.grand_total} /></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )
                ) : recentTab === "purchase_orders" ? (
                  visiblePOs.length === 0 ? (
                    <p className="px-4 py-8 text-center text-xs text-muted">No purchase orders recorded yet.</p>
                  ) : (
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-line bg-subtle/50 text-[11px] font-semibold tracking-wider text-muted uppercase">
                        <tr className="h-[34px]">
                          <th className="px-4">PO</th>
                          <th className="px-4">Date</th>
                          <th className="px-4">Status</th>
                          <th className="px-4 text-right">Total</th>
                        </tr>
                      </thead>
                      <tbody>
                        {visiblePOs.map((row) => (
                          <tr key={row.id} onClick={() => router.push(`${basePath}/purchases/orders/${row.id}`)} className="h-[40px] cursor-pointer border-b border-line last:border-b-0 hover:bg-accent-soft/40">
                            <td className="px-4 font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</td>
                            <td className="px-4 text-xs text-muted tabular-nums">{row.document_date}</td>
                            <td className="px-4"><StatusBadge status={row.status} /></td>
                            <td className="px-4 text-right font-medium"><MoneyText value={row.grand_total} /></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )
                ) : recentTab === "invoices" ? (
                  visibleInvoices.length === 0 ? (
                    <p className="px-4 py-8 text-center text-xs text-muted">No invoices recorded yet.</p>
                  ) : (
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-line bg-subtle/50 text-[11px] font-semibold tracking-wider text-muted uppercase">
                        <tr className="h-[34px]">
                          <th className="px-4">Invoice</th>
                          <th className="px-4">Due</th>
                          <th className="px-4">Status</th>
                          <th className="px-4 text-right">Total</th>
                        </tr>
                      </thead>
                      <tbody>
                        {visibleInvoices.map((row) => (
                          <tr key={row.id} onClick={() => router.push(`${basePath}/finance/invoices/${row.id}`)} className="h-[40px] cursor-pointer border-b border-line last:border-b-0 hover:bg-accent-soft/40">
                            <td className="px-4 font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</td>
                            <td className="px-4 text-xs text-muted tabular-nums">{row.due_date}</td>
                            <td className="px-4"><StatusBadge status={row.status} /></td>
                            <td className="px-4 text-right font-medium"><MoneyText value={row.grand_total} /></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )
                ) : visibleBills.length === 0 ? (
                  <p className="px-4 py-8 text-center text-xs text-muted">No supplier bills recorded yet.</p>
                ) : (
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-line bg-subtle/50 text-[11px] font-semibold tracking-wider text-muted uppercase">
                      <tr className="h-[34px]">
                        <th className="px-4">Supplier Inv</th>
                        <th className="px-4">Due</th>
                        <th className="px-4">Status</th>
                        <th className="px-4 text-right">Total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {visibleBills.map((row) => (
                        <tr key={row.id} onClick={() => router.push(`${basePath}/purchases/bills/${row.id}`)} className="h-[40px] cursor-pointer border-b border-line last:border-b-0 hover:bg-accent-soft/40">
                          <td className="px-4 font-medium text-accent">{row.supplier_invoice_number}</td>
                          <td className="px-4 text-xs text-muted tabular-nums">{row.due_date}</td>
                          <td className="px-4"><StatusBadge status={row.status} /></td>
                          <td className="px-4 text-right font-medium"><MoneyText value={row.grand_total} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>

            <div className="flex flex-col gap-5">
              <div className="rounded-[8px] border border-line bg-surface p-4">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-ink">Receivables aging</h2>
                  <Link href={`${basePath}/reports`} className="text-xs font-medium text-accent hover:underline">
                    Full report
                  </Link>
                </div>
                {arAging ? (
                  <AgingBarChart report={arAging} />
                ) : (
                  <p className="text-xs text-muted">Aging report requires finance report access.</p>
                )}
              </div>

              <div className="rounded-[8px] border border-line bg-surface p-4">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-ink">Approval queue</h2>
                  <Link href={`${basePath}/approvals`} className="inline-flex items-center gap-1 text-xs font-medium text-accent hover:underline">
                    Open queue
                    <IconArrowRight className="h-3 w-3" />
                  </Link>
                </div>
                {pendingApprovals.length === 0 ? (
                  <p className="text-xs text-muted">No pending approval requests right now.</p>
                ) : (
                  <ul className="flex flex-col divide-y divide-line">
                    {pendingApprovals.slice(0, 5).map((item) => (
                      <li key={item.id} className="flex items-center justify-between gap-2 py-2 text-xs">
                        <div className="min-w-0">
                          <p className="truncate font-medium text-ink">{item.reason || `Request ${item.id.slice(0, 8)}`}</p>
                          <p className="text-[11px] text-muted tabular-nums">v{item.record_version}</p>
                        </div>
                        <StatusBadge status={item.state} />
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </div>

          <UnavailableNotice
            title="Sales performance chart and P&L summary await backend reporting APIs"
            description="Only live backend figures are shown above. Time-series sales performance, profit & loss, and balance sheet endpoints are scheduled for milestone M4."
          />
        </>
      )}
    </section>
  );
}
