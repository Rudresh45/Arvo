// navigation.ts - Defines workspace sidebar groups, icons, and mobile tab navigation routes.
export type NavIconKey =
  | "home"
  | "approvals"
  | "stock"
  | "sales_orders"
  | "quotations"
  | "returns"
  | "deliveries"
  | "purchase_orders"
  | "receipts"
  | "invoices"
  | "bills"
  | "payments"
  | "reports"
  | "products"
  | "categories"
  | "customers"
  | "suppliers"
  | "units"
  | "warehouses"
  | "price_lists"
  | "imports"
  | "organization"
  | "access"
  | "configuration"
  | "notifications";

export interface NavItem {
  label: string;
  href: string;
  group: "Core" | "Operations" | "Finance" | "Masters" | "Settings";
  icon: NavIconKey;
  mobileTab?: boolean;
}

export function buildWorkspaceNav(orgSlug: string): NavItem[] {
  const base = `/workspace/${encodeURIComponent(orgSlug)}`;
  return [
    { label: "Home", href: base, group: "Core", icon: "home", mobileTab: true },
    { label: "Approvals", href: `${base}/approvals`, group: "Operations", icon: "approvals", mobileTab: true },
    { label: "Stock", href: `${base}/inventory`, group: "Operations", icon: "stock", mobileTab: true },
    { label: "Sales Orders", href: `${base}/sales/orders`, group: "Operations", icon: "sales_orders", mobileTab: true },
    { label: "Quotations", href: `${base}/sales/quotations`, group: "Operations", icon: "quotations" },
    { label: "Sales Returns", href: `${base}/sales/returns`, group: "Operations", icon: "returns" },
    { label: "Deliveries", href: `${base}/sales/deliveries`, group: "Operations", icon: "deliveries" },
    { label: "Purchase Orders", href: `${base}/purchases/orders`, group: "Operations", icon: "purchase_orders" },
    { label: "Goods Receipts", href: `${base}/purchases/receipts`, group: "Operations", icon: "receipts" },
    { label: "Invoices", href: `${base}/finance/invoices`, group: "Finance", icon: "invoices" },
    { label: "Supplier Bills", href: `${base}/purchases/bills`, group: "Finance", icon: "bills" },
    { label: "Payments", href: `${base}/finance/payments`, group: "Finance", icon: "payments" },
    { label: "Reports", href: `${base}/reports`, group: "Finance", icon: "reports" },
    { label: "Products", href: `${base}/masters/products`, group: "Masters", icon: "products" },
    { label: "Categories", href: `${base}/masters/categories`, group: "Masters", icon: "categories" },
    { label: "Customers", href: `${base}/masters/customers`, group: "Masters", icon: "customers" },
    { label: "Suppliers", href: `${base}/masters/suppliers`, group: "Masters", icon: "suppliers" },
    { label: "Units", href: `${base}/masters/units`, group: "Masters", icon: "units" },
    { label: "Warehouses", href: `${base}/masters/warehouses`, group: "Masters", icon: "warehouses" },
    { label: "Price Lists", href: `${base}/masters/price-lists`, group: "Masters", icon: "price_lists" },
    { label: "Organization", href: `${base}/settings/organization`, group: "Settings", icon: "organization" },
    { label: "Access & Roles", href: `${base}/settings/access`, group: "Settings", icon: "access" },
    { label: "Configuration", href: `${base}/settings/configuration`, group: "Settings", icon: "configuration" },
    { label: "Notifications", href: `${base}/notifications`, group: "Settings", icon: "notifications" },
    { label: "Imports", href: `${base}/imports`, group: "Settings", icon: "imports" },
  ];
}
