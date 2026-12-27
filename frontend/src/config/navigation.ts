// navigation.ts - Defines workspace sidebar and mobile bottom navigation entries for Arvo ERP.
export interface NavItem {
  label: string;
  href: string;
  group: "Core" | "Masters" | "Operations" | "Finance" | "Settings";
  mobileTab?: boolean;
}

export function buildWorkspaceNav(orgSlug: string): NavItem[] {
  const base = `/workspace/${encodeURIComponent(orgSlug)}`;
  return [
    { label: "Home", href: base, group: "Core", mobileTab: true },
    { label: "Approvals", href: `${base}/approvals`, group: "Operations", mobileTab: true },
    { label: "Stock", href: `${base}/inventory`, group: "Operations", mobileTab: true },
    { label: "Sales orders", href: `${base}/sales/orders`, group: "Operations", mobileTab: true },
    { label: "Quotations", href: `${base}/sales/quotations`, group: "Operations" },
    { label: "Deliveries", href: `${base}/sales/deliveries`, group: "Operations" },
    { label: "Purchase orders", href: `${base}/purchases/orders`, group: "Operations" },
    { label: "Goods receipts", href: `${base}/purchases/receipts`, group: "Operations" },
    { label: "Invoices", href: `${base}/finance/invoices`, group: "Finance" },
    { label: "Supplier bills", href: `${base}/purchases/bills`, group: "Finance" },
    { label: "Payments", href: `${base}/finance/payments`, group: "Finance" },
    { label: "Reports", href: `${base}/reports`, group: "Finance" },
    { label: "Products", href: `${base}/masters/products`, group: "Masters" },
    { label: "Customers", href: `${base}/masters/customers`, group: "Masters" },
    { label: "Suppliers", href: `${base}/masters/suppliers`, group: "Masters" },
    { label: "Units", href: `${base}/masters/units`, group: "Masters" },
    { label: "Warehouses", href: `${base}/masters/warehouses`, group: "Masters" },
    { label: "Price lists", href: `${base}/masters/price-lists`, group: "Masters" },
    { label: "Imports", href: `${base}/imports`, group: "Settings" },
    { label: "Access & roles", href: `${base}/settings/access`, group: "Settings" },
    { label: "Configuration", href: `${base}/settings/configuration`, group: "Settings" },
  ];
}
