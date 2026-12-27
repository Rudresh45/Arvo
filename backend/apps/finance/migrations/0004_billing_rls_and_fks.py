# 0004_billing_rls_and_fks.py - Adds composite FKs, forced RLS, immutability triggers, and parent checks on billing tables.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

BASE_FORWARD, BASE_REVERSE = build_tenant_rls_sql(
    tables=(
        "invoices",
        "invoice_items",
        "supplier_bills",
        "supplier_bill_items",
        "bill_matches",
        "credit_notes",
        "credit_note_items",
        "purchase_debit_notes",
        "purchase_debit_note_items",
        "open_items",
        "payments",
        "payment_allocations",
        "open_item_adjustments",
        "document_charges",
    ),
    composite_fks=(
        ("invoices", "inv_org_br_fk", "branch_id", "branches"),
        ("invoices", "inv_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("invoices", "inv_org_creator_fk", "created_by_id", "memberships"),
        ("invoices", "inv_org_approver_fk", "approved_by_id", "memberships"),
        ("invoices", "inv_org_cust_fk", "customer_id", "customers"),
        ("invoices", "inv_org_so_fk", "sales_order_id", "sales_orders"),
        ("invoices", "inv_org_post_fk", "posting_id", "posting_records"),
        ("invoice_items", "invi_org_var_fk", "variant_id", "product_variants"),
        ("invoice_items", "invi_org_uom_fk", "uom_id", "units_of_measure"),
        ("invoice_items", "invi_org_inv_fk", "invoice_id", "invoices"),
        ("invoice_items", "invi_org_deli_fk", "delivery_item_id", "delivery_items"),
        ("invoice_items", "invi_org_soi_fk", "sales_order_item_id", "sales_order_items"),
        ("supplier_bills", "sbill_org_br_fk", "branch_id", "branches"),
        ("supplier_bills", "sbill_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("supplier_bills", "sbill_org_creator_fk", "created_by_id", "memberships"),
        ("supplier_bills", "sbill_org_approver_fk", "approved_by_id", "memberships"),
        ("supplier_bills", "sbill_org_supp_fk", "supplier_id", "suppliers"),
        ("supplier_bills", "sbill_org_po_fk", "purchase_order_id", "purchase_orders"),
        ("supplier_bills", "sbill_org_post_fk", "posting_id", "posting_records"),
        ("supplier_bill_items", "sbilli_org_var_fk", "variant_id", "product_variants"),
        ("supplier_bill_items", "sbilli_org_uom_fk", "uom_id", "units_of_measure"),
        ("supplier_bill_items", "sbilli_org_bill_fk", "supplier_bill_id", "supplier_bills"),
        ("supplier_bill_items", "sbilli_org_poi_fk", "purchase_order_item_id", "purchase_order_items"),
        ("supplier_bill_items", "sbilli_org_acct_fk", "account_id", "accounts"),
        ("bill_matches", "bmatch_org_sbilli_fk", "supplier_bill_item_id", "supplier_bill_items"),
        ("bill_matches", "bmatch_org_grni_fk", "goods_receipt_item_id", "goods_receipt_items"),
        ("credit_notes", "cn_org_br_fk", "branch_id", "branches"),
        ("credit_notes", "cn_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("credit_notes", "cn_org_creator_fk", "created_by_id", "memberships"),
        ("credit_notes", "cn_org_approver_fk", "approved_by_id", "memberships"),
        ("credit_notes", "cn_org_cust_fk", "customer_id", "customers"),
        ("credit_notes", "cn_org_inv_fk", "invoice_id", "invoices"),
        ("credit_notes", "cn_org_sret_fk", "sales_return_id", "sales_returns"),
        ("credit_notes", "cn_org_post_fk", "posting_id", "posting_records"),
        ("credit_note_items", "cni_org_cn_fk", "credit_note_id", "credit_notes"),
        ("credit_note_items", "cni_org_invi_fk", "invoice_item_id", "invoice_items"),
        ("credit_note_items", "cni_org_sreti_fk", "sales_return_item_id", "sales_return_items"),
        ("purchase_debit_notes", "pdn_org_br_fk", "branch_id", "branches"),
        ("purchase_debit_notes", "pdn_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("purchase_debit_notes", "pdn_org_creator_fk", "created_by_id", "memberships"),
        ("purchase_debit_notes", "pdn_org_approver_fk", "approved_by_id", "memberships"),
        ("purchase_debit_notes", "pdn_org_supp_fk", "supplier_id", "suppliers"),
        ("purchase_debit_notes", "pdn_org_bill_fk", "supplier_bill_id", "supplier_bills"),
        ("purchase_debit_notes", "pdn_org_pret_fk", "purchase_return_id", "purchase_returns"),
        ("purchase_debit_notes", "pdn_org_post_fk", "posting_id", "posting_records"),
        ("purchase_debit_note_items", "pdni_org_pdn_fk", "debit_note_id", "purchase_debit_notes"),
        ("purchase_debit_note_items", "pdni_org_sbilli_fk", "supplier_bill_item_id", "supplier_bill_items"),
        ("purchase_debit_note_items", "pdni_org_preti_fk", "purchase_return_item_id", "purchase_return_items"),
        ("open_items", "oi_org_inv_fk", "invoice_id", "invoices"),
        ("open_items", "oi_org_sbill_fk", "supplier_bill_id", "supplier_bills"),
        ("open_items", "oi_org_cust_fk", "customer_id", "customers"),
        ("open_items", "oi_org_supp_fk", "supplier_id", "suppliers"),
        ("payments", "pay_org_br_fk", "branch_id", "branches"),
        ("payments", "pay_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("payments", "pay_org_creator_fk", "created_by_id", "memberships"),
        ("payments", "pay_org_approver_fk", "approved_by_id", "memberships"),
        ("payments", "pay_org_cust_fk", "customer_id", "customers"),
        ("payments", "pay_org_supp_fk", "supplier_id", "suppliers"),
        ("payments", "pay_org_acct_fk", "cash_bank_account_id", "accounts"),
        ("payments", "pay_org_post_fk", "posting_id", "posting_records"),
        ("payments", "pay_org_recv_fk", "received_by_id", "memberships"),
        ("payment_allocations", "palloc_org_pay_fk", "payment_id", "payments"),
        ("payment_allocations", "palloc_org_oi_fk", "open_item_id", "open_items"),
        ("payment_allocations", "palloc_org_rev_fk", "reversal_of_id", "payment_allocations"),
        ("payment_allocations", "palloc_org_post_fk", "posting_id", "posting_records"),
        ("open_item_adjustments", "oiadj_org_oi_fk", "open_item_id", "open_items"),
        ("open_item_adjustments", "oiadj_org_cn_fk", "credit_note_id", "credit_notes"),
        ("open_item_adjustments", "oiadj_org_pdn_fk", "debit_note_id", "purchase_debit_notes"),
        ("open_item_adjustments", "oiadj_org_rev_fk", "reversal_of_id", "open_item_adjustments"),
        ("open_item_adjustments", "oiadj_org_post_fk", "posting_id", "posting_records"),
        ("document_charges", "dchg_org_so_fk", "sales_order_id", "sales_orders"),
        ("document_charges", "dchg_org_po_fk", "purchase_order_id", "purchase_orders"),
        ("document_charges", "dchg_org_inv_fk", "invoice_id", "invoices"),
        ("document_charges", "dchg_org_sbill_fk", "supplier_bill_id", "supplier_bills"),
        ("document_charges", "dchg_org_tcode_fk", "tax_code_id", "tax_codes"),
    ),
    immutable_tables=("payment_allocations", "open_item_adjustments"),
    trigger_fn_name="reject_settlement_event_mutation",
)

EXTRA_FORWARD = """
ALTER TABLE open_item_adjustments
    ADD CONSTRAINT oiadj_exactly_one_source
    CHECK (num_nonnulls(credit_note_id, debit_note_id, reversal_of_id) = 1);
ALTER TABLE document_charges
    ADD CONSTRAINT dchg_exactly_one_parent
    CHECK (num_nonnulls(sales_order_id, purchase_order_id, invoice_id, supplier_bill_id) = 1);
"""

EXTRA_REVERSE = """
ALTER TABLE document_charges DROP CONSTRAINT IF EXISTS dchg_exactly_one_parent;
ALTER TABLE open_item_adjustments DROP CONSTRAINT IF EXISTS oiadj_exactly_one_source;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("finance", "0003_billing_settlement_and_charges"),
    ]

    operations = [
        migrations.RunSQL(
            sql=BASE_FORWARD + "\n" + EXTRA_FORWARD,
            reverse_sql=EXTRA_REVERSE + "\n" + BASE_REVERSE,
        ),
    ]
