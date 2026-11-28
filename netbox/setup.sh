#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077

if ! command -v docker >/dev/null 2>&1; then
    PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
    export PATH
fi

if [ ! -e .env ]; then
    python3 - <<'PY'
from pathlib import Path
from secrets import token_hex

secrets = {
    "DB_PASSWORD": token_hex(24),
    "REDIS_PASSWORD": token_hex(24),
    "SECRET_KEY": token_hex(32),
    "API_TOKEN_PEPPER_1": token_hex(32),
    "SUPERUSER_PASSWORD": token_hex(18),
    "LAB_TOKEN_SECRET": token_hex(20),
}
with Path(".env").open("x") as env_file:
    for name, value in secrets.items():
        env_file.write(f"{name}={value}\n")
PY
fi

printf '%s\n' 'Starting NetBox. Database setup can take a few minutes on the first run.'
docker compose up -d --wait --wait-timeout 900
seed_output=$(docker compose exec -T netbox /opt/netbox/venv/bin/python \
    /opt/netbox/netbox/manage.py shell --no-imports \
    --command 'exec(__import__("sys").stdin.read())' < seed.py)
token=$(printf '%s\n' "$seed_output" | sed -n 's/^LAB_INVENTORY_TOKEN=//p')
case "$token" in
    nbt_*.*) printf '%s\n' "$token" > .inventory-token ;;
    *) printf '%s\n' 'NetBox did not return an inventory token.' >&2; exit 1 ;;
esac

printf '%s\n' 'NetBox is ready at http://127.0.0.1:8000 (lab-admin, password in netbox/.env).'
