# SecDesk - Final Demonstration Guide (8-10 minutes)
**Class:** ING-5-J-SSIRE-A - **Authors:** Chams Bach Chaouch, Oussema Bach Chaouch - **TEK-UP University**
**Covers:** Section 8 (mandatory 8-step live demo) and Section 10 (acceptance criteria)

Commands are for **Windows PowerShell** from the repository root (`C:\Projects\DevSecOps`).
Use `curl.exe` (not `curl`, which is an alias in Windows PowerShell).

---

## 0. Preparation (do this BEFORE the presentation - about 20 minutes)

| # | Step | Command | Check |
| :- | :--- | :--- | :--- |
| 1 | Python env | `python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements-dev.txt` | no errors |
| 2 | Local secrets | `python scripts/generate_env.py` | ".env written (values not displayed)" |
| 3 | Tests | `python -m pytest -q` | all pass (PostgreSQL test skipped locally) |
| 4 | Cluster | Docker Desktop running, **Kubernetes enabled** (or `minikube start`) -> `.\scripts\deploy_k8s.ps1` | `helpdesk-db` and 2x `helpdesk-web` pods `Running` |
| 5 | Terminal A (keep open) | `kubectl port-forward svc/helpdesk-web-service 5000:5000 -n helpdesk-prod` | http://localhost:5000 shows the login page |
| 6 | Vulnerable baseline (Terminal B, keep open) | `git worktree add ..\SecDesk-v1 v1.0-vulnerable` then `cd ..\SecDesk-v1; $env:PORT="5001"; $env:FLASK_DEBUG="False"; $env:DATABASE_PATH="$PWD\vuln.db"; python run.py` | http://localhost:5001 is the **old, vulnerable** app |
| 7 | GitHub | latest `main` pushed and the Actions run is **green**; tag pushed: `git push origin v1.0-vulnerable` | Actions tab open in the browser |
| 8 | Scanners for the local runner | `pip install semgrep`, plus `gitleaks` and `trivy` on PATH (`winget install Gitleaks.Gitleaks` / `winget install AquaSecurity.Trivy`) - **or** just keep Docker running (the runner falls back to the official images) | `python scripts/run_security_pipeline.py` ends with PIPELINE PASSED |
| 9 | Browser tabs | localhost:5000, localhost:5001, GitHub Actions, this guide | |

> **Plan B (no Kubernetes):** `docker compose up -d --build` (app + PostgreSQL on http://localhost:5000).
> **Plan C (no Docker):** `python run.py` (SQLite, http://localhost:5000). Everything except step 2 still works.

---

## 1. Working application (0:00-1:30)
> "SecDesk is an IT helpdesk with two roles, fictional sensitive tickets, PostgreSQL behind it, running on Kubernetes."

1. http://localhost:5000 - log in as **alice / AliceSecure#1**. Show her dashboard (only her tickets). Create a ticket.
2. Change the URL to **/tickets/2** (Bob's ticket) -> **403 Forbidden**: object-level access control.
3. Log out, log in as **admin / AdminPass2026!** -> global queue, change a status, open **Admin** -> audit log
   (logins, ticket creation, the denied access you just caused).

## 2. Containers and Kubernetes (1:30-3:00)
```powershell
kubectl get pods,svc,networkpolicy -n helpdesk-prod
kubectl exec -n helpdesk-prod deploy/helpdesk-web -- id                 # uid=10001(appuser) gid=10001(secops)
kubectl exec -n helpdesk-prod deploy/helpdesk-web -- touch /app/hack    # Read-only file system
kubectl get secret helpdesk-secrets -n helpdesk-prod                    # exists, but no value is in git:
Get-Content k8s\01-secret.example.yaml | Select-Object -Last 8          # placeholders only
python scripts/validate_k8s_manifests.py
```
Talking points: multi-stage Alpine image without pip/.git/tests; `runAsNonRoot`, read-only rootfs, `drop: ALL`,
seccomp, no service-account token - for the **database too**; `default-deny-all` then only web:5000 in,
web->db:5432 and DNS out; database has **no egress**; Kyverno policy (5 rules) applied if Kyverno is installed.
*(If the cluster enforces NetworkPolicy - minikube `--cni=calico` or kind - prove it:
`kubectl exec -n helpdesk-prod deploy/helpdesk-db -- wget -T 3 -qO- http://example.com` times out.)*

## 3-4. Introduce a prepared fictional secret, push, pipeline fails (3:00-5:00)
```powershell
git switch -c demo/secret-leak
python scripts/demo_inject.py secret plant              # fictional token hard-coded in app/legacy_sync_client.py
python scripts/run_security_pipeline.py --skip-trivy    # Stage 2 Gitleaks: BLOCKED - value shown as REDACTED
git add -A; git commit -m "feat: legacy sync client"; git push -u origin demo/secret-leak
```
In GitHub Actions: job **"2. Secret scanning (Gitleaks, full history)"** fails within about a minute; later
stages (image build, DAST) never start - nothing is published.
*(Alternative: `python scripts/demo_inject.py sqli plant` -> Semgrep blocks with `secops-sqli-string-built-query`.)*

## 5. Fix it, rerun, pipeline passes (5:00-6:00)
> "Order matters: revoke/replace first, then clean up."
```powershell
python scripts/demo_inject.py secret remove             # code now reads INTERNAL_API_KEY from the environment
python scripts/run_security_pipeline.py --skip-trivy    # PIPELINE PASSED
git add -A; git commit --amend --no-edit                # also removes the leaked commit from the branch history
git push --force-with-lease
```
The new run's Gitleaks job is green. The full pipeline takes several minutes - show the last complete green run on `main`.

## 6. Main security checks (6:00-7:00)
Open the green `main` run and walk the jobs: tests on SQLite **and** PostgreSQL -> Gitleaks (full history,
redacted) -> Semgrep (custom rules + OWASP Top 10, ERROR blocks) -> Trivy fs -> image build -> Trivy image +
"runs as 10001, no .git/.env" -> ephemeral deployment -> DAST probes + **OWASP ZAP baseline** -> manifest audit -> kind deployment.
Mention: all actions pinned by commit SHA; policy in `docs/security_blocking_policy.md`; a green pipeline is not proof of security.

## 7. Repeat a security test against our own environment (7:00-8:30)
```powershell
python dast/run_dast.py --target http://localhost:5001  # v1.0-vulnerable: SQLi, XSS, IDOR, debug leak, headers -> 5 CONFIRMED
python dast/run_dast.py --target http://localhost:5000  # main on Kubernetes -> all REMEDIATED_SAFE
```
Both are **our** instances only (Section 9). Same tool, same payloads, before vs after.

## 8. The attack in logs and monitoring (8:30-10:00)
```powershell
curl.exe -s "http://localhost:5000/api/v1/tickets/search?q=%27%20UNION%20SELECT%201--"
kubectl logs -n helpdesk-prod -l app=helpdesk-web --tail=50 --prefix | Select-String SECURITY_ATTACK
curl.exe -s http://localhost:5000/metrics | Select-String "helpdesk_security_attacks_total|helpdesk_auth_failures"
```
The request is **rejected (401) and still detected**: JSON event + Prometheus counter, no secrets in the log.
Then the response plan (`docs/incident_response_plan.md`): **Detect** (alert `SecurityAttackBurstDetected`) ->
**Contain** (preserve logs, restrict ingress, `deploy_k8s.ps1 -Rotate` kills every session) -> **Eradicate** (fix through
the blocking pipeline, roll out) -> **Restore** (health + DAST rerun) -> **Learn** (new Semgrep rule + regression test).

*Optional (bonus): `docker compose --profile monitoring up -d` -> Grafana http://localhost:3000 dashboard "SecDesk DevSecOps",
Prometheus alerts at http://localhost:9090/alerts (uses the Compose app; stop the port-forward first because both use port 5000).*

---

## After the demo
```powershell
git switch main; git push origin --delete demo/secret-leak; git branch -D demo/secret-leak
git worktree remove ..\SecDesk-v1
```

## Likely questions
* **"Is the vulnerability really fixed or just switched off?"** Fixed in code on `main`; the vulnerable version only
  exists as tag `v1.0-vulnerable`. Semgrep: 7 blocking findings before, 0 after.
* **"Why is the old secret still in the git history?"** It was rotated first, so the copy is useless; the historical
  finding is fingerprinted in `.gitleaksignore`. Purging history (`git filter-repo`) is documented but rewrites shared history.
* **"What doesn't the pipeline catch?"** Business-logic flaws, missing CSRF tokens (mitigated by SameSite=Lax),
  no login rate limiting (only detected), passive ZAP scan, unknown CVEs.
