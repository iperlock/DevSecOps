# SecDesk demo pre-flight launcher (DEMO_RUNBOOK.md Part E).
# Usage (from C:\Projects\DevSecOps):
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
#   .\scripts\start_demo.ps1            # add -Deploy to force a fresh Kubernetes deploy
param([switch]$Deploy)
$ErrorActionPreference = "Continue"   # PS 5.1 turns native stderr into terminating errors under "Stop"; failures are checked via $LASTEXITCODE
$Root = Split-Path -Parent $PSScriptRoot
$V1   = Join-Path (Split-Path -Parent $Root) "SecDesk-v1"
Set-Location $Root

function Open-Window([string]$Title, [string]$Body) {
    $cmd = "`$Host.UI.RawUI.WindowTitle = '$Title'; Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force; $Body"
    $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
    Start-Process powershell -ArgumentList "-NoExit", "-EncodedCommand", $enc
}

Write-Host "[1/5] Checking Docker + Kubernetes..." -ForegroundColor Cyan
docker info *> $null; if ($LASTEXITCODE -ne 0) { throw "Docker Desktop is not running - start it and wait for 'Engine running'." }
kubectl config use-context docker-desktop | Out-Null
kubectl get nodes; if ($LASTEXITCODE -ne 0) { throw "Kubernetes not ready - enable it in Docker Desktop (runbook A3)." }

Write-Host "[2/5] Checking the deployment..." -ForegroundColor Cyan
$pods = kubectl get pods -n helpdesk-prod --no-headers 2>&1 | Where-Object { $_ -is [string] }
if ($Deploy -or -not $pods) {
    Write-Host "      Deploying (scripts\deploy_k8s.ps1)..." -ForegroundColor Yellow
    & "$Root\scripts\deploy_k8s.ps1"
    if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { throw "deploy_k8s.ps1 failed (exit $LASTEXITCODE)." }
}
kubectl rollout status deployment/helpdesk-web -n helpdesk-prod --timeout=180s
if ($LASTEXITCODE -ne 0) { throw "helpdesk-web did not become ready - see runbook Part I." }
kubectl get pods -n helpdesk-prod

Write-Host "[3/5] Window A: port-forward :5000" -ForegroundColor Cyan
Open-Window "A - port-forward :5000" "kubectl port-forward svc/helpdesk-web-service 5000:5000 -n helpdesk-prod"

Write-Host "[4/5] Window B: vulnerable baseline :5001" -ForegroundColor Cyan
if (-not (Test-Path $V1)) { git worktree add $V1 v1.0-vulnerable }
Open-Window "B - v1.0-vulnerable :5001" @"
Set-Location '$V1'; & '$Root\.venv\Scripts\Activate.ps1'
Remove-Item .\vuln.db -ErrorAction SilentlyContinue
`$env:PORT='5001'; `$env:HOST='127.0.0.1'; `$env:FLASK_DEBUG='False'; `$env:DATABASE_PATH="`$PWD\vuln.db"
python run.py
"@

Write-Host "[5/5] Window C: demo terminal" -ForegroundColor Cyan
Open-Window "C - demo terminal" @"
Set-Location '$Root'; & '$Root\.venv\Scripts\Activate.ps1'
git switch main; git status --short
Start-Sleep 5
curl.exe -s http://localhost:5000/api/v1/health; ''
curl.exe -s -o NUL -w 'vulnerable app :5001 -> HTTP %{http_code}' http://localhost:5001/login; ''
"@

Start-Sleep 6
Start-Process "http://localhost:5000"
Start-Process "https://github.com/iperlock/DevSecOps/actions"
Write-Host "Pre-flight done. Start Part F step 1 in the browser (alice / AliceSecure#1)." -ForegroundColor Green
