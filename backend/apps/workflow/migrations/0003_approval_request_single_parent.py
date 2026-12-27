# 0003_approval_request_single_parent.py - Enforces exactly one typed source document on approval requests.
from django.db import migrations

FORWARD_SQL = """
ALTER TABLE approval_requests
    ADD CONSTRAINT apreq_exactly_one_parent
    CHECK (num_nonnulls(purchase_order_id, sales_order_id, stock_adjustment_id, stock_transfer_id) = 1);
"""

REVERSE_SQL = """
ALTER TABLE approval_requests DROP CONSTRAINT IF EXISTS apreq_exactly_one_parent;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("workflow", "0002_workflow_rls_and_fks"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
