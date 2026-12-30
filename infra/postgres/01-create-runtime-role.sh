#!/bin/sh
# 01-create-runtime-role.sh - Creates non-owner runtime database role on initial container bootstrap.
set -eu

RUNTIME_USER="${DB_USER:-arvo_runtime}"
RUNTIME_PASSWORD="${DB_PASSWORD:-}"

if [ -z "$RUNTIME_PASSWORD" ]; then
  echo "DB_PASSWORD must be set to initialize runtime role $RUNTIME_USER" >&2
  exit 1
fi

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v postgres_user="$POSTGRES_USER" \
  -v runtime_user="$RUNTIME_USER" \
  -v runtime_password="$RUNTIME_PASSWORD" <<'EOSQL'
SELECT format(
  'CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',
  :'runtime_user',
  :'runtime_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'runtime_user')
\gexec

SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'runtime_user') \gexec
SELECT format('GRANT USAGE ON SCHEMA public TO %I', :'runtime_user') \gexec

SELECT 'CREATE ROLE arvo_fn_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'arvo_fn_owner')
\gexec
SELECT format('GRANT arvo_fn_owner TO %I WITH INHERIT FALSE, SET TRUE', :'postgres_user')
WHERE EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'arvo_fn_owner')
\gexec
EOSQL
