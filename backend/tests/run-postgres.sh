#!/usr/bin/env bash
# Run from backend. Supply PostgreSQL server tools on PATH.
set -euo pipefail
export PGDATA=$(mktemp -d "$PWD/.pgsuite.XXXXXXXX")
export PGHOST="$PGDATA" PGUSER="$(id -un)" PGDATABASE=postgres
export APP_DB_ROLE=pharmacy_test
unset PGSERVICE PGHOSTADDR PGOPTIONS
initdb -A trust --no-locale -E UTF8 > /dev/null
pg_ctl -l "$PGDATA/test.log" -o "-k $PGHOST -h '' -c unix_socket_permissions=0700" -w start
trap 'pg_ctl -m fast -w stop' EXIT
export DATABASE_URL="postgresql://$PGUSER@/postgres?host=$PGHOST"
python - <<'PY'
import psycopg
with psycopg.connect("") as db:
    print(db.execute("select version()").fetchone()[0])
    db.execute("create role pharmacy_test login")
PY
alembic upgrade head
alembic downgrade base
python -c "import psycopg; assert psycopg.connect('').execute(\"select to_regclass('employees')\").fetchone()[0] is None"
alembic upgrade head
alembic current
export DATABASE_URL="postgresql://pharmacy_test@/postgres?host=$PGHOST"
export SIGNING_KEY="$(python -c 'import secrets;print(secrets.token_hex(48))')"
export IDEMPOTENCY_KEY_ID=TEST
export IDEMPOTENCY_KEY_TEST="$(python -c 'import secrets;print(secrets.token_hex(48))')"
unset LEGACY_IDEMPOTENCY_KEY
python -m pytest -q --tb=short "$@"
