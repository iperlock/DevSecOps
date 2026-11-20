# ==============================================================================
# Deploy SecDesk to a local cluster from Windows (Docker Desktop / Minikube / kind)
#   .\scripts\deploy_k8s.ps1            deploy (creates secrets on first run)
#   .\scripts\deploy_k8s.ps1 -Rotate    rotate SECRET_KEY / INTERNAL_API_KEY
# Secret values are generated here and never written to the repository.
# ==============================================================================
param([switch]$Rotate)
$ErrorActionPreference = "Continue"   # native-command failures are checked via Invoke-Checked
Set-Location (Join-Path $PSScriptRoot "..")

$NS = "helpdesk-prod"
$IMAGE = "secops-helpdesk:1.1.0"

function New-RandomToken([int]$Bytes) {
    $buf = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buf)
    return ([Convert]::ToBase64String($buf)).Replace("+", "-").Replace("/", "_").TrimEnd("=")
}
function Invoke-Checked { param([scriptblock]$Cmd) & $Cmd; if ($LASTEXITCODE -ne 0) { throw "Command failed: $Cmd" } }

Write-Host "[*] Cluster: $(kubectl config current-context)" -ForegroundColor Cyan
Invoke-Checked { kubectl cluster-info | Out-Null }

Write-Host "[*] Building $IMAGE ..." -ForegroundColor Cyan
Invoke-Checked { docker build -t $IMAGE . }

if (Get-Command minikube -ErrorAction SilentlyContinue) {
    minikube status *> $null
    if ($LASTEXITCODE -eq 0) { Write-Host "[*] Loading image into Minikube"; Invoke-Checked { minikube image load $IMAGE } }
} elseif (Get-Command kind -ErrorAction SilentlyContinue) {
    if (kind get clusters) {
        # load into the cluster kubectl points at (context "kind-<name>"), not kind's default name
        $kindName = (kubectl config current-context) -replace '^kind-', ''
        Write-Host "[*] Loading image into kind cluster '$kindName'"
        Invoke-Checked { kind load docker-image $IMAGE --name $kindName }
    }
}   # Docker Desktop Kubernetes shares the local image store

Invoke-Checked { kubectl apply -f k8s/00-namespace.yaml }

kubectl get secret helpdesk-secrets -n $NS *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[*] Creating Secret helpdesk-secrets with freshly generated values (not displayed)" -ForegroundColor Cyan
    $pg = New-RandomToken 24
    Invoke-Checked { kubectl create secret generic helpdesk-secrets -n $NS `
        --from-literal=SECRET_KEY=$(New-RandomToken 48) `
        --from-literal=INTERNAL_API_KEY=$(New-RandomToken 32) `
        --from-literal=POSTGRES_DB=helpdesk `
        --from-literal=POSTGRES_USER=secops_admin `
        --from-literal=POSTGRES_PASSWORD=$pg `
        --from-literal=DATABASE_URL="postgresql://secops_admin:$pg@helpdesk-db:5432/helpdesk" }
} elseif ($Rotate) {
    Write-Host "[*] Rotating SECRET_KEY and INTERNAL_API_KEY" -ForegroundColor Yellow
    $patch = @{ stringData = @{ SECRET_KEY = (New-RandomToken 48); INTERNAL_API_KEY = (New-RandomToken 32) } } | ConvertTo-Json -Compress
    $patchFile = New-TemporaryFile
    Set-Content -Path $patchFile -Value $patch -Encoding ascii
    Invoke-Checked { kubectl patch secret helpdesk-secrets -n $NS --type merge --patch-file $patchFile }
    Remove-Item $patchFile
    kubectl rollout restart deployment/helpdesk-web -n $NS
} else {
    Write-Host "[=] Secret helpdesk-secrets already exists - keeping it"
}

foreach ($f in "02-configmap","03-postgres-pvc","04-postgres-deployment","05-app-deployment","06-app-service","07-network-policy") {
    Invoke-Checked { kubectl apply -f "k8s/$f.yaml" }
}

kubectl get crd clusterpolicies.kyverno.io *> $null
if ($LASTEXITCODE -eq 0) {
    Write-Host "[*] Kyverno detected - applying admission policy"
    Invoke-Checked { kubectl apply -f k8s/08-kyverno-admission-policy.yaml }
} else {
    Write-Host "[i] Kyverno not installed - skipping 08-kyverno-admission-policy.yaml"
}

Write-Host "[*] Waiting for rollout ..." -ForegroundColor Cyan
Invoke-Checked { kubectl rollout status deployment/helpdesk-db -n $NS --timeout=180s }
Invoke-Checked { kubectl rollout status deployment/helpdesk-web -n $NS --timeout=180s }

kubectl get pods,svc,networkpolicy -n $NS
Write-Host ""
Write-Host "[+] Open the app:  kubectl port-forward svc/helpdesk-web-service 5000:5000 -n $NS" -ForegroundColor Green
Write-Host "    (or http://localhost:30080 on Docker Desktop)" -ForegroundColor Green
