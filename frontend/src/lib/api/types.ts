// types.ts - Declares API error envelope, pagination, auth, and core V1 record contracts.
export interface ErrorEnvelope {
  error_code: string;
  message: string;
  field_errors: Record<string, unknown>;
  request_id: string;
}

export interface PaginatedResponse<T> {
  results: T[];
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface MeResponse {
  user_id: string;
  display_name: string;
  email: string | null;
  active_organization_id: string | null;
  active_organization_slug: string | null;
}

export interface OrganizationOption {
  organization_id: string;
  slug: string;
  legal_name: string;
  membership_id: string;
}

export interface BranchRecord {
  id: string;
  code: string;
  name: string;
  state_code: string | null;
  is_active: boolean;
  version: number;
}

export interface WarehouseRecord {
  id: string;
  branch: string;
  code: string;
  name: string;
  warehouse_type: string;
  is_active: boolean;
  version: number;
}

export interface ProductRecord {
  id: string;
  code: string;
  name: string;
  category: string | null;
  description: string;
  item_kind: string;
  is_active: boolean;
  version: number;
}

export interface CustomerRecord {
  id: string;
  code: string;
  name: string;
  legal_name: string;
  gstin: string | null;
  tax_treatment: string;
  payment_terms_days: number;
  credit_limit: string | null;
  email: string;
  phone: string;
  is_active: boolean;
  version: number;
}

export interface SupplierRecord {
  id: string;
  code: string;
  name: string;
  legal_name: string;
  gstin: string | null;
  tax_treatment: string;
  payment_terms_days: number;
  email: string;
  phone: string;
  is_active: boolean;
  version: number;
}

export interface UnitRecord {
  id: string;
  code: string;
  label: string;
  dimension: string;
  decimal_places: number;
  is_active: boolean;
}

export interface PriceListRecord {
  id: string;
  code: string;
  name: string;
  currency: string;
  valid_from: string;
  valid_to: string | null;
  is_active: boolean;
}

export interface StockBalanceRecord {
  id: string;
  warehouse: string;
  variant: string;
  on_hand: string;
  reserved: string;
  inventory_value: string;
  avg_unit_cost: string;
  last_movement_at: string | null;
}

export interface SalesOrderRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  status: string;
  currency: string;
  customer: string;
  grand_total: string;
  version: number;
}

export interface PurchaseOrderRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  status: string;
  currency: string;
  supplier: string;
  grand_total: string;
  version: number;
}

export interface InvoiceRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  due_date: string;
  status: string;
  currency: string;
  customer: string;
  grand_total: string;
  version: number;
}

export interface SupplierBillRecord {
  id: string;
  branch: string;
  number: string | null;
  supplier_invoice_number: string;
  document_date: string;
  due_date: string;
  status: string;
  supplier: string;
  grand_total: string;
  version: number;
}

export interface PaymentRecord {
  id: string;
  branch: string;
  number: string | null;
  direction: string;
  document_date: string;
  value_date: string;
  status: string;
  amount: string;
  payment_method: string;
  customer: string | null;
  supplier: string | null;
}

export interface OpenItemRecord {
  id: string;
  direction: string;
  invoice: string | null;
  supplier_bill: string | null;
  original_amount: string;
  outstanding_amount: string;
  issue_date: string;
  due_date: string;
  status: string;
}

export interface ApprovalRecord {
  id: string;
  workflow: string;
  requested_by: string;
  state: string;
  record_version: number;
  reason: string;
  created_at: string;
}

export interface AgingReportResponse {
  direction: string;
  as_of: string;
  buckets: {
    current: string;
    days_1_30: string;
    days_31_60: string;
    days_61_90: string;
    days_90_plus: string;
  };
  total_outstanding: string;
}

export interface TrialBalanceRow {
  account_code: string;
  account_name: string;
  account_type: string;
  debit: string;
  credit: string;
  net: string;
}

export interface TrialBalanceResponse {
  accounts: TrialBalanceRow[];
  total_debit: string;
  total_credit: string;
  balanced: boolean;
}
