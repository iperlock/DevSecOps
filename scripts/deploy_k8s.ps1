# ==============================================================================
# Automated Kubernetes Cluster Deployment Script (PowerShell / Windows)
# ==============================================================================

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "      Deploying SecDesk HelpDesk Platform to Kubernetes (Minikube/kind)         " -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan

# 1. Cluster check
Write-Host "[*] Checking kubectl connection..." -ForegroundColor Yellow
kubectl cluster-info

# 2. Sequential apply
Write-Host "[*] Applying manifests..." -ForegroundColor Yellow
kubectl apply -f k8s/00-namespace.yaml
kubectl apply -f k8s/01-secret.yaml
kubectl apply -f k8s/02-configmap.yaml
kubectl apply -f k8s/03-postgres-pvc.yaml
kubectl apply -f k8s/04-postgres-deployment.yaml
kubectl apply -f k8s/05-app-deployment.yaml
kubectl apply -f k8s/06-app-service.yaml
kubectl apply -f k8s/07-network-policy.yaml

Write-Host "[*] Waiting for deployment rollout..." -ForegroundColor Yellow
kubectl rollout status deployment/helpdesk-web -n helpdesk-prod --timeout=90s

Write-Host "`n[+] Deployment finished!" -ForegroundColor Green
kubectl get pods,svc,networkpolicy -n helpdesk-prod
