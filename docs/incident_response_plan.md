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
* **Metric Alert:** Prometheus triggers alert `SecurityAttackBurstDetected` (`helpdesk_security_attacks_total{attack_type="SQL_INJECTION_ATTEMPT"} > 0`).
* **Log Telemetry:** Promtail ingests structured JSON log to Grafana Loki:
  ```json
  {
    "timestamp": "2026-11-13T22:20:45Z",
    "event": "SECURITY_ATTACK_DETECTED",
    "attack_type": "SQL_INJECTION_ATTEMPT",
    "endpoint": "/api/v1/tickets/search",
    "client_ip": "192.168.1.105",
    "details": { "raw_query": "' UNION SELECT id, username, email FROM users--" }
  }
  ```
* **Security Triage:** Incident Commander confirms active exploitation probe originating from IP `192.168.1.105`.

### Phase 2: CONTAIN (Active Defense & Blast Radius Isolation)
Immediate actions to prevent data exfiltration and protect active administrator sessions:
1. **NetworkPolicy Dynamic Isolation:** Patch Kubernetes NetworkPolicy to cut ingress to the compromised endpoint or isolate the attacking IP:
   ```bash
   kubectl patch networkpolicy allow-helpdesk-web -n helpdesk-prod --type='json' \
     -p='[{"op": "replace", "path": "/spec/ingress/0/from", "value": [{"podSelector": {"matchLabels": {"role": "internal-admin"}}}]}]'
   ```
2. **Session Invalidation:** Terminate active sessions in the database / Redis store:
   ```bash
   # Invalidate sessions in SQLite / Postgres
   kubectl exec -it deployment/helpdesk-web -n helpdesk-prod -- python -c "
   from app.database import get_db; from app import create_app;
   app = create_app();
   with app.app_context():
       db = get_db(); db.execute('DELETE FROM audit_logs WHERE action = \"ACTIVE_SESSION\"'); db.commit()
   "
   ```
3. **Emergency Rate Limiting:** Engage ingress throttling or scale deployment replicas to isolate malicious traffic.

### Phase 3: ERADICATE (Root Cause Remediation)
1. **Apply Hotfix Patch:** Toggle remediation flag or merge parameterized query fix:
   ```bash
   kubectl set env deployment/helpdesk-web -n helpdesk-prod SECURITY_PATCH_ENABLED=true
   ```
2. **Rotate Potentially Compromised Secrets:** Follow the 3-step rotation runbook:
   * Revoke database passwords and session signing keys.
   * Update Kubernetes Secret object `helpdesk-secrets`.
   * Re-deploy pod containers with clean images:
     ```bash
     kubectl rollout restart deployment/helpdesk-web -n helpdesk-prod
     ```

### Phase 4: RESTORE (Verification & Traffic Resumption)
1. **Health Verification:** Confirm readiness and liveness probes are returning HTTP 200:
   ```bash
   curl -f http://localhost:5000/api/v1/health
   ```
2. **Regression DAST Execution:** Run dynamic scanner to ensure exploit is no longer reproducible:
   ```bash
   python dast/run_dast.py --target http://localhost:5000
   ```
3. **Resumption:** Revert NetworkPolicy to normal production whitelisting.

### Phase 5: LEARN (Post-Mortem & Continuous Hardening)
1. **Post-Mortem Documentation:** Document attack timeline, mean-time-to-detect (MTTD = 12s), and mean-time-to-contain (MTTC = 3m 40s).
2. **Shift-Left Prevention:** Add Semgrep SAST rule `secops-sqli-string-concatenation` and Gitleaks pattern to pipeline to permanently prevent regression.
3. **Knowledge Sharing:** Present incident retrospective to development and security teams.
