#!/usr/bin/env bash
# ==============================================================================
# Deploy SecDesk to a local cluster (Minikube / kind / Docker Desktop)
#   ./scripts/deploy_k8s.sh            deploy (creates secrets on first run)
#   ./scripts/deploy_k8s.sh --rotate   rotate app secrets (SECRET_KEY, API key)
# Secret values are generated here and never written to the repository.
# ==============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

NS=helpdesk-prod
IMAGE=secops-helpdesk:1.1.0
rand() { python3 -c "import secrets,sys; print(secrets.token_urlsafe(int(sys.argv[1])))" "$1"; }

echo "[*] Cluster: $(kubectl config current-context)"
kubectl cluster-info >/dev/null

echo "[*] Building $IMAGE ..."
docker build -t "$IMAGE" .
if command -v minikube >/dev/null 2>&1 && minikube status >/dev/null 2>&1; then
  echo "[*] Loading image into Minikube"; minikube image load "$IMAGE"
elif command -v kind >/dev/null 2>&1 && kind get clusters 2>/dev/null | grep -q .; then
  # load into the cluster kubectl points at (context "kind-<name>"), not kind's default name
  CTX="$(kubectl config current-context)"
  KIND_NAME="${KIND_CLUSTER_NAME:-${CTX#kind-}}"
  echo "[*] Loading image into kind cluster '$KIND_NAME'"; kind load docker-image "$IMAGE" --name "$KIND_NAME"
fi   # Docker Desktop Kubernetes shares the local image store

kubectl apply -f k8s/00-namespace.yaml

if ! kubectl get secret helpdesk-secrets -n "$NS" >/dev/null 2>&1; then
  echo "[*] Creating Secret helpdesk-secrets with freshly generated values (not displayed)"
  PGPASS="$(rand 24)"
  kubectl create secret generic helpdesk-secrets -n "$NS" \
    --from-literal=SECRET_KEY="$(rand 48)" \
    --from-literal=INTERNAL_API_KEY="$(rand 32)" \
    --from-literal=POSTGRES_DB=helpdesk \
    --from-literal=POSTGRES_USER=secops_admin \
    --from-literal=POSTGRES_PASSWORD="$PGPASS" \
    --from-literal=DATABASE_URL="postgresql://secops_admin:${PGPASS}@helpdesk-db:5432/helpdesk"
elif [[ "${1:-}" == "--rotate" ]]; then
  echo "[*] Rotating SECRET_KEY and INTERNAL_API_KEY (old sessions/tokens become invalid)"
  kubectl patch secret helpdesk-secrets -n "$NS" --type merge -p \
    "{\"stringData\":{\"SECRET_KEY\":\"$(rand 48)\",\"INTERNAL_API_KEY\":\"$(rand 32)\"}}"
  kubectl rollout restart deployment/helpdesk-web -n "$NS" 2>/dev/null || true
else
  echo "[=] Secret helpdesk-secrets already exists - keeping it"
fi

for f in 02-configmap 03-postgres-pvc 04-postgres-deployment 05-app-deployment 06-app-service 07-network-policy; do
  kubectl apply -f "k8s/$f.yaml"
done

if kubectl get crd clusterpolicies.kyverno.io >/dev/null 2>&1; then
  echo "[*] Kyverno detected - applying admission policy"
  kubectl apply -f k8s/08-kyverno-admission-policy.yaml
else
  echo "[i] Kyverno not installed - skipping 08-kyverno-admission-policy.yaml"
fi

echo "[*] Waiting for rollout ..."
kubectl rollout status deployment/helpdesk-db -n "$NS" --timeout=180s
kubectl rollout status deployment/helpdesk-web -n "$NS" --timeout=180s

kubectl get pods,svc,networkpolicy -n "$NS"
echo
echo "[+] Open the app:  kubectl port-forward svc/helpdesk-web-service 5000:5000 -n $NS"
echo "    (or http://localhost:30080 on Docker Desktop / 'minikube service helpdesk-web-service -n $NS --url')"
