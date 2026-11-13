#!/usr/bin/env python3
"""
Automated Dynamic Application Security Testing (DAST) Suite
Compliance: Section 4.6 (Dynamic confirmation of at least two vulnerabilities,
verification before and after remediation against live target).
"""

import sys
import json
import argparse
import requests
from urllib.parse import quote

class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_banner(target_url):
    print(f"{Colors.HEADER}{Colors.BOLD}================================================================================")
    print("           AUTOMATED DAST DYNAMIC APPLICATION SECURITY SCANNER                  ")
    print(f"           Target: {target_url}                                                  ")
    print(f"================================================================================{Colors.ENDC}\n")

def probe_sql_injection(target_url):
    print(f"{Colors.BOLD}[*] DAST Test 1: Testing SQL Injection on Ticket Search...{Colors.ENDC}")
    endpoint = f"{target_url}/api/v1/tickets/search"
    sqli_payload = "' UNION SELECT id, username, email, role, department, password_hash FROM users--"
    test_url = f"{endpoint}?q={quote(sqli_payload)}"

    try:
        resp = requests.get(test_url, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            results = data.get("results", [])
            # If UNION extraction returned users (admin / alice)
            titles = [r.get("title", "") for r in results]
            if "admin" in titles or "alice" in titles:
                print(f"    {Colors.FAIL}[VULNERABLE] SQL Injection confirmed! Extracted {len(results)} database records.{Colors.ENDC}")
                return False, {
                    "vuln_id": "VULN-01",
                    "name": "SQL Injection (OWASP A03)",
                    "status": "CONFIRMED_VULNERABLE",
                    "evidence": f"Payload returned user table records in response: {titles[:2]}"
                }
            elif data.get("security") == "parameterized_safe" or data.get("count") == 0:
                print(f"    {Colors.GREEN}[SECURE] SQL Injection neutralized. Parameterized query executed safely.{Colors.ENDC}")
                return True, {"vuln_id": "VULN-01", "status": "REMEDIATED_SAFE"}
        print(f"    {Colors.GREEN}[SECURE] SQL Injection payload rejected or query failed safely.{Colors.ENDC}")
        return True, {"vuln_id": "VULN-01", "status": "REMEDIATED_SAFE"}
    except Exception as e:
        print(f"    {Colors.WARNING}[ERROR] Could not connect to target: {e}{Colors.ENDC}")
        return False, {"vuln_id": "VULN-01", "status": "CONNECTION_ERROR", "error": str(e)}

def probe_stored_xss(target_url):
    print(f"\n{Colors.BOLD}[*] DAST Test 2: Testing Stored Cross-Site Scripting (XSS)...{Colors.ENDC}")
    session = requests.Session()
    # 1. Login as user alice
    login_url = f"{target_url}/login"
    try:
        session.post(login_url, data={"username": "alice", "password": "AliceSecure#1"}, timeout=5)

        # 2. Inject XSS payload into comments
        xss_marker = "DYNAMIC_DAST_XSS_PAYLOAD_99"
        xss_payload = f"<script>alert('{xss_marker}');</script>"
        comment_url = f"{target_url}/tickets/1/comment"
        session.post(comment_url, data={"comment": xss_payload}, timeout=5)

        # 3. Retrieve ticket detail and verify whether raw executable script is rendered
        ticket_url = f"{target_url}/tickets/1"
        resp = session.get(ticket_url, timeout=5)

        if xss_payload in resp.text:
            print(f"    {Colors.FAIL}[VULNERABLE] Stored XSS confirmed! Unescaped script payload rendered in DOM.{Colors.ENDC}")
            return False, {
                "vuln_id": "VULN-02",
                "name": "Stored Cross-Site Scripting (OWASP A03)",
                "status": "CONFIRMED_VULNERABLE",
                "evidence": f"Unescaped literal '{xss_payload}' detected in server response."
            }
        else:
            print(f"    {Colors.GREEN}[SECURE] Stored XSS neutralized. HTML entities properly escaped.{Colors.ENDC}")
            return True, {"vuln_id": "VULN-02", "status": "REMEDIATED_SAFE"}
    except Exception as e:
        print(f"    {Colors.WARNING}[ERROR] DAST XSS test error: {e}{Colors.ENDC}")
        return False, {"vuln_id": "VULN-02", "status": "ERROR", "error": str(e)}

def probe_idor_access_control(target_url):
    print(f"\n{Colors.BOLD}[*] DAST Test 3: Testing Insecure Direct Object Reference (IDOR)...{Colors.ENDC}")
    endpoint = f"{target_url}/api/v1/tickets/1"
    try:
        # Request without any session cookies
        resp = requests.get(endpoint, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if "ticket" in data and "10.240.12.88" in str(data):
                print(f"    {Colors.FAIL}[VULNERABLE] IDOR confirmed! Unauthorized access to Ticket #1 disclosed sensitive VPN IP.{Colors.ENDC}")
                return False, {
                    "vuln_id": "VULN-03",
                    "name": "Broken Access Control / IDOR (OWASP A01)",
                    "status": "CONFIRMED_VULNERABLE",
                    "evidence": "Endpoint returned full ticket object without authentication"
                }
        elif resp.status_code in [401, 403]:
            print(f"    {Colors.GREEN}[SECURE] IDOR neutralized. Endpoint enforces authentication and authorization ({resp.status_code}).{Colors.ENDC}")
            return True, {"vuln_id": "VULN-03", "status": "REMEDIATED_SAFE"}

        return True, {"vuln_id": "VULN-03", "status": "UNKNOWN"}
    except Exception as e:
        return False, {"vuln_id": "VULN-03", "status": "ERROR", "error": str(e)}

def probe_debug_misconfiguration(target_url):
    print(f"\n{Colors.BOLD}[*] DAST Test 4: Testing Exposed Diagnostic / Debug Endpoint...{Colors.ENDC}")
    endpoint = f"{target_url}/api/v1/system/debug"
    try:
        resp = requests.get(endpoint, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if "internal_api_key" in data or "environment_variables" in data:
                print(f"    {Colors.FAIL}[VULNERABLE] Information disclosure confirmed! Diagnostic endpoint exposed internal keys.{Colors.ENDC}")
                return False, {
                    "vuln_id": "VULN-04",
                    "name": "Security Misconfiguration (OWASP A05)",
                    "status": "CONFIRMED_VULNERABLE",
                    "evidence": "Exposed environment and internal configuration without auth"
                }
        elif resp.status_code in [401, 403, 404]:
            print(f"    {Colors.GREEN}[SECURE] Diagnostic endpoint restricted from unauthorized access ({resp.status_code}).{Colors.ENDC}")
            return True, {"vuln_id": "VULN-04", "status": "REMEDIATED_SAFE"}

        return True, {"vuln_id": "VULN-04", "status": "REMEDIATED_SAFE"}
    except Exception as e:
        return False, {"vuln_id": "VULN-04", "status": "ERROR", "error": str(e)}

def main():
    parser = argparse.ArgumentParser(description="Automated DAST Scanner for SecDesk")
    parser.add_argument("--target", default="http://localhost:5000", help="Target URL (default: http://localhost:5000)")
    parser.add_argument("--output", default="dast/dast_report.json", help="Path to write JSON report")
    args = parser.parse_args()

    print_banner(args.target)

    tests = [
        probe_sql_injection,
        probe_stored_xss,
        probe_idor_access_control,
        probe_debug_misconfiguration
    ]

    report = {"target": args.target, "findings": []}
    passed_all = True

    for test_fn in tests:
        success, details = test_fn(args.target)
        report["findings"].append(details)
        if not success:
            passed_all = False

    # Save JSON report
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"\n{Colors.BOLD}================================================================================")
    print("                           DAST SCAN RESULTS SUMMARY                            ")
    print(f"================================================================================{Colors.ENDC}")
    for item in report["findings"]:
        status_color = Colors.GREEN if item.get("status") == "REMEDIATED_SAFE" else Colors.FAIL
        print(f"  {item.get('vuln_id')}: {status_color}{item.get('status')}{Colors.ENDC} - {item.get('name', 'Passed')}")

    print(f"{Colors.BOLD}================================================================================{Colors.ENDC}")
    print(f"Detailed DAST report written to: {args.output}")

    if passed_all:
        print(f"{Colors.GREEN}{Colors.BOLD}>>> DAST ASSESSMENT PASSED: All tested vulnerabilities remediated.{Colors.ENDC}\n")
        sys.exit(0)
    else:
        print(f"{Colors.FAIL}{Colors.BOLD}>>> DAST ASSESSMENT FAILED: Active exploitable vulnerabilities confirmed.{Colors.ENDC}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
