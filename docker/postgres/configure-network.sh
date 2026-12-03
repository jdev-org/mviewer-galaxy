#!/bin/bash
set -euo pipefail

# Keep generated settings outside PGDATA so existing clusters are also updated.
config_dir=/etc/galaxy-postgres
install -d -m 0755 "$config_dir"

allowed_clients=${POSTGRES_ALLOWED_CLIENTS-samenet}
listen_addresses=${POSTGRES_LISTEN_ADDRESSES:-*}
for value in "$allowed_clients" "$listen_addresses"; do
    if [[ "$value" == *$'\n'* || "$value" == *$'\r'* ]]; then
        echo 'PostgreSQL network variables must contain a single line.' >&2
        exit 1
    fi
done

read -r -a addresses <<< "${listen_addresses//,/ }"
if (( ${#addresses[@]} == 0 )); then
    echo 'POSTGRES_LISTEN_ADDRESSES must contain an interface address.' >&2
    exit 1
fi
for address in "${addresses[@]}"; do
    if [[ "$address" != '*' && "$address" != localhost && ! "$address" =~ ^[0-9a-fA-F.:]+$ ]]; then
        echo "Invalid POSTGRES_LISTEN_ADDRESSES entry: $address" >&2
        exit 1
    fi
done
listen_addresses=$(IFS=,; echo "${addresses[*]}")

read -r -a clients <<< "${allowed_clients//,/ }"
{
    printf '# Generated from POSTGRES_ALLOWED_CLIENTS at container startup.\n'
    printf 'local all all peer\n'
    printf 'host all all 127.0.0.1/32 scram-sha-256\n'
    printf 'host all all ::1/128 scram-sha-256\n'
    for client in "${clients[@]}"; do
        if [[ "$client" != samenet && "$client" != samehost ]]; then
            if [[ ! "$client" =~ ^[0-9a-fA-F.:]+(/[0-9]+)?$ ]]; then
                echo "Invalid POSTGRES_ALLOWED_CLIENTS entry: $client" >&2
                exit 1
            fi
            # PostgreSQL expects a netmask; accept individual IPs as well as CIDRs.
            if [[ "$client" != */* ]]; then
                if [[ "$client" == *:* ]]; then
                    client+=/128
                else
                    client+=/32
                fi
            fi
        fi
        printf 'host all all %s scram-sha-256\n' "$client"
    done
    printf 'host all all 0.0.0.0/0 reject\n'
    printf 'host all all ::/0 reject\n'
} > "$config_dir/pg_hba.conf"

# Preserve the cluster configuration, then override only the network settings.
pgdata=${PGDATA:-/var/lib/postgresql/data}
pgdata=${pgdata//\'/\'\'}
printf "include = '%s/postgresql.conf'\nlisten_addresses = '%s'\nhba_file = '%s/pg_hba.conf'\n" \
    "$pgdata" "$listen_addresses" "$config_dir" > "$config_dir/postgresql.conf"
chmod 0644 "$config_dir/pg_hba.conf" "$config_dir/postgresql.conf"

exec /usr/local/bin/docker-entrypoint.sh "$@" -c "config_file=$config_dir/postgresql.conf"
