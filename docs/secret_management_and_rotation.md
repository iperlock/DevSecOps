# Secret Management & Emergency Rotation Procedure
**Institution:** TEK-UP University — ING-5-SSIR DevSecOps  
**Project:** SecDesk HelpDesk Platform  
**Compliance Reference:** Section 4.4 & Deliverable Section 7

---

## 1. Zero-Plaintext Storage Principles

In strict adherence to DevSecOps standards and Section 4.4:
1. **Fictional Values Exclusively:** No production or real-world credentials exist within this codebase. All tokens, passwords, and keys are clearly marked fictional test mocks.
2. **Decoupled Runtime Injection:** Secrets are never hardcoded in source code or baked into Docker container image layers. At runtime:
   * **In Docker Compose:** Injected via host environment variables (`.env` omitted from Git).
   * **In Kubernetes:** Injected dynamically into Pod environment variables from Kubernetes `Secret` objects (`k8s/01-secret.yaml`).
3. **Automated Gate Enforcement:** Gitleaks runs on every Git push, scanning working trees and commit history to prevent accidental credential commits.

---

## 2. Emergency Incident Scenario: Exposed Secret

During development, a developer inadvertently commits a fictional internal API key to a feature branch:
```python
# Exposed line in app/config.py
INTERNAL_API_KEY = "fictional_token_secops_live_test_7f8a9b0c1d2e"
```
Gitleaks detects the string and immediately halts the CI/CD pipeline.

---

## 3. Strict 3-Step Rotation Lifecycle (Order Matters!)

> [!CRITICAL]
> **Order of Operations:** You must **REVOKE or REPLACE** the secret at the authorization provider **FIRST**, before rewriting Git history or cleaning up code. Cleaning code first leaves the exposed credential active and exploitable in the wild!

```
+--------------------------+       +--------------------------+       +--------------------------+
| 1. REVOKE / REPLACE      | ----> | 2. UPDATE RUNTIME INJECT | ----> | 3. SANITIZE & CLEANUP    |
| (Authorization Provider) |       | (K8s Secret / CI/CD Env) |       | (Code / Git History)     |
+--------------------------+       +--------------------------+       +--------------------------+
```

### Step 1: Revoke and Replace the Compromised Credential
Immediately invalidate the compromised token in the identity provider or database:
```bash
# Invalidate compromised API token
curl -X POST "https://auth.internal.tekup.tn/api/v1/tokens/revoke" \
  -H "Authorization: Bearer $SUPER_ADMIN_TOKEN" \
  -d '{"token_id": "fictional_token_secops_live_test_7f8a9b0c1d2e"}'

# Generate cryptographically secure replacement token
NEW_TOKEN=$(openssl rand -hex 24)
echo "Generated Replacement: $NEW_TOKEN"
```

### Step 2: Update Runtime Secrets in Kubernetes & CI/CD
Update the live cluster secret without exposing it to Git:
```bash
# Update Kubernetes Secret in production namespace
kubectl create secret generic helpdesk-secrets \
  --namespace=helpdesk-prod \
  --from-literal=SECRET_KEY="$(openssl rand -hex 32)" \
  --from-literal=INTERNAL_API_KEY="$NEW_TOKEN" \
  --from-literal=POSTGRES_PASSWORD="$(openssl rand -hex 16)" \
  --dry-run=client -o yaml | kubectl apply -f -

# Rolling restart pods to consume updated credentials
kubectl rollout restart deployment/helpdesk-web -n helpdesk-prod
```

### Step 3: Sanitize Codebase and Purge Version Control
Remove hardcoded fallbacks from source code and replace with runtime environment lookups:
```python
# app/config.py (Remediated)
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "")
if not INTERNAL_API_KEY and not DEBUG:
    raise RuntimeError("CRITICAL: INTERNAL_API_KEY must be injected via environment!")
```

If the secret was committed to Git history, purge it using `git filter-repo` or BFG:
```bash
# Eradicate commit record from history
git filter-repo --replace-text <(echo "fictional_token_secops_live_test_7f8a9b0c1d2e==>REDACTED_MOCK_TOKEN")
git push origin main --force
```

---

## 4. Verification

After performing the rotation:
1. Gitleaks scanner is rerun:
   ```bash
   gitleaks dir --config .gitleaks.toml --verbose
   ```
2. Result: **0 leaks detected**. Pipeline resumes with all green security checks.
