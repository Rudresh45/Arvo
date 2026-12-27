# M0-008 — V1 Schema Subset & Phase-Order Resolution

**Status:** `PARTIAL` (phase-order DAG validated by `spikes/m0/m0_008_validators.py`; conditional V1 tables await `M0-001`/`M0-003` signoff)  
**Task:** `M0-008` (companion `M0-09`)  
**Updated:** 2026-12-27

## 1. Resolution of All 5 Phase-Order Inversions (`plan.md` §6)

1. **Deferred `stock_batches` FK (`batch_id`):** Omitted from V1 `stock_movements` and `goods_receipt_items` (`stock_batches` and `stock_batch_balances` stay in `DEFERRED_TABLES`).
2. **`documents <-> document_versions` 2-node FK cycle:** Create `documents` first without `current_version_id`; create `document_versions` referencing `documents`; add nullable `documents.current_version_id` in an additive migration.
3. **`warehouses` vs `user_roles.warehouse_id`:** Sequence `warehouses` immediately after `branches` inside `m1_identity_tenancy` (before `user_roles`), eliminating the forward FK.
4. **Cross-phase nullable FKs:** Defer nullable FKs for `products.default_tax_code_id`, `F-doc`/`L-doc`/`H-doc` tax/sequence references (`tax_registrations`, `tax_codes`, `document_sequences`), `stock_reservations.sales_order_item_id`, and `import_batches` / `delivery_confirmations` / `tax_reporting_exports` / `reconciliation_runs` → `documents` to additive migrations after the target phase table exists.
5. **Constraints & conditional V1 tables (`PENDING` signoff):**
   - `supplier_bills`: include explicit fiscal-year/series scope column on unique bill number.
   - `stock_balances`: enforce `CHECK (inventory_value >= 0 AND (on_hand > 0 OR inventory_value = 0))`.
   - `organization_settings`: enforce `UNIQUE (organization_id)` (one settings row per org).
   - Conditional tables awaiting `M0-001`/`M0-002`/`M0-003`: `delivery_reservation_allocations`, `journal_drafts`, `journal_draft_lines`, `support_access_grants`, `notification_deliveries`, `delivery_confirmations`, `document_access_grants`, `plans`, `subscriptions`, `password_reset_requests`.

## 2. Validated V1 Rollout Phases

Machine-checked by `spikes/m0/tests/test_m0_008_validators.py` (zero forward required FKs, zero deferred `L` tables leaked):

- **`m1_identity_tenancy`:** `users`, `organizations`, `memberships`, `branches`, `warehouses`, `invitations`, `permissions`, `roles`, `role_permissions`, `user_roles`, `audit_logs`
- **`m1_configuration`:** `module_registry`, `business_templates`, `configuration_versions`, `organization_modules`, `custom_field_definitions`, `organization_settings`
- **`m1_masters`:** `units_of_measure`, `price_lists`, `product_categories`, `products`, `product_variants`, `uom_conversions`, `price_list_items`, `customers`, `customer_contacts`, `customer_addresses`, `suppliers`, `supplier_contacts`, `supplier_addresses`, `supplier_products`, `import_batches`
- **`m2_inventory_finance`:** `accounts`, `fiscal_years`, `fiscal_periods`, `posting_records`, `stock_balances`, `stock_movements`, `journal_entries`, `journal_entry_lines`, `idempotency_keys`, `outbox_events`, `durable_jobs`
- **`m3_distribution`:** `quotations`, `quotation_items`, `sales_orders`, `sales_order_items`, `stock_reservations`, `deliveries`, `delivery_items`, `purchase_orders`, `purchase_order_items`, `goods_receipts`, `goods_receipt_items`, `invoices`, `supplier_bills`, `open_items`, `payments`, `payment_allocations`
- **`m4_tax_and_documents`:** `tax_registrations`, `tax_codes`, `document_sequences`, `documents`, `document_versions`

## 3. Excluded Deferred (`L` / Optional) Tables (Do Not Migrate in V1)

`ai_action_requests`, `ai_conversations`, `ai_messages`, `automation_rules`, `automation_runs`, `custom_entities`, `custom_records`, `departments`, `document_access_grants`, `document_chunks`, `plans`, `product_barcodes`, `stock_batch_balances`, `stock_batches`, `subscriptions`, `usage_records`.
