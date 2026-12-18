#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

profile=cloudcalc-hw3
for tool in docker kubectl minikube openssl; do
    command -v "$tool" >/dev/null || { echo "Не установлен $tool" >&2; exit 1; }
done

k() {
    kubectl --context="$profile" --namespace=cloudcalc "$@"
}

deploy_app() {
    local app=$1 current
    current=$(k get deployment "$app" --ignore-not-found -o name)
    k apply -f "k8s/$app-deployment.yaml"
    if [[ -n "$current" ]]; then
        # The local image tag is stable. Replace Pods to pick up a new build.
        k rollout restart "deployment/$app"
    fi
    k rollout status "deployment/$app" --timeout=180s
}

minikube -p "$profile" start --driver=docker --keep-context
docker build -t cloudcalc-backend:hw3 .
docker build -t cloudcalc-frontend:hw3 ./frontend
for image in cloudcalc-backend:hw3 cloudcalc-frontend:hw3; do
    docker image save "$image" | minikube -p "$profile" image load --overwrite -
done

kubectl --context="$profile" apply -f k8s/namespace.yaml
k apply -f k8s/configmap.yaml
credentials=$(k get secret db-credentials --ignore-not-found -o name)
if [[ -z "$credentials" ]]; then
    # Feed the password directly to kubectl, without a file or command-line argument.
    openssl rand -hex 32 | tr -d '\n' |
        k create secret generic db-credentials --from-file=POSTGRES_PASSWORD=/dev/stdin
fi

k apply -f k8s/postgres.yaml
k rollout status deployment/postgres --timeout=240s
k apply -f k8s/backend-service.yaml
deploy_app backend
k apply -f k8s/frontend-service.yaml
deploy_app frontend
k get pods,services,pvc
echo "Для доступа по внешнему IP запустите в отдельном терминале: minikube -p $profile tunnel --bind-address=127.0.0.1"
