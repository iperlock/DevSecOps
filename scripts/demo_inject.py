#!/usr/bin/env python3
"""Plant / remove a prepared, FICTIONAL test flaw for the live demo (Section 8, step 3).

  python scripts/demo_inject.py secret plant   # fictional API token hardcoded in a new module
  python scripts/demo_inject.py secret remove  # remediated version: token read from the environment
  python scripts/demo_inject.py sqli plant     # f-string SQL query in a new endpoint helper
  python scripts/demo_inject.py sqli remove    # remediated version: parameterised query
  python scripts/demo_inject.py secret clean   # delete the demo file entirely (back to main)

The planted token is random each time and is not valid anywhere (it is
fictional), but the demo still follows the right order: revoke/replace first,
then clean up the code (and, for a pushed branch, the history).
"""
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRET_FILE = ROOT / "app" / "legacy_sync_client.py"
SQLI_FILE = ROOT / "app" / "reporting.py"

LEAKY = '''"""Legacy ticket-sync client (DEMO - deliberately leaks a fictional token)."""
import os

SYNC_ENDPOINT = "https://sync.example.invalid/api"
INTERNAL_API_KEY = "{token}"


def auth_header():
    return {{"Authorization": f"Bearer {{INTERNAL_API_KEY}}"}}
'''

FIXED = '''"""Legacy ticket-sync client (remediated: token injected at runtime)."""
import os

SYNC_ENDPOINT = "https://sync.example.invalid/api"


def auth_header():
    token = os.environ["INTERNAL_API_KEY"]  # from .env / Kubernetes Secret, never in git
    return {"Authorization": f"Bearer {token}"}
'''

SQLI_BAD = '''"""Ticket reporting helper (DEMO - deliberately injectable)."""
from app.database import get_db


def tickets_by_category(category):
    return get_db().execute(f"SELECT id, title FROM tickets WHERE category = '{category}'").fetchall()
'''

SQLI_FIXED = '''"""Ticket reporting helper (remediated: parameterised query)."""
from app.database import get_db


def tickets_by_category(category):
    return get_db().execute("SELECT id, title FROM tickets WHERE category = ?", (category,)).fetchall()
'''


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("secret", "sqli") or sys.argv[2] not in ("plant", "remove", "clean"):
        sys.exit(__doc__)
    kind, action = sys.argv[1:]
    target = SECRET_FILE if kind == "secret" else SQLI_FILE
    if action == "clean":
        target.unlink(missing_ok=True)
        print(f"[-] Removed {target.relative_to(ROOT)}")
        return
    if action == "plant":
        # The token is assembled at runtime so this generator script itself does not
        # contain a secret-shaped literal (otherwise main would be blocked by Gitleaks).
        fake = "fic" + "tional_tok" + "en_demo_" + secrets.token_hex(12)
        body = LEAKY.format(token=fake) if kind == "secret" else SQLI_BAD
        target.write_text(body, encoding="utf-8")
        print(f"[!] Planted fictional {kind} flaw in {target.relative_to(ROOT)}")
    else:
        target.write_text(FIXED if kind == "secret" else SQLI_FIXED, encoding="utf-8")
        print(f"[+] Remediated {target.relative_to(ROOT)} ({'token now read from the environment' if kind == 'secret' else 'parameterised query'})")


if __name__ == "__main__":
    main()
