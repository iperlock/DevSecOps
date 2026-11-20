# Secret Management & Rotation Procedure
**Institution:** TEK-UP University - ING-5-SSIR DevSecOps
**Project:** SecDesk HelpDesk Platform
**Compliance reference:** Sections 4.4, 4.5 and 9 (fictional secrets only, never display values)

---

## 1. Principles

1. **Fictional values only.** No real credential exists anywhere in this project.
2. **No secret in git, in images, or as a default in code.** `app/config.py` reads `SECRET_KEY` from the
   environment with *no fallback*; the application refuses to start without it (fail closed).
3. **Generated per environment, injected at runtime.**

| Environment | Where secrets come from | How they are created |
| :--- | :--- | :--- |
| Developer laptop / Docker Compose | `.env` (git-ignored **and** docker-ignored) | `python scripts/generate_env.py` (random values, never printed) |
| Kubernetes (`helpdesk-prod`) | Secret `helpdesk-secrets`, mounted as env vars via `secretKeyRef` | `scripts/deploy_k8s.sh` / `.ps1` on first deploy; `k8s/01-secret.example.yaml` documents the keys and holds **no values** |
| CI (GitHub Actions) | Generated inside the job (`openssl rand`), masked with `::add-mask::` | per run, thrown away afterwards |

4. **Automated enforcement.** Gitleaks scans the full git history on every push/PR (`.gitleaks.toml`, always
   `--redact`). An optional pre-commit hook (`.pre-commit-config.yaml`) stops a secret before it is committed.

---

## 2. What happened in this project (VULN-05)

The pre-remediation baseline (tag `v1.0-vulnerable`) contained fictional secrets as code fallbacks
(`os.getenv("SECRET_KEY", "<REDACTED>")`), in `.env.example`, as `${VAR:-default}` values in
`docker-compose.yml` and as plaintext `stringData` in `k8s/01-secret.yaml`. Gitleaks with the project rules
reports **34 findings** on that tree (`docs/evidence/gitleaks_before_v1.0-vulnerable.txt`, values redacted).

The remediation followed the mandatory order:

```
 1. REVOKE / REPLACE          2. INJECT AT RUNTIME              3. CLEAN UP
 old values made useless  ->  .env / k8s Secret / CI masked ->  code, compose, manifests, docs;
 (new random secrets)         variables                         history handled (see 4.)
```

1. **Revoke / replace first.** Every environment now gets freshly generated secrets, so the leaked fictional
   values are accepted nowhere (a leaked `SECRET_KEY` would otherwise let anyone forge session cookies).
2. **Inject at runtime** as in the table above.
3. **Clean up**: fallbacks removed from `app/config.py`, compose now *requires* the values
   (`${SECRET_KEY:?...}`), the Secret manifest was replaced by a value-less example, docs were redacted.
   Gitleaks now reports **0 findings** (`docs/evidence/gitleaks_after_main.txt`).

---

## 3. Routine and emergency rotation

**Docker Compose / laptop**
```bash
python scripts/generate_env.py --force     # new SECRET_KEY, API key and DB password (values not displayed)
docker compose down -v && docker compose up -d --build   # -v: the DB volume was initialised with the old password
```

**Kubernetes** (session key and internal API key - logs every user out):
```bash
./scripts/deploy_k8s.sh --rotate           # Windows: .\scripts\deploy_k8s.ps1 -Rotate
```

**Kubernetes database password** (PostgreSQL stores it, so change it in the database first, then the Secret):
```bash
NEW=$(python3 -c "import secrets;print(secrets.token_urlsafe(24))")
kubectl exec -n helpdesk-prod deploy/helpdesk-db -- \
  psql -U secops_admin -d helpdesk -c "ALTER USER secops_admin WITH PASSWORD '$NEW';"
kubectl patch secret helpdesk-secrets -n helpdesk-prod --type merge -p \
  "{\"stringData\":{\"POSTGRES_PASSWORD\":\"$NEW\",\"DATABASE_URL\":\"postgresql://secops_admin:$NEW@helpdesk-db:5432/helpdesk\"}}"
kubectl rollout restart deployment/helpdesk-web -n helpdesk-prod
unset NEW
```

---

## 4. Git history: what we did and why

A secret that was pushed stays in the history of every clone. Rewriting history therefore comes **after**
revoking it - rewriting alone protects nothing, because forks and clones keep the old commits.

* For this project the old fictional values were **rotated** (step 1), so the copies in history are dead.
* `.gitleaksignore` lists the historical findings **by fingerprint only** (commit:file:rule:line - no values),
  so the history scan stays meaningful: *any new* leak still fails the pipeline.
* A full purge is possible but rewrites shared history (all collaborators must re-clone):
  ```bash
  pip install git-filter-repo
  git filter-repo --replace-text replacements.txt     # file lists the old values => "REDACTED"
  git push --force --all && git push --force --tags
  ```

---

## 5. Demo: a leaked secret blocks the pipeline

```bash
git switch -c demo/secret-leak
python scripts/demo_inject.py secret plant           # fictional token in app/legacy_sync_client.py
python scripts/run_security_pipeline.py              # Stage 2 Gitleaks: BLOCKED (value redacted)
git add -A && git commit -m "feat: legacy sync client" && git push -u origin demo/secret-leak
#   -> GitHub Actions: "2. Secret scanning" fails

# 1) revoke/replace: the planted token is fictional and random - treat it as revoked, real value lives in .env / Secret
python scripts/demo_inject.py secret remove          # code now reads INTERNAL_API_KEY from the environment
# 2) clean the branch history too, so the leaked commit disappears
git add -A && git commit --amend --no-edit && git push --force-with-lease
#   -> pipeline green again
```
