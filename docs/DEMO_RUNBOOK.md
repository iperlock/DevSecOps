# SecDesk - Complete Demo Runbook (new Windows laptop -> end of demo)

Every command is for **Windows PowerShell**. Run them in order. Lines starting with `#` are comments.
Use `curl.exe` (not `curl`, which is an alias in Windows PowerShell).

Timing: Part A-D (setup) about 45-60 min the evening before. Part E (pre-flight) 10 min before presenting.
Part F (live demo) 8-10 min.

---

## Part A - Install the tools (once per laptop)

### A1. Install software
Open **PowerShell as Administrator**:
```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id Docker.DockerDesktop -e
# optional (otherwise the local pipeline uses their Docker images):
winget install --id Gitleaks.Gitleaks -e
winget install --id AquaSecurity.Trivy -e
```
**Close every PowerShell window and open a new (normal) one** so the new PATH is picked up.

### A2. Check the installs
```powershell
git --version
python --version          # Python 3.12.x
docker --version
```

### A3. Enable Kubernetes in Docker Desktop
1. Start **Docker Desktop**, wait until it says *Engine running*.
2. Settings (gear) -> **Kubernetes** -> tick **Enable Kubernetes** -> if asked for a cluster type choose **kubeadm** -> **Apply & restart**.
3. Wait until the Kubernetes indicator (bottom left) is **green** (first time: several minutes, it downloads images).

```powershell
kubectl config use-context docker-desktop
kubectl get nodes          # STATUS must be Ready
```

### A4. Configure Git and log in to GitHub
```powershell
git config --global user.name  "Your Name"
git config --global user.email "your-github-email@example.com"
```
GitHub login happens on the first push (a browser window opens - sign in). You test it in B2.

---

## Part B - Get the project

### B1. Clone
```powershell
mkdir C:\Projects -Force
cd C:\Projects
git clone https://github.com/iperlock/DevSecOps.git
cd C:\Projects\DevSecOps
git tag                    # must list: v1.0-vulnerable
```
If the tag is missing: `git fetch --tags`.

### B2. Check you can push (required for steps 3-5 of the demo)
```powershell
git push --dry-run origin main
```
Sign in when the browser opens. "Everything up-to-date" = OK.

---

## Part C - Python environment and checks

### C1. Allow local scripts in this PowerShell session
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
```
(Needed again in **every new PowerShell window** that activates the venv or runs a `.ps1`.)

### C2. Virtual environment + dependencies
```powershell
cd C:\Projects\DevSecOps
python -m venv .venv
.\.venv\Scripts\Activate.ps1            # prompt now starts with (.venv)
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pip install semgrep                       # SAST for the local pipeline
```

### C3. Local secrets (random values, never shown, never committed)
```powershell
python scripts/generate_env.py
```

### C4. Tests
```powershell
python -m pytest -q
# expected: all passed, 2 skipped (PostgreSQL tests need TEST_DATABASE_URL - they run in CI)
```

### C5. Local security pipeline (real tools)
```powershell
python scripts/run_security_pipeline.py --skip-trivy
# expected last line: PIPELINE PASSED (exit 0)
python scripts/run_security_pipeline.py
# full run incl. Trivy (first time downloads a CVE database - slow). Must also PASS.
```
If a stage says *TOOL MISSING*: start Docker Desktop (the script then uses the tool's Docker image) or install the tool (A1 / C2).

---

## Part D - Kubernetes deployment

### D1. Deploy (builds the image, creates random secrets, applies manifests, waits for rollout)
```powershell
cd C:\Projects\DevSecOps
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
kubectl config use-context docker-desktop
.\scripts\deploy_k8s.ps1
```
Expected at the end: `helpdesk-db` 1/1 Running and two `helpdesk-web-...` pods 1/1 Running.

### D2. Verify
```powershell
kubectl get pods,svc,networkpolicy -n helpdesk-prod
kubectl exec -n helpdesk-prod deploy/helpdesk-web -- id
# uid=10001(appuser) gid=10001(secops)
```

### D3. Kyverno (optional bonus - only if you want to show admission control live)
```powershell
kubectl create -f https://github.com/kyverno/kyverno/releases/download/v1.13.4/install.yaml
kubectl wait --for=condition=Available deployment --all -n kyverno --timeout=300s
kubectl apply -f k8s/08-kyverno-admission-policy.yaml
kubectl get clusterpolicy
```
Skip if short on time - the policy file and its rules can be shown in the editor instead.

---

## Part E - Pre-flight (10 minutes before presenting)

You need **3 PowerShell windows** + a browser.

### E1. Window A - port-forward to the cluster (leave it running)
```powershell
kubectl config use-context docker-desktop
kubectl port-forward svc/helpdesk-web-service 5000:5000 -n helpdesk-prod
```
Browser: http://localhost:5000 -> SecDesk login page.

### E2. Window B - the vulnerable baseline on port 5001 (leave it running)
```powershell
cd C:\Projects\DevSecOps
git worktree add ..\SecDesk-v1 v1.0-vulnerable      # first time only
cd C:\Projects\SecDesk-v1
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
..\DevSecOps\.venv\Scripts\Activate.ps1
Remove-Item .\vuln.db -ErrorAction SilentlyContinue   # fresh data every time
$env:PORT = "5001"
$env:HOST = "127.0.0.1"
$env:FLASK_DEBUG = "False"
$env:DATABASE_PATH = "$PWD\vuln.db"
python run.py
```
Browser: http://localhost:5001 -> the OLD vulnerable app (same look).

### E3. Window C - the demo terminal
```powershell
cd C:\Projects\DevSecOps
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\.venv\Scripts\Activate.ps1
git switch main
git pull
git status                                   # must be clean
curl.exe -s http://localhost:5000/api/v1/health
# {"database":"UP","service":"helpdesk-backend-api","status":"UP"}
```

### E4. Browser tabs (in this order)
1. http://localhost:5000 (logged out)
2. https://github.com/iperlock/DevSecOps/actions - open the **latest green run on main**
3. `docs/final_demonstration_guide.md` or this file

### E5. Fictional demo accounts
| User | Password | Role |
| :--- | :--- | :--- |
| `alice` | `AliceSecure#1` | user (owns tickets #1, #4) |
| `bob` | `BobSupport$2` | user (owns tickets #2, #5) |
| `admin` | `AdminPass2026!` | admin |

---

## Part F - The live demo (8-10 minutes)

### Step 1 - Working application (0:00-1:30) - browser
1. http://localhost:5000 -> log in **alice / AliceSecure#1** -> dashboard shows only her tickets.
2. **+ New Ticket** -> title *VPN tunnel gateway timeout*, any category/priority, description -> Submit.
3. Change the address bar to **http://localhost:5000/tickets/2** (Bob's ticket) -> **403 Forbidden**.
4. Log out -> log in **admin / AdminPass2026!** -> all tickets -> open a ticket -> change status to *In Progress*.
5. Click **Admin** -> audit log shows LOGIN_SUCCESS, TICKET_CREATED and ACCESS_DENIED (from step 3).

> Say: "Two roles, fictional sensitive data, PostgreSQL behind it, running on Kubernetes - and object-level access control."

### Step 2 - Containers and Kubernetes (1:30-3:00) - Window C
```powershell
Select-String -Path Dockerfile -Pattern "^FROM|^USER|HEALTHCHECK|pip uninstall"
kubectl get pods,svc,networkpolicy -n helpdesk-prod
kubectl exec -n helpdesk-prod deploy/helpdesk-web -- id
kubectl exec -n helpdesk-prod deploy/helpdesk-web -- touch /app/hack
# -> touch: /app/hack: Read-only file system
kubectl get deployment helpdesk-db -n helpdesk-prod -o jsonpath="{.spec.template.spec.containers[0].securityContext}"
kubectl get secret helpdesk-secrets -n helpdesk-prod
Get-Content k8s\01-secret.example.yaml | Select-Object -Last 8
python scripts/validate_k8s_manifests.py
```
> Say: multi-stage Alpine image without pip/.git/tests; UID 10001; read-only rootfs and drop ALL **for the database too**;
> default-deny NetworkPolicy, only web:5000 in, web->db:5432, DNS; DB has no egress; the Secret exists in the
> cluster but no value is in git; Kyverno policy with 5 rules.

### Step 3 - Introduce a prepared fictional secret (3:00-3:45) - Window C
```powershell
git switch -c demo/secret-leak
python scripts/demo_inject.py secret plant
Get-Content app\legacy_sync_client.py
python scripts/run_security_pipeline.py --skip-trivy --fail-fast
# Stage 2 Secrets (Gitleaks): BLOCKED - the value is printed as REDACTED
```

### Step 4 - Push it, the pipeline fails (3:45-5:00)
```powershell
git add -A
git commit -m "feat: legacy sync client"
git push -u origin demo/secret-leak
```
Browser -> Actions tab -> the new run on `demo/secret-leak` -> job **"2. Secret scanning (Gitleaks, full history)"**
turns red in about a minute. Open it: finding shown with `REDACTED`. The image job never starts.

> Say: "Zero-tolerance gate. Nothing is built or published."

### Step 5 - Fix it, rerun, pipeline passes (5:00-6:00)
> Say: "Correct order: revoke/replace the secret first, then clean the code, then clean the history."
```powershell
python scripts/demo_inject.py secret remove
Get-Content app\legacy_sync_client.py          # now reads INTERNAL_API_KEY from the environment
python scripts/run_security_pipeline.py --skip-trivy
# PIPELINE PASSED (exit 0)
git add -A
git commit --amend --no-edit                   # rewrites the branch: the leaked commit disappears
git push --force-with-lease
```
Actions -> new run -> job **"2. Secret scanning"** is green (about 1 min). The red run is cancelled automatically.

### Step 6 - The main security checks (6:00-7:00) - browser
Open the **green run on main** and click through:
1. Build & tests (SQLite + PostgreSQL)
2. Gitleaks - full history, redacted
3. Semgrep - custom rules + OWASP Top 10, blocks on ERROR
4. Trivy fs - dependencies + Dockerfile/k8s config
5-7. Image build -> Trivy image -> "runs as 10001, no .git/.env" -> test deployment -> DAST probes + **OWASP ZAP baseline**
8. Kubernetes manifest audit
9. Deploy to kind + smoke test

> Say: "All actions are pinned by commit SHA. A green pipeline is not proof of security - see our limitations slide."

### Step 7 - Repeat the security tests against our own environment (7:00-8:30) - Window C
```powershell
python dast/run_dast.py --target http://localhost:5001
# v1.0-vulnerable: VULN-01..04 + HARDEN-01 -> CONFIRMED_VULNERABLE, exit 1
python dast/run_dast.py --target http://localhost:5000
# main on Kubernetes: everything REMEDIATED_SAFE, exit 0
```
> Say: "Same scanner, same payloads, only our own instances."

### Step 8 - The attack in logs and monitoring (8:30-10:00) - Window C
```powershell
curl.exe -s "http://localhost:5000/api/v1/tickets/search?q=%27%20UNION%20SELECT%201--"
# {"error":"Authentication required"}  -> blocked...
kubectl logs -n helpdesk-prod -l app=helpdesk-web --tail=100 --prefix | Select-String "SECURITY_ATTACK|AUTH_FAILURE"
# ...and detected: JSON event with attack_type SQL_INJECTION_ATTEMPT (no secrets in the log)
curl.exe -s http://localhost:5000/metrics | Select-String "helpdesk_security_attacks_total|helpdesk_auth_failures_total"
```
Then the response plan (`docs/incident_response_plan.md`):
- **Detect** - Prometheus alert `SecurityAttackBurstDetected` / JSON event in the logs
- **Contain** - save the logs, restrict ingress (NetworkPolicy patch), `.\scripts\deploy_k8s.ps1 -Rotate` ends every session
- **Eradicate** - fix through the blocking pipeline, roll out the new image
- **Restore** - health check + rerun `run_dast.py`
- **Learn** - new Semgrep rule + regression test

**End of demo.** Back to the slides for questions.

---

## Part G - After the demo (cleanup)
```powershell
cd C:\Projects\DevSecOps
git switch main
git push origin --delete demo/secret-leak
git branch -D demo/secret-leak
# Window B: Ctrl+C, then:
git worktree remove ..\SecDesk-v1 --force
# Window A: Ctrl+C
# optional - remove the cluster deployment:
kubectl delete namespace helpdesk-prod
```

---

## Part H - Rehearse steps 3-5 the evening before
Do Part F steps 3-5 once for real, then reset so the demo starts clean:
```powershell
git switch main
git push origin --delete demo/secret-leak
git branch -D demo/secret-leak
```

---

## Part I - Troubleshooting

| Problem | Fix |
| :--- | :--- |
| `running scripts is disabled on this system` | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force` |
| `kubectl` connects to the wrong cluster | `kubectl config use-context docker-desktop` |
| Pods `ImagePullBackOff` / `ErrImageNeverPull` | Image not visible to the cluster: Docker Desktop must use the **kubeadm** cluster type; rerun `.\scripts\deploy_k8s.ps1` |
| Pods `CrashLoopBackOff` | `kubectl logs -n helpdesk-prod deploy/helpdesk-web` and `kubectl describe pod -n helpdesk-prod -l app=helpdesk-web` |
| Web pod logs `Database unreachable` after redeploys | Old DB volume has a different password: `kubectl delete namespace helpdesk-prod` then `.\scripts\deploy_k8s.ps1` |
| `bind: address already in use` / port 5000 or 5001 busy | `netstat -ano \| findstr :5000` then `taskkill /PID <pid> /F` |
| Port-forward stops (`lost connection to pod`) | Rerun the command in Window A |
| Vulnerable app shows an `alert()` popup | A DAST run stored an XSS payload: Ctrl+C in Window B, delete `vuln.db`, start again (E2) |
| `git push` asks for a password | Sign in through the browser window (Git Credential Manager); passwords are not accepted |
| `TOOL MISSING` in the local pipeline | Start Docker Desktop, or install the tool (A1 / C2) |
| Kubernetes will not start at all | **Plan B:** `docker compose up -d --build` (app + PostgreSQL on http://localhost:5000, stop the port-forward first). **Plan C:** `python run.py` (SQLite). Show the green "9. Deploy to kind" job for the Kubernetes part. |
