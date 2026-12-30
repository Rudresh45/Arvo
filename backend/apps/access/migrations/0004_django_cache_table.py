# 0004_django_cache_table.py - Creates PostgreSQL shared cache table for cross-worker rate limiting.
from django.db import migrations

FORWARD_SQL = """
CREATE TABLE IF NOT EXISTS django_cache (
    cache_key varchar(255) NOT NULL PRIMARY KEY,
    value text NOT NULL,
    expires timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS django_cache_expires ON django_cache (expires);
"""

REVERSE_SQL = """
DROP TABLE IF EXISTS django_cache;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("access", "0003_alter_rolepermission_role"),
    ]

    operations = [
        migrations.RunSQL(sql=FORWARD_SQL, reverse_sql=REVERSE_SQL),
    ]
