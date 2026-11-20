# SecDesk DevSecOps Project Presentation Deck (Slides Outline)

> The presentation itself is the Claude Slides deck "SecDesk – DevSecOps Final Presentation" (15 slides, speaker notes included). This file is the text outline.
**Institution:** TEK-UP UNIVERSITY  
**Class:** ING-5-J-SSIRE-A  
**Student Engineers:** Chams Bach Chaouch & Oussema Bach Chaouch  
**Module:** DevSecOps (Project Milestone Final)  

---

## Slide 1: Title & Engineering Introduction
* **Title:** SecDesk: End-to-End DevSecOps Lifecycle of a Secure Containerized Ticketing Platform
* **Academic Institution:** TEK-UP UNIVERSITY (ING-5-J-SSIRE-A)
* **Student Engineers:**
  * Chams Bach Chaouch
  * Oussema Bach Chaouch
* **Objective:** Design, exploit, harden, deploy, and observe a containerized application under strict DevSecOps governance.

---

## Slide 2: Problem Statement & Application Architecture
* **The Selected Theme:** **HelpDesk** (Enterprise Incident Management Portal).
* **Application Tech Stack:** Python (Flask), PostgreSQL / SQLite, Gunicorn, REST API.
* **Architecture Cycle:** *Write -> Build -> Test -> Deliver -> Deploy -> Observe*.
* **Trust Boundaries:** Public Web Ingress -> DMZ Application Pods -> Isolated Database Tier -> Observability Layer.

---

## Slide 3: Threat Modeling (STRIDE vs OWASP Top 10)
* **Threat Matrix:**
  * **Spoofing (A07:2021):** Session token hijacking and hardcoded secret keys.
  * **Tampering (A03:2021):** Stored XSS in ticket comment threads.
  * **Repudiation (A09:2021):** Unauthenticated modifications; solved with structured audit logging.
  * **Information Disclosure (A01:2021):** IDOR in ticket retrieval (`/api/v1/tickets/<id>`).
  * **Denial of Service (A03:2021):** Expensive SQL injection payloads.
  * **Elevation of Privilege (A01:2021):** Regular user acting as triage administrator.

---

## Slide 4: Baseline Vulnerabilities Dossier (Pre-Remediation)
* **VULN-01 (SQL Injection):** Unparameterized f-string in ticket search. Allows dumping user table hashes.
* **VULN-02 (Stored XSS):** Jinja2 `| safe` filter rendering raw `<script>` payloads in admin views.
* **VULN-03 (Broken Access Control / IDOR):** Ticket details endpoint without ownership check.
* **VULN-04 (Security Misconfiguration):** Diagnostic `/api/v1/system/debug` exposing server environment.
* **VULN-05 (Hardcoded Fallback Secret):** Fallback key in `config.py` for pipeline detection demonstration.

---

## Slide 5: The CI/CD Pipeline & Justified Blocking Policy
* **Pipeline Engine:** GitLab CI (`.gitlab-ci.yml`) & GitHub Actions (`devsecops.yml`).
* **Automated Security Gates:**
  1. *Unit & Functional Tests:* `pytest` validates core workflows.
  2. *Secret Scanning:* `Gitleaks` enforces zero-tolerance blocking on exposed tokens.
  3. *SAST:* `Semgrep` (custom rules + OWASP Top 10) blocks on any ERROR-severity finding.
  4. *SCA:* `Trivy FS` blocks on HIGH/CRITICAL dependency CVEs.
  5. *Image Scanning:* `Trivy Image` audits container base image.
* **Policy Rationale:** Hard blocking on actionable, severe risks while suppressing false positives.

---

## Slide 6: Container Hardening & Multi-Stage Architecture
* **Minimal Base:** `python:3.12-alpine` (pip removed from the runtime) (drastically reduces attack surface vs standard Debian).
* **Multi-Stage Build:** Compilation tools (`gcc`, `musl-dev`) purged from runtime container.
* **Non-Root Execution:** Dedicated system user `appuser:secops` (`UID 10001`, `GID 10001`).
* **Filesystem Immutability:** `read_only: true`; only `/tmp` is writable (tmpfs / memory emptyDir).
* **Clean Artifacts:** `.dockerignore` excludes `.git`, `.env`, and test artifacts.

---

## Slide 7: Kubernetes Deployment & Zero-Trust Network Segmentation
* **Namespace:** `helpdesk-prod` enforced with Pod Security Standards (`Restricted`).
* **securityContext:** `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`.
* **Zero-Trust NetworkPolicy:**
  * Default-Deny Ingress and Egress for the entire namespace.
  * Granular whitelisting: Frontend -> API (port 5000) -> PostgreSQL (port 5432).
  * Database pod has zero outbound egress (prevents exfiltration).
* **Bonus:** Kyverno ClusterPolicy enforcing admission compliance.

---

## Slide 8: DAST Dynamic Verification (Before vs After)
* **Scanning Engine:** Standalone Python DAST suite & OWASP ZAP baseline.
* **Dynamic Confirmation (Pre-Remediation):**
  * Automated probe successfully exploits SQL injection and extracts user hashes.
  * Automated probe injects Stored XSS payload and detects unescaped script in DOM.
* **Remediation & Re-Verification:**
  * Parameterized SQL queries and context-aware escaping applied.
  * DAST scanner re-executed: **0 vulnerabilities confirmed**.

---

## Slide 9: Observability & The 5-Phase Incident Response Plan
* **Telemetry Stack:** Prometheus (`/metrics`) + alert rules, provisioned Grafana dashboard, structured JSON logs on stdout.
* **Simulated Intrusion Telemetry:** Live SQLi probes increment `helpdesk_security_attacks_total`.
* **Incident Response Runbook:**
  * *1. Detect:* Prometheus metric alert triggers.
  * *2. Contain:* NetworkPolicy cuts compromised ingress; sessions terminated.
  * *3. Eradicate:* fix through the blocking pipeline, new image rolled out, secrets rotated (`deploy_k8s --rotate`).
  * *4. Restore:* Cluster health probes verified; traffic resumed.
  * *5. Learn:* Post-mortem analysis and SAST regression rules committed.

---

## Slide 10: Pipeline Limitations & Residual Risk Analysis
* **Tools Are Not Infallible:**
  * SAST misses complex multi-service business logic flaws.
  * SCA detects only known CVEs; zero-day vulnerabilities remain undetected.
  * Gitleaks misses low-entropy custom API tokens.
  * DAST covers only reachable and authenticated execution paths.
* **Defense-in-Depth:** Pipeline automation must be complemented with threat modeling, peer code review, and runtime intrusion detection.

---

## Slide 11: Live Technical Demonstration (8-10 Minutes)
* *Switch to Live Terminal & Browser Demonstration (Following Final Demonstration Guide).*
* Questions & Academic Defense.
