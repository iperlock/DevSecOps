# SecDesk Incident Response Plan & Runbook
**Institution:** TEK-UP University — ING-5-SSIR DevSecOps  
**Project:** SecDesk HelpDesk Platform  
**Compliance Reference:** Section 4.7 & 10 (Detect -> Contain -> Eradicate -> Restore -> Learn)

---

## 1. Incident Scenario: SQL Injection & Stored XSS Exploitation

An external or rogue internal actor submits malicious injection payloads targeting the SecDesk API (`/api/v1/tickets/search`) attempting database extraction and session token theft via ticket comments.

---

## 2. The 5-Phase Response Lifecycle

```
+------------+       +-------------+       +---------------+       +-------------+       +-----------+
| 1. DETECT  | ----> | 2. CONTAIN  | ----> | 3. ERADICATE  | ----> | 4. RESTORE  | ----> | 5. LEARN  |
+------------+       +-------------+       +---------------+       +-------------+       +-----------+
```

### Phase 1: DETECT (Telemetry & Observability)
* **Metric alert:** Prometheus fires `SecurityAttackBurstDetected` (`rate(helpdesk_security_attacks_total[1m]) > 0`).
  Related alerts: `LoginBruteForceSuspected` (failed logins), `HighHttp4xxClientErrorRate` (enumeration / IDOR fuzzing).
* **Log telemetry:** every detection is a single-line JSON event on stdout (no passwords or secrets are logged):
  ```bash
  kubectl logs deploy/helpdesk-web -n helpdesk-prod | grep SECURITY_ATTACK_DETECTED
  # docker compose logs helpdesk-web | grep SECURITY_ATTACK_DETECTED
  ```
  ```json
  {"timestamp": "2026-11-20T03:59:07Z", "event": "SECURITY_ATTACK_DETECTED",
   "attack_type": "SQL_INJECTION_ATTEMPT", "endpoint": "/api/v1/tickets/search",
   "method": "GET", "client_ip": "10.244.0.1", "details": {"raw_query": "q=' UNION SELECT 1--"}}
  ```
  Detected types: `SQL_INJECTION_ATTEMPT`, `XSS_PROBE_ATTEMPT`, `STORED_XSS_PAYLOAD`,
  `BROKEN_ACCESS_CONTROL_ATTEMPT` (403 on someone else's ticket), `RECONNAISSANCE_DEBUG_PROBE`, plus `AUTH_FAILURE`.
* **Triage:** the on-call engineer checks the audit log (`/admin`, table `audit_logs`) for the same IP / user and
  decides whether this is a probe (blocked, HTTP 4xx) or a successful exploit (HTTP 200 with data).

### Phase 2: CONTAIN (limit the blast radius - preserve evidence)
1. **Preserve evidence first:** export logs and the audit table before changing anything
   (`kubectl logs ... > incident-<date>.log`). Never delete audit rows.
2. **Restrict ingress** to the web tier (example: only an admin network may reach port 5000):
   ```bash
   kubectl patch networkpolicy allow-helpdesk-web -n helpdesk-prod --type=json \
     -p='[{"op":"add","path":"/spec/ingress/0/from","value":[{"ipBlock":{"cidr":"10.0.0.0/24"}}]}]'
   ```
3. **Invalidate every session and token:** Flask sessions are signed cookies, so rotating `SECRET_KEY`
   logs everybody out immediately:
   ```bash
   ./scripts/deploy_k8s.sh --rotate        # or: .\scripts\deploy_k8s.ps1 -Rotate
   ```
4. Disable or reset the compromised account(s) found in the audit log.

### Phase 3: ERADICATE (root cause)
1. Fix the code (e.g. parameterised query), add a regression test and a Semgrep rule, open a pull request.
2. The **blocking pipeline** must pass (tests, Gitleaks, Semgrep, Trivy, DAST) before the image is published.
3. Roll out the new image: `kubectl set image deployment/helpdesk-web helpdesk-app=<new image> -n helpdesk-prod`
   (locally: `./scripts/deploy_k8s.sh` rebuilds and redeploys).
4. Rotate any credential that may have been exposed (database password: see `docs/secret_management_and_rotation.md`).

### Phase 4: RESTORE (verify, then reopen)
1. Readiness and health: `kubectl rollout status deployment/helpdesk-web -n helpdesk-prod` and
   `curl -f http://localhost:5000/api/v1/health`.
2. Re-run the attack against our own environment - it must no longer be confirmed:
   `python dast/run_dast.py --target http://localhost:5000`.
3. Revert the temporary NetworkPolicy restriction (`kubectl apply -f k8s/07-network-policy.yaml`).

### Phase 5: LEARN (post-mortem)
1. Write a blameless timeline; record time-to-detect and time-to-contain measured during the exercise.
2. Turn the root cause into permanent controls: Semgrep rule, Gitleaks rule, regression test, alert rule.
3. Review whether the residual risks in the security report (no CSRF tokens, no rate limiting) contributed.
