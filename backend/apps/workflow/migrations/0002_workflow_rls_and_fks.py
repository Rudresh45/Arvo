# 0002_workflow_rls_and_fks.py - Adds composite FKs, forced RLS, and approval decision immutability trigger.
from django.db import migrations

from common.db.rls_sql import build_tenant_rls_sql

FORWARD_SQL, REVERSE_SQL = build_tenant_rls_sql(
    tables=(
        "workflow_definitions",
        "workflow_states",
        "workflow_transitions",
        "approval_requests",
        "approval_decisions",
    ),
    composite_fks=(
        ("workflow_definitions", "wf_org_cfg_fk", "configuration_id", "configuration_versions"),
        ("workflow_states", "wfs_org_wf_fk", "workflow_id", "workflow_definitions"),
        ("workflow_transitions", "wft_org_wf_fk", "workflow_id", "workflow_definitions"),
        ("workflow_transitions", "wft_org_from_fk", "from_state_id", "workflow_states"),
        ("workflow_transitions", "wft_org_to_fk", "to_state_id", "workflow_states"),
        ("approval_requests", "apreq_org_wf_fk", "workflow_id", "workflow_definitions"),
        ("approval_requests", "apreq_org_po_fk", "purchase_order_id", "purchase_orders"),
        ("approval_requests", "apreq_org_so_fk", "sales_order_id", "sales_orders"),
        ("approval_requests", "apreq_org_adj_fk", "stock_adjustment_id", "stock_adjustments"),
        ("approval_requests", "apreq_org_trf_fk", "stock_transfer_id", "stock_transfers"),
        ("approval_requests", "apreq_org_req_fk", "requested_by_id", "memberships"),
        ("approval_decisions", "apdec_org_req_fk", "approval_request_id", "approval_requests"),
        ("approval_decisions", "apdec_org_dec_fk", "decided_by_id", "memberships"),
    ),
    immutable_tables=("approval_decisions",),
    trigger_fn_name="reject_approval_decision_mutation",
)


class Migration(migrations.Migration):
    dependencies = [
        ("workflow", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
