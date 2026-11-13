# CI/CD Security Pipeline Blocking Policy & Gate Specification
**Institution:** TEK-UP University — ING-5-SSIR DevSecOps  
**Project:** SecDesk HelpDesk Platform  
**Compliance Reference:** Section 4.3 & Deliverable Section 7

---

## 1. Executive Summary & Objective

In modern DevSecOps governance, automated security gates shift vulnerability detection left into the Continuous Integration workflow. A pipeline that only emits warnings without enforcing build termination is fundamentally flawed: known critical exposures will inevitably propagate to production.

This policy defines the **hard blocking criteria** that automatically cause the CI/CD pipeline (`.gitlab-ci.yml` / GitHub Actions) to terminate with an exit code of `1`, halting deployment.

```
+---------------+     +--------------+     +---------------+     +---------------+
| Secret Scan   | --> | SAST Scan    | --> | Dependency    | --> | Image Scan    |
| (Gitleaks)    |     | (Semgrep)    |     | (Trivy FS)    |     | (Trivy Image) |
+-------+-------+     +-------+------+     +-------+-------+     +-------+-------+
        |                     |                    |                     |
   [Any Secret]         [Critical/High]      [High/Critical]       [High/Critical]
        |                     |                    |                     |
        v                     v                    v                     v
+--------------------------------------------------------------------------------+
|                           PIPELINE EXECUTION BLOCKED (Exit 1)                  |
+--------------------------------------------------------------------------------+
```

---

## 2. Gate-by-Gate Blocking Criteria Matrix

| Pipeline Stage | Security Tool | Blocking Threshold | Rationale & Justification |
| :--- | :--- | :--- | :--- |
| **Stage 1: Unit & Functional Tests** | `pytest` | **Any test failure (Exit code != 0)** | Ensures baseline application stability and business logic integrity before running expensive security scans. |
| **Stage 2: Secret Scanning** | `Gitleaks` | **>= 1 Secret detected (Severity: Any)** | Zero-tolerance policy. Committed credentials (API tokens, private keys, database passwords) become permanent Git history artifacts and must never reach registry/production. Output masks sensitive values. |
| **Stage 3: Static Application Security Testing (SAST)** | `Semgrep` | **>= 1 Finding of severity `ERROR` or `CRITICAL`** (e.g. CWE-89 SQLi, CWE-79 XSS) | Source code flaws directly introduce exploitable vulnerabilities. Unparameterized SQL or unescaped HTML must be rectified at authoring time. |
| **Stage 4: Software Composition Analysis (SCA)** | `Trivy FS` | **>= 1 CVE of severity `HIGH` or `CRITICAL`** | Third-party packages represent 80%+ of an application's attack surface. Libraries with publicly known RCEs or auth bypasses must be updated. |
| **Stage 5: Container Image Vulnerability Scan** | `Trivy Image` | **>= 1 OS package CVE of severity `HIGH` or `CRITICAL`** | Hardens the runtime environment against kernel/userland container breakouts. Requires minimal base image (Alpine/Distroless). |
| **Stage 6: Dynamic Application Security Testing (DAST)** | `OWASP ZAP` / Python DAST | **>= 1 Confirmed Exploit (High/Critical)** | Validates that runtime defenses prevent active exploitation against live endpoints. |

---

## 3. Justification of Severity Thresholds

### Why Low / Medium Vulnerabilities Are Informational:
1. **Developer Fatigue & False Positives:** Blocking on every informational notice leads engineers to bypass or disable pipeline rules entirely.
2. **Triaging SLA:** Medium findings are logged to the vulnerability report with a mandatory 14-day remediation SLA rather than immediately blocking hotfixes.

### Why Secrets Have Zero Tolerance (Severity Any):
Unlike code bugs that require network reachability and exploit chaining, an exposed API token or database password immediately grants unauthorized access regardless of network perimeter controls.

---

## 4. Pipeline Execution Demonstration (Proof of Blocking)

The pipeline is verified under two reproducible conditions:

1. **Intentionally Injected Test Secret (`tests/demo_secret_leak.py`):**
   * Action: Developer commits `INTERNAL_API_KEY = "fictional_token_secops_live_test_7f8a9b0c1d2e"`.
   * Result: **Gitleaks halts pipeline at Stage 2 with Exit Code 1**. No image is built; no Kubernetes deployment occurs.
2. **Pre-Remediation SQL Injection (`app/routes/api.py`):**
   * Action: F-string SQL query is analyzed by Semgrep.
   * Result: **Semgrep halts pipeline at Stage 3 with Exit Code 1 (rule `secops-sqli-string-concatenation`)**.
3. **Remediated State (`SECURITY_PATCH_ENABLED=true`):**
   * Parameterized queries and masked configuration pass all gates; pipeline completes successfully (Exit Code 0).
