#!/usr/bin/env bash
set -euo pipefail
profile=cloudcalc-hw3

if [[ $# -ne 0 ]]; then
    echo "Запустите без аргументов. Данные и настройки PostgreSQL сохранятся." >&2
    exit 2
fi
minikube -p "$profile" status >/dev/null
kubectl --context="$profile" --namespace=cloudcalc delete --ignore-not-found \
    deployment/frontend deployment/backend deployment/postgres \
    service/frontend service/backend service/postgres
echo "Данные, db-config и db-credentials сохранены для повторного запуска."
