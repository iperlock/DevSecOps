# SecDesk Mandatory Final Demonstration Guide (8 to 10 Minutes)
**Class:** ING-5-J-SSIRE-A &bull; **Authors:** Chams Bach Chaouch &bull; Oussema Bach Chaouch &bull; **Institution:** TEK-UP UNIVERSITY  
**Project:** Secure Containerized HelpDesk Lifecycle  
**Compliance Reference:** Section 8 (Mandatory 8-Step Demonstration) & Section 10 (Acceptance Criteria)

---

## Demonstration Checklist & Timing Overview

| Minute | Demo Step (Section 8) | Action / Demonstration Item | Command / URL |
| :---: | :--- | :--- | :--- |
| **00:00 - 01:30** | **Step 1: Working Application** | Demonstrate HelpDesk UI, RBAC (Alice vs Admin), ticket creation & dashboard triage. | `http://localhost:5000` |
| **01:30 - 03:00** | **Step 2: Containers & Kubernetes** | Inspect Dockerfile multi-stage build, non-root user (10001), manifests, and default-deny NetworkPolicy. | `kubectl get pods,svc,netpol -n helpdesk-prod` |
| **03:00 - 04:30** | **Step 3 & 4: Pipeline Blocking** | Introduce deliberate test secret / SAST flaw, trigger pipeline, and demonstrate hard failure (Exit 1). | `python scripts/run_security_pipeline.py --simulate-leak` |
| **04:30 - 06:00** | **Step 5 & 6: Fix & Pipeline Pass** | Apply remediation, rerun pipeline, show all green gates (Gitleaks, Semgrep, Trivy, Container). | `python scripts/run_security_pipeline.py --remediated` |
| **06:00 - 07:30** | **Step 7: DAST Dynamic Testing** | Execute active DAST scanner against team's live instance. Show before/after dynamic confirmation. | `python dast/run_dast.py --target http://localhost:5000` |
| **07:30 - 09:30** | **Step 8: Telemetry & Incident Response** | Generate attack payload, inspect structured JSON log and Prometheus `/metrics`, present 5-phase response plan. | `http://localhost:5000/metrics` |

---

## Detailed Minute-by-Minute Walkthrough

### Step 1: Show the Working Application (00:00 - 01:30)
1. **Speaker Dialogue:**
   > *"Good morning professors. We present SecDesk, an enterprise IT HelpDesk application engineered for the ING-5-SSIR DevSecOps curriculum. We begin by demonstrating core functionality and role-based access control."*
2. **Action:**
   * Open `http://localhost:5000` in browser.
   * Sign in as standard employee **Alice** (`alice` / `AliceSecure#1`).
   * Show user dashboard: Alice can view only her own tickets. Click **+ New Ticket** and submit an incident (e.g., *"VPN tunnel gateway timeout"*).
   * Log out, sign in as **Admin** (`admin` / `AdminPass2026!`).
   * Show administrator view: Admin sees global organization triage queue, manages ticket status (`Open` -> `In Progress` -> `Resolved`), and accesses the **Security Audit Log** with live event telemetry.

---

### Step 2: Show the Containers and Kubernetes Deployment (01:30 - 03:00)
1. **Speaker Dialogue:**
   > *"Next, we inspect the containerization and local Kubernetes architecture in accordance with Section 4.1 and 4.5."*
2. **Terminal Inspection:**
   ```bash
   # 1. Show multi-stage Dockerfile and non-root USER directive
   grep -E "FROM|USER|HEALTHCHECK" Dockerfile

   # 2. Inspect running Kubernetes pods in restricted namespace
   kubectl get pods,svc,networkpolicy -n helpdesk-prod

   # 3. Verify container runs as non-privileged UID 10001 with read-only rootfs
   kubectl get deployment helpdesk-web -n helpdesk-prod -o yaml | grep -A 10 securityContext
   ```
3. **Key Talking Points:**
   * Multi-stage build isolates build toolchains from runtime image.
   * Container executes as unprivileged user `10001:10001`.
   * Filesystem root is mounted `read_only: true`, with `/tmp` mounted via ephemeral `emptyDir`.
   * Zero-trust `NetworkPolicy/default-deny-all` blocks all unauthorized ingress/egress.
   * Bonus: Kyverno cluster policy enforces admission restrictions.

---

### Step 3 & 4: Introduce Fictional Secret / Flaw & Show Pipeline Failing (03:00 - 04:30)
1. **Speaker Dialogue:**
   > *"In compliance with Section 4.3, our CI/CD pipeline enforces a justified blocking policy. We now demonstrate this blocking gate by introducing an exposed test secret."*
2. **Action / Command:**
   ```bash
   # Run pipeline in failure simulation mode
   python scripts/run_security_pipeline.py --simulate-leak
   ```
3. **Observation:**
   * Stage 1 (Unit tests) passes.
   * Stage 2 (Secret Scanning - Gitleaks): **BLOCKED (Exit Code 1)**.
   * Show that the pipeline masks the secret value (`INTERNAL_API_KEY = 'fictional_token_****'`) and halts execution before building container images or deploying.

---

### Step 5 & 6: Fix the Problem, Rerun Pipeline & Show Passing (04:30 - 06:00)
1. **Speaker Dialogue:**
   > *"Following our 3-step emergency secret rotation runbook (Revoke -> Replace -> Clean), we sanitize the repository, decouple secrets into environment variables, and re-run the pipeline."*
2. **Action / Command:**
   ```bash
   # Run pipeline in remediated mode
   python scripts/run_security_pipeline.py --remediated
   ```
3. **Observation:**
   * Stage 1: Unit & Functional Tests -> **PASSED**
   * Stage 2: Gitleaks Secret Scanning -> **PASSED (0 secrets found)**
   * Stage 3: Semgrep SAST Analysis -> **PASSED (0 critical/high findings)**
   * Stage 4: Trivy Dependency SCA -> **PASSED (0 CVEs in pinned libraries)**
   * Stage 5: Container Hardening Audit -> **PASSED (non-root UID 10001 verified)**
   * **Overall Status:** `PIPELINE SUCCEEDED (Exit 0)`. Artifacts approved for deployment.

---

### Step 7: Repeat Security Test on Team Environment (DAST) (06:00 - 07:30)
1. **Speaker Dialogue:**
   > *"For Milestone 7 (Section 4.6), we perform Dynamic Application Security Testing exclusively against our own running test instance."*
2. **Action / Command:**
   * Run the automated DAST suite:
     ```bash
     python -m pytest tests/test_dast_suite.py -v
     ```
3. **Observation:**
   * Test 1 confirms that before remediation, the SQL injection payload (`' UNION SELECT...`) and Stored XSS payload are dynamically confirmed exploitable.
   * Test 2 confirms that following remediation (`SECURITY_PATCH_ENABLED=true`), both attacks are completely neutralized and no longer confirmed.

---

### Step 8: Telemetry & Incident Response Plan (07:30 - 09:30)
1. **Speaker Dialogue:**
   > *"Finally, Section 4.7 requires that offensive attempts appear in our runtime telemetry and that we execute a structured incident response plan."*
2. **Generate Live Attack Telemetry:**
   ```bash
   # Send an offensive SQL injection probe
   curl -s "http://localhost:5000/api/v1/tickets/search?q='%20UNION%20SELECT%201--"
   ```
3. **Show Detection in Telemetry:**
   * Show structured JSON audit log in stdout / Loki:
     `{"event": "SECURITY_ATTACK_DETECTED", "attack_type": "SQL_INJECTION_ATTEMPT", "client_ip": "127.0.0.1", "endpoint": "/api/v1/tickets/search"}`
   * Open `http://localhost:5000/metrics` in browser: show metric `helpdesk_security_attacks_total{attack_type="SQL_INJECTION_ATTEMPT"} 1`.
4. **Explain 5-Phase Incident Response Plan:**
   * **Detect:** Prometheus alert `SecurityAttackBurstDetected` triggers.
   * **Contain:** Dynamic NetworkPolicy patch cuts ingress to compromised endpoint; active sessions revoked.
   * **Eradicate:** Deploy hotfix image with parameterized queries; rotate secrets.
   * **Restore:** Health probes verify service stability; traffic resumed.
   * **Learn:** Root cause analysis logged; Semgrep SAST rule added to prevent regression.

---

## Quick Command Reference Card (For Presentation Terminal)

```bash
# 1. Run all 21 verification tests
python -m pytest -v

# 2. Demonstrate pipeline blocking on secret leak
python scripts/run_security_pipeline.py --simulate-leak

# 3. Demonstrate pipeline passing in remediated state
python scripts/run_security_pipeline.py --remediated

# 4. Demonstrate DAST before & after remediation
python -m pytest tests/test_dast_suite.py -v

# 5. Inspect Kubernetes manifests compliance
python scripts/validate_k8s_manifests.py

# 6. Check Prometheus live metrics
curl http://localhost:5000/metrics | grep helpdesk_security_attacks
```
