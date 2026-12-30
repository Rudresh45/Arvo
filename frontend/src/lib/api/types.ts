// types.ts - Declares verified OpenAPI V1 request, response, and domain record contracts.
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

export interface OrganizationSettingsRecord {
  id: string;
  timezone: string;
  fiscal_year_start_month: number;
  default_currency: string;
  locale: string;
  active_config: string | null;
  default_branch: string | null;
  settings: Record<string, unknown>;
  version: number;
  updated_at: string;
}

export interface BranchRecord {
  id: string;
  code: string;
  name: string;
  address: Record<string, unknown>;
  state_code: string | null;
  is_active: boolean;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface WarehouseRecord {
  id: string;
  branch: string;
  code: string;
  name: string;
  warehouse_type: string;
  address: Record<string, unknown>;
  is_active: boolean;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface MembershipRecord {
  id: string;
  user: string;
  staff_username: string | null;
  status: string;
  joined_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface InvitationRecord {
  id: string;
  email: string | null;
  staff_username: string | null;
  invited_by: string;
  expires_at: string;
  consumed_at: string | null;
  status: string;
  created_at: string;
}

export interface RoleRecord {
  id: string;
  code: string;
  name: string;
  description: string;
  is_system: boolean;
  is_active: boolean;
}

export interface UserRoleRecord {
  id: string;
  membership: string;
  role: string;
  scope_type: string;
  branch: string | null;
  warehouse: string | null;
  granted_by: string;
  granted_at: string;
  revoked_at: string | null;
}

export interface AuditLogRecord {
  id: string;
  actor_user: string | null;
  actor_membership: string | null;
  action: string;
  target_type: string;
  target_id: string;
  reason: string;
  metadata: Record<string, unknown>;
  request_id: string;
  created_at: string;
}

export interface NotificationRecord {
  id: string;
  recipient: string;
  event: string | null;
  kind: string;
  title: string;
  message: string;
  action_reference: string;
  read_at: string | null;
  status: string;
  created_at: string;
}

export interface NotificationPreferenceRecord {
  id: string;
  membership: string;
  event_kind: string;
  channel: string;
  enabled: boolean;
}

export interface ModuleRegistryRecord {
  id: string;
  code: string;
  name: string;
  introduced_version: string;
  capabilities: Record<string, unknown>;
  is_active: boolean;
}

export interface BusinessTemplateRecord {
  id: string;
  code: string;
  template_version: number;
  name: string;
  industry: string;
  config_schema_version: number;
  template_data: Record<string, unknown>;
  status: string;
  published_at: string | null;
}

export interface ConfigurationVersionRecord {
  id: string;
  number: number;
  template: string | null;
  previous: string | null;
  status: string;
  config: Record<string, unknown>;
  checksum: string;
  activated_at: string | null;
  activated_by: string | null;
  version: number;
  created_at: string;
}

export interface OrganizationModuleRecord {
  id: string;
  configuration: string;
  module: string;
  enabled: boolean;
  settings: Record<string, unknown>;
  version: number;
}

export interface ProductCategoryRecord {
  id: string;
  code: string;
  name: string;
  parent: string | null;
  is_active: boolean;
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

export interface ProductVariantRecord {
  id: string;
  product: string;
  sku: string;
  name: string;
  barcode: string | null;
  base_uom: string;
  reorder_level: string;
  tracking_mode: string;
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

export interface UomConversionRecord {
  id: string;
  variant: string;
  from_uom: string;
  to_uom: string;
  factor: string;
  effective_from: string;
  effective_to: string | null;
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

export interface PriceListItemRecord {
  id: string;
  price_list: string;
  variant: string;
  uom: string;
  min_quantity: string;
  unit_price: string;
  valid_from: string;
  valid_to: string | null;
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
  price_list: string | null;
  email: string;
  phone: string;
  is_active: boolean;
  version: number;
}

export interface PartyContactRecord {
  id: string;
  customer?: string;
  supplier?: string;
  name: string;
  designation: string;
  email: string;
  phone: string;
  is_primary: boolean;
  is_active: boolean;
}

export interface PartyAddressRecord {
  id: string;
  customer?: string;
  supplier?: string;
  address_type: string;
  line1: string;
  line2: string;
  city: string;
  state_code: string;
  postal_code: string;
  country: string;
  gstin: string | null;
  is_default: boolean;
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

export interface ImportBatchRecord {
  id: string;
  entity_kind: string;
  status: string;
  file_name: string;
  row_count: number;
  error_count: number;
  preview_errors: { row: number; error: string }[];
  created_at: string;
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
  version: number;
}

export interface StockMovementRecord {
  id: string;
  warehouse: string;
  variant: string;
  base_qty_delta: string;
  value_delta: string;
  unit_cost: string;
  movement_kind: string;
  effective_date: string;
  posted_at: string;
  posting_id: string;
}

export interface StockTransferRecord {
  id: string;
  from_warehouse: string;
  to_warehouse: string;
  number: string;
  transfer_date: string;
  status: string;
  requested_by: string;
  version: number;
  created_at: string;
}

export interface StockAdjustmentRecord {
  id: string;
  warehouse: string;
  number: string;
  adjustment_date: string;
  status: string;
  reason: string;
  version: number;
  created_at: string;
}

export interface StockCountRecord {
  id: string;
  warehouse: string;
  number: string;
  count_date: string;
  status: string;
  requested_by: string;
  version: number;
  created_at: string;
}

export interface QuotationRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  valid_until: string | null;
  status: string;
  currency: string;
  configuration: string;
  customer: string;
  price_list: string | null;
  grand_total: string;
  notes: string;
  version: number;
}

export interface QuotationItemRecord {
  id: string;
  quotation: string;
  line_no: number;
  variant: string;
  description: string;
  uom: string;
  quantity: string;
  uom_factor: string;
  base_qty: string;
  unit_price: string;
  discount_amount: string;
  taxable_amount: string;
  tax_amount: string;
  line_total: string;
}

export interface SalesOrderRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  status: string;
  currency: string;
  configuration: string;
  customer: string;
  price_list: string | null;
  grand_total: string;
  notes: string;
  version: number;
}

export interface SalesOrderItemRecord {
  id: string;
  sales_order: string;
  quotation_item: string | null;
  fulfillment_warehouse: string;
  line_no: number;
  variant: string;
  description: string;
  uom: string;
  quantity: string;
  uom_factor: string;
  base_qty: string;
  unit_price: string;
  discount_amount: string;
  taxable_amount: string;
  tax_amount: string;
  line_total: string;
  cancelled_base_qty: string;
}

export interface DeliveryRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  status: string;
  currency: string;
  configuration: string;
  sales_order: string;
  warehouse: string;
  version: number;
}

export interface DeliveryItemRecord {
  id: string;
  delivery: string;
  sales_order_item: string;
  variant: string;
  line_no: number;
  base_qty: string;
  unit_cost: string | null;
  reservation: string | null;
}

export interface SalesReturnRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  status: string;
  currency: string;
  configuration: string;
  customer: string;
  delivery: string | null;
  warehouse: string;
  reason: string;
  version: number;
}

export interface PurchaseOrderRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  status: string;
  currency: string;
  configuration: string;
  supplier: string;
  grand_total: string;
  notes: string;
  version: number;
}

export interface PurchaseOrderItemRecord {
  id: string;
  purchase_order: string;
  requisition_item: string | null;
  destination_warehouse: string;
  line_no: number;
  variant: string;
  description: string;
  uom: string;
  quantity: string;
  uom_factor: string;
  base_qty: string;
  unit_price: string;
  discount_amount: string;
  taxable_amount: string;
  tax_amount: string;
  line_total: string;
  cancelled_base_qty: string;
}

export interface GoodsReceiptRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  status: string;
  currency: string;
  configuration: string;
  purchase_order: string;
  warehouse: string;
  version: number;
}

export interface GoodsReceiptItemRecord {
  id: string;
  goods_receipt: string;
  purchase_order_item: string;
  variant: string;
  line_no: number;
  accepted_base_qty: string;
  rejected_base_qty: string;
  recognized_unit_cost: string;
}

export interface AccountRecord {
  id: string;
  code: string;
  name: string;
  account_type: string;
  parent: string | null;
  posting_allowed: boolean;
  is_active: boolean;
  control_kind: string | null;
}

export interface InvoiceRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  due_date: string;
  status: string;
  currency: string;
  configuration: string;
  customer: string;
  sales_order: string | null;
  subtotal: string;
  discount_total: string;
  freight_total: string;
  taxable_total: string;
  tax_total: string;
  round_off: string;
  grand_total: string;
  posting: string | null;
  posted_at: string | null;
  notes: string;
  version: number;
}

export interface InvoiceItemRecord {
  id: string;
  invoice: string;
  delivery_item: string | null;
  sales_order_item: string | null;
  line_no: number;
  variant: string;
  description: string;
  uom: string;
  quantity: string;
  uom_factor: string;
  base_qty: string;
  unit_price: string;
  discount_amount: string;
  taxable_amount: string;
  tax_amount: string;
  line_total: string;
}

export interface SupplierBillRecord {
  id: string;
  branch: string;
  number: string | null;
  document_date: string;
  supplier_invoice_number: string;
  supplier_invoice_date: string;
  supplier_fiscal_year: string;
  due_date: string;
  status: string;
  currency: string;
  configuration: string;
  supplier: string;
  purchase_order: string | null;
  subtotal: string;
  discount_total: string;
  freight_total: string;
  taxable_total: string;
  tax_total: string;
  round_off: string;
  grand_total: string;
  posting: string | null;
  notes: string;
  version: number;
}

export interface SupplierBillItemRecord {
  id: string;
  supplier_bill: string;
  purchase_order_item: string | null;
  account: string | null;
  line_no: number;
  variant: string;
  description: string;
  uom: string;
  quantity: string;
  uom_factor: string;
  base_qty: string;
  unit_price: string;
  discount_amount: string;
  taxable_amount: string;
  tax_amount: string;
  line_total: string;
}

export interface BillMatchRecord {
  id: string;
  supplier_bill_item: string;
  goods_receipt_item: string;
  matched_base_qty: string;
  recognized_receipt_value: string;
  billed_net_value: string;
  variance_amount: string;
}

export interface DocumentChargeRecord {
  id: string;
  sales_order: string | null;
  purchase_order: string | null;
  invoice: string | null;
  supplier_bill: string | null;
  charge_code: string;
  amount: string;
  tax_code: string | null;
  tax_amount: string;
}

export interface PaymentRecord {
  id: string;
  branch: string;
  number: string | null;
  direction: string;
  document_date: string;
  value_date: string;
  status: string;
  currency: string;
  configuration: string;
  cash_bank_account: string;
  amount: string;
  payment_method: string;
  external_ref: string | null;
  customer: string | null;
  supplier: string | null;
  posting: string | null;
  version: number;
}

export interface PaymentAllocationRecord {
  id: string;
  payment: string;
  open_item: string;
  amount: string;
  allocation_date: string;
  action: string;
  reversal_of: string | null;
  posting: string | null;
}

export interface OpenItemRecord {
  id: string;
  direction: string;
  invoice: string | null;
  supplier_bill: string | null;
  customer: string | null;
  supplier: string | null;
  currency: string;
  original_amount: string;
  outstanding_amount: string;
  issue_date: string;
  due_date: string;
  status: string;
}

export interface ApprovalRecord {
  id: string;
  workflow: string;
  purchase_order: string | null;
  sales_order: string | null;
  stock_adjustment: string | null;
  stock_transfer: string | null;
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
