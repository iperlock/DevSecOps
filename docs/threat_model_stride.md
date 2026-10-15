# STRIDE Threat Model: SecDesk HelpDesk Application
**Academic Context:** TEK-UP University — ING-5-SSIR DevSecOps  
**Application:** SecDesk Containerized IT Support Ticketing System  
**Milestone:** 2 (Working Application & Threat Surface Definition)

---

## 1. System Overview & Trust Boundaries

SecDesk manages internal IT support tickets, employee credentials, network diagnostics, and administrative workflows. The architecture establishes three distinct trust boundaries:

```
[ External / Untrusted ]           [ DMZ / Public Zone ]           [ Trusted Internal Zone ]
Browser / Remote User  ----(HTTP)---> Ingress / Web API  ----(SQL)---> SQLite / PostgreSQL
(Threat: Spoofing, IDOR)              (Threat: XSS, SQLi)            (Threat: Info Disclosure)
```

1. **Boundary 1 (Client to Web API):** Untrusted boundary where public/employee requests enter via HTTP. Threat actors may attempt credential stuffing, privilege escalation, or payload injection.
2. **Boundary 2 (Web API to Database):** Trusted execution boundary. Injection vulnerabilities here allow unauthorized data exfiltration or tampering with backend records.
3. **Boundary 3 (Diagnostic & System Interfaces):** Administrative boundary. Improper exposure leaks internal configurations, tokens, and host metrics.

---

## 2. STRIDE Threat Mapping to OWASP Top 10 (2021)

| Threat Category (STRIDE) | OWASP Top 10 Category | Component Impacted | Threat Description | Inherent Risk |
| :--- | :--- | :--- | :--- | :--- |
| **S** - Spoofing | **A07:2021** (Identification & Auth Failures) | Session & Hardcoded Secrets | Hardcoded fallback `SECRET_KEY` and test tokens allow session forgery if exposed in version control. | **High** |
| **T** - Tampering | **A03:2021** (Injection) | Ticket Comments (`/tickets/<id>/comment`) | Stored Cross-Site Scripting (XSS) permits malicious actors to inject client-side scripts that execute in the browser of administrators. | **High** |
| **R** - Repudiation | **A09:2021** (Security Logging Failures) | Audit Trail (`audit_logs`) | Unauthenticated diagnostic requests and certain status modifications are not strictly tied to non-repudiable audit logs. | **Medium** |
| **I** - Information Disclosure | **A01:2021** (Broken Access Control - IDOR) | Ticket API (`/api/v1/tickets/<id>`) | Insecure Direct Object Reference (IDOR) enables unauthorized users to view sensitive tickets belonging to other employees. | **Critical** |
| **I** - Information Disclosure | **A05:2021** (Security Misconfiguration) | Debug Endpoint (`/api/v1/system/debug`) | Unauthenticated endpoint exposes environment variables, database path, and internal secrets. | **High** |
| **D** - Denial of Service | **A03:2021** (Injection) | Ticket Search (`/api/v1/tickets/search`) | Malformed SQL injection queries or expensive UNION operators can exhaust backend database connections. | **Medium** |
| **E** - Elevation of Privilege | **A01:2021** (Broken Access Control) | User Role Context (`session['role']`) | Missing object-level authorization allows a standard `user` to act upon administrative resources. | **Critical** |

---

## 3. Threat Actors & Attack Scenarios

1. **Malicious Insider (Standard Employee):** Authenticated with role `user`. Attempts to access executive tickets containing server passwords and BitLocker keys via IDOR parameter manipulation (`/api/v1/tickets/1`).
2. **External / Unauthenticated Attacker:** Probes exposed endpoints (`/api/v1/system/debug` and `/api/v1/tickets/search`). Leverages SQL injection to dump password hashes and system tokens from the `users` table.
3. **Cross-User Attacker (Stored Script Execution):** Injects malicious JavaScript into ticket comments. When an IT Support Administrator opens the ticket to triage the issue, the script executes, stealing session tokens or triggering administrative actions on behalf of the admin.
