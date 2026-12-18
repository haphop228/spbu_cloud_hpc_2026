#!/bin/sh
set -eu
cd "$(dirname "$0")"

if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [ "$1" != "--check" ]; }; then
    echo "Usage: ./run.sh [--check]" >&2
    exit 2
fi

if docker compose version >/dev/null 2>&1; then
    compose() { docker compose "$@"; }
else
    compose() { docker-compose "$@"; }
fi

# Each run owns a separate disposable project, including its volumes.
COMPOSE_PROJECT_NAME="calc-hw5-$(openssl rand -hex 6)"
CLOUDCALC_PASSWORD="${CLOUDCALC_PASSWORD:-$(openssl rand -hex 24)}"
export COMPOSE_PROJECT_NAME CLOUDCALC_PASSWORD
trap 'compose down --volumes --rmi local' EXIT

if [ "${1:-}" = "--check" ]; then
    export RABBITMQ_UI_PORT=0
    compose up --wait --build consumer
    compose run --rm --build --no-deps -T producer python producer.py --once
    compose exec -T consumer python - < tests/check_dlq.py
    logs=$(compose logs --no-log-prefix consumer)
    printf '%s\n' "$logs"
    for pair in 'add result=12' 'sub result=4' 'mul result=32' 'div result=2.0'; do
        printf '%s\n' "$logs" | grep -F "op=$pair" >/dev/null
    done
    echo "OK: all four results were logged."
else
    compose up --build --abort-on-container-exit --no-attach rabbitmq
fi
