#!/usr/bin/env bash
# ==============================================================================
# Automated Kubernetes Cluster Deployment Script (Minikube / kind)
# Compliance: Section 4.5 (Local cluster deployment & verification)
# ==============================================================================

set -euo pipefail

echo "================================================================================"
echo "      Deploying SecDesk HelpDesk Platform to Kubernetes (Minikube/kind)         "
echo "================================================================================"

# 1. Verify cluster connectivity
echo "[*] Checking Kubernetes cluster connectivity..."
kubectl cluster-info

# 2. Build local image and load into cluster (if using Minikube or kind)
echo "[*] Building local container image..."
docker build -t secops-helpdesk:1.0.0 .

if command -v minikube &> /dev/null && minikube status &> /dev/null; then
    echo "[*] Loading image into Minikube cache..."
    minikube image load secops-helpdesk:1.0.0
elif command -v kind &> /dev/null; then
    echo "[*] Loading image into kind cluster..."
    kind load docker-image secops-helpdesk:1.0.0 || true
fi

# 3. Apply manifests in sequential order
echo "[*] Applying Kubernetes manifests..."
kubectl apply -f k8s/00-namespace.yaml
kubectl apply -f k8s/01-secret.yaml
kubectl apply -f k8s/02-configmap.yaml
kubectl apply -f k8s/03-postgres-pvc.yaml
kubectl apply -f k8s/04-postgres-deployment.yaml
kubectl apply -f k8s/05-app-deployment.yaml
kubectl apply -f k8s/06-app-service.yaml
kubectl apply -f k8s/07-network-policy.yaml

# 4. Optional Kyverno Policy Application
if kubectl get crd clusterpolicies.kyverno.io &> /dev/null; then
    echo "[*] Kyverno detected. Applying Admission Control ClusterPolicy..."
    kubectl apply -f k8s/08-kyverno-admission-policy.yaml
fi

# 5. Wait for rollout completion
echo "[*] Awaiting deployment rollout..."
kubectl rollout status deployment/helpdesk-db -n helpdesk-prod --timeout=90s
kubectl rollout status deployment/helpdesk-web -n helpdesk-prod --timeout=90s

echo ""
echo "[+] Kubernetes Deployment Completed Successfully!"
kubectl get pods,svc,networkpolicy -n helpdesk-prod
echo ""
echo "Access application at: http://localhost:30080 or run 'kubectl port-forward svc/helpdesk-web-service 5000:5000 -n helpdesk-prod'"
