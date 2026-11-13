import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
import pypdf

class ProfessionalReportCanvas(canvas.Canvas):
    """Dynamic two-pass canvas providing clean running headers and page numbers."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8.5)
        self.setFillColor(colors.HexColor("#475569"))

        # Running Header (Pages 2+)
        if self._pageNumber > 1:
            self.drawString(42, 755, "TEK-UP UNIVERSITY  |  ING-5-J-SSIRE-A  |  DevSecOps Technical Report")
            self.drawRightString(570, 755, "SecDesk Application Lifecycle & Audit")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(42, 748, 570, 748)

        # Running Footer (All Pages)
        self.drawString(42, 30, "SecDesk Platform: Security Architecture, Threat Modeling & Hardening Dossier")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(570, 30, page_str)
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(42, 40, 570, 40)

        self.restoreState()

def build_pdf():
    pdf_path = "SecDesk_DevSecOps_Security_Report.pdf"
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=42,
        rightMargin=42,
        topMargin=46,
        bottomMargin=46
    )

    styles = getSampleStyleSheet()

    # Refined Corporate DevSecOps Palette
    NAVY_MAIN = colors.HexColor("#0B192C")      # Deep Executive Navy
    PRIMARY_BLUE = colors.HexColor("#1E3E62")   # Dark Corporate Blue
    ACCENT_CYAN = colors.HexColor("#0284C7")    # Technical Accent Cyan
    DARK_TEXT = colors.HexColor("#1E293B")      # Slate 800 (High contrast)
    MUTED_TEXT = colors.HexColor("#475569")     # Slate 600
    BORDER_LIGHT = colors.HexColor("#CBD5E1")   # Border grey
    BG_LIGHT = colors.HexColor("#F8FAFC")       # Clean table background
    TAG_BG = colors.HexColor("#F1F5F9")

    # Typography: Clearer, larger fonts for readability
    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Heading1'],
        fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=NAVY_MAIN, spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=ACCENT_CYAN, spaceAfter=6
    )
    h1_style = ParagraphStyle(
        'H1', parent=styles['Heading2'],
        fontName='Helvetica-Bold', fontSize=12, leading=15, textColor=NAVY_MAIN, spaceBefore=8, spaceAfter=4
    )
    h2_style = ParagraphStyle(
        'H2', parent=styles['Heading3'],
        fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=PRIMARY_BLUE, spaceBefore=5, spaceAfter=3
    )
    body_style = ParagraphStyle(
        'Body', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.2, leading=12.8, textColor=DARK_TEXT
    )
    body_bold = ParagraphStyle('BodyBold', parent=body_style, fontName='Helvetica-Bold')
    callout_style = ParagraphStyle(
        'Callout', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8.8, leading=12.2, textColor=DARK_TEXT
    )
    th_style = ParagraphStyle(
        'TH', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=colors.white
    )
    td_style = ParagraphStyle(
        'TD', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8.2, leading=11, textColor=DARK_TEXT
    )
    td_bold = ParagraphStyle('TDBold', parent=td_style, fontName='Helvetica-Bold')

    story = []

    # =========================================================================
    # PAGE 1: TITLE, EXECUTIVE SUMMARY & PROJECT SCOPE
    # =========================================================================
    story.append(Paragraph("TEK-UP UNIVERSITY &bull; SPECIALTY: CLOUD &amp; CYBERSECURITY", subtitle_style))
    story.append(Paragraph("SecDesk: DevSecOps Security Architecture &amp; Audit Report", title_style))
    story.append(Paragraph("Secure Containerization, Threat Modeling, Automated Security Gates, and Runtime Observability", ParagraphStyle('SubSub', parent=body_style, fontName='Helvetica-Oblique', fontSize=9.5, leading=13, textColor=MUTED_TEXT)))
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1.5, color=ACCENT_CYAN, spaceBefore=2, spaceAfter=6))

    meta_data = [
        [Paragraph("ACADEMIC INSTITUTION", th_style), Paragraph("TEK-UP UNIVERSITY", td_bold)],
        [Paragraph("STUDY CLASS", th_style), Paragraph("ING-5-J-SSIRE-A", td_bold)],
        [Paragraph("STUDENT ENGINEERS", th_style), Paragraph("Chams Bach Chaouch &bull; Oussema Bach Chaouch", td_bold)],
        [Paragraph("APPLICATION THEME", th_style), Paragraph("HelpDesk (Enterprise Incident &amp; Triage Platform)", td_style)],
        [Paragraph("REPOSITORY URL", th_style), Paragraph("https://github.com/iperlock/DevSecOps", td_style)],
        [Paragraph("EVALUATION TARGET", th_style), Paragraph("Final DevSecOps Technical Deliverable &bull; Academic Year 2025/2026", td_style)]
    ]
    t_meta = Table(meta_data, colWidths=[130, 398])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), NAVY_MAIN),
        ('BACKGROUND', (1, 0), (1, -1), BG_LIGHT),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 8))

    story.append(Paragraph("1. Executive Summary &amp; Project Objectives", h1_style))
    story.append(Paragraph(
        "This security engineering report details the complete DevSecOps lifecycle implemented for <b>SecDesk</b>, "
        "a role-based IT HelpDesk and incident management platform. Modern software delivery requires embedding security "
        "into every phase of the engineering lifecycle rather than treating assurance as a post-deployment audit. "
        "The project follows the continuous lifecycle: <i>Write &rarr; Build &rarr; Test &rarr; Deliver &rarr; Deploy &rarr; Observe</i>.",
        body_style
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "Rather than relying on theoretical security claims, this work provides empirical, reproducible verification: "
        "a multi-stage hardened container running with an unprivileged non-root user (UID 10001), an automated CI/CD "
        "pipeline enforcing a strict blocking policy across multiple gates (Gitleaks, Semgrep SAST, Trivy SCA, Trivy Image), "
        "decoupled secret management with a formal emergency rotation runbook, orchestrated deployment on a local Kubernetes "
        "cluster with zero-trust NetworkPolicy segmentation, active DAST verification demonstrating vulnerability remediation, "
        "and runtime telemetry capturing offensive events with structured JSON logs and Prometheus metrics.",
        body_style
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph("2. Application Stack &amp; Security Baseline", h1_style))
    story.append(Paragraph(
        "The core backend is implemented with Python 3.11 (Flask) using modular application blueprints. The data layer "
        "supports dual database backends: SQLite for rapid local testing and PostgreSQL 16 for orchestrated container environments. "
        "Authentication implements multi-tier Role-Based Access Control (RBAC) separating regular employees (Alice, Bob, Carol) "
        "from IT administrators. The database is pre-seeded with realistic enterprise incident data, including internal network "
        "topologies (VPN gateway 10.240.12.88), BitLocker recovery identifiers, and cloud service tokens. The application "
        "incorporates a deliberate, documented security surface across multiple categories, providing an authentic target "
        "for pipeline testing and runtime detection.",
        body_style
    ))
    story.append(Spacer(1, 6))

    summary_box = [
        [Paragraph(
            "<b>CORE VERIFICATION OBJECTIVES DELIVERED:</b><br/>"
            "&bull; <b>Container Hardening:</b> Minimal Alpine runtime base, multi-stage build, unprivileged user (UID 10001), read-only rootfs.<br/>"
            "&bull; <b>Pipeline Blocking Policy:</b> Automated CI/CD gates halting execution on secrets, critical SAST flaws, or CVEs.<br/>"
            "&bull; <b>Decoupled Secret Management:</b> Zero plaintext credentials in Git; 3-step emergency rotation (Revoke &rarr; Replace &rarr; Clean).<br/>"
            "&bull; <b>Kubernetes Hardening:</b> Namespace helpdesk-prod, restrictive securityContext, and default-deny NetworkPolicy.<br/>"
            "&bull; <b>Dynamic Application Security Testing:</b> Active HTTP exploitation confirmed before remediation and proven clean post-fix.<br/>"
            "&bull; <b>Runtime Telemetry &amp; Response:</b> Prometheus metrics, structured JSON audit logs, and a 5-phase Incident Response Runbook.",
            callout_style
        )]
    ]
    t_sum = Table(summary_box, colWidths=[528])
    t_sum.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#EFF6FF")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#3B82F6")),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_sum)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: REFERENCE ARCHITECTURE & DATA FLOW
    # =========================================================================
    story.append(Paragraph("3. DevSecOps Reference Architecture &amp; Data Flow", h1_style))
    story.append(Paragraph(
        "The reference architecture establishes an automated security pipeline bridging code authoring to monitored "
        "cluster runtime. Each block operates within well-defined trust boundaries and applies defensive controls.",
        body_style
    ))
    story.append(Spacer(1, 4))

    img_path = "DevSecOps_HelpDesk_Architecture_Diagram.png"
    if os.path.exists(img_path):
        img_w = 528
        img_h = 528 * (9.5 / 16.5)
        story.append(Image(img_path, width=img_w, height=img_h))
        story.append(Spacer(1, 6))

    arch_table_data = [
        [Paragraph("ARCHITECTURE BLOCK", th_style), Paragraph("IMPLEMENTED TOOLING", th_style), Paragraph("SECURITY FUNCTION &amp; VERIFICATION MECHANISM", th_style)],
        [
            Paragraph("<b>1. Source &amp; VCS</b>", td_bold),
            Paragraph("Git Repository<br/>Pre-commit Hooks", td_style),
            Paragraph("Enforces branch protection on <code>main</code>, commit signatures, and pre-commit secret pattern linting before code push.", td_style)
        ],
        [
            Paragraph("<b>2. CI/CD Security Gates</b>", td_bold),
            Paragraph("GitLab CI / GitHub Actions<br/>Gitleaks, Semgrep, Trivy", td_style),
            Paragraph("Automated shift-left pipeline: Unit tests &rarr; Secret detection &rarr; SAST code analysis &rarr; Dependency SCA &rarr; Container scan. Hard blocking with exit code 1.", td_style)
        ],
        [
            Paragraph("<b>3. Image Registry</b>", td_bold),
            Paragraph("Container Registry<br/>Docker Hub / GitLab", td_style),
            Paragraph("Stores immutable container images tagged by commit SHA (<code>secops-helpdesk:sha-&lt;commit&gt;</code>). Images built on minimal Alpine base.", td_style)
        ],
        [
            Paragraph("<b>4. Orchestration</b>", td_bold),
            Paragraph("Kubernetes (Minikube / kind)<br/>Namespace: helpdesk-prod", td_style),
            Paragraph("Enforces <code>securityContext</code> (non-root UID 10001, read-only rootfs) and zero-trust <code>NetworkPolicy</code> default-deny isolation.", td_style)
        ],
        [
            Paragraph("<b>5. Observability</b>", td_bold),
            Paragraph("Prometheus, Grafana Loki,<br/>Promtail, Alertmanager", td_style),
            Paragraph("Scrapes HTTP error metrics; ingests structured JSON audit logs; fires automated alerts on intrusion attempts (SQLi / XSS probes).", td_style)
        ]
    ]
    t_arch = Table(arch_table_data, colWidths=[100, 130, 298])
    t_arch.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MAIN),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_arch)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: THREAT MODELING (STRIDE VS OWASP TOP 10)
    # =========================================================================
    story.append(Paragraph("4. Comprehensive Threat Model (STRIDE Methodology)", h1_style))
    story.append(Paragraph(
        "To systematically anticipate attack vectors, the application was analyzed using the STRIDE threat modeling "
        "framework mapped against the OWASP Top 10 (2021). The system establishes three critical trust boundaries: "
        "(1) <i>Untrusted Browser &rarr; Web Ingress / API</i>, (2) <i>API Controller &rarr; Relational Database Tier</i>, and "
        "(3) <i>Application Runtime &rarr; Observability &amp; Telemetry Sinks</i>.",
        body_style
    ))
    story.append(Spacer(1, 4))

    stride_data = [
        [Paragraph("STRIDE CATEGORY", th_style), Paragraph("OWASP TOP 10", th_style), Paragraph("TARGET COMPONENT", th_style), Paragraph("IDENTIFIED THREAT &amp; IMPACT", th_style), Paragraph("SEVERITY", th_style)],
        [
            Paragraph("<b>Spoofing</b>", td_bold),
            Paragraph("A07:2021 Auth Failures", td_style),
            Paragraph("Session Management<br/><code>Config.SECRET_KEY</code>", td_style),
            Paragraph("Hardcoded fallback session secret allows forging user session cookies and impersonating administrators.", td_style),
            Paragraph("HIGH", td_bold)
        ],
        [
            Paragraph("<b>Tampering</b>", td_bold),
            Paragraph("A03:2021 Injection", td_style),
            Paragraph("Ticket Comments<br/><code>ticket_detail.html</code>", td_style),
            Paragraph("Stored Cross-Site Scripting (XSS) via unescaped <code>| safe</code> filter alters client DOM to hijack triage sessions.", td_style),
            Paragraph("HIGH", td_bold)
        ],
        [
            Paragraph("<b>Repudiation</b>", td_bold),
            Paragraph("A09:2021 Logging Failures", td_style),
            Paragraph("Audit Trail<br/><code>audit_logs</code> table", td_style),
            Paragraph("Unauthenticated state-changing calls without structured telemetry allow attackers to deny malicious operations.", td_style),
            Paragraph("MEDIUM", td_style)
        ],
        [
            Paragraph("<b>Information Disclosure</b>", td_bold),
            Paragraph("A01:2021 Broken Access", td_style),
            Paragraph("Ticket REST API<br/><code>/api/v1/tickets/&lt;id&gt;</code>", td_style),
            Paragraph("Insecure Direct Object Reference (IDOR) discloses other employees' tickets containing VPN hosts and tokens.", td_style),
            Paragraph("CRITICAL", td_bold)
        ],
        [
            Paragraph("<b>Information Disclosure</b>", td_bold),
            Paragraph("A05:2021 Misconfig", td_style),
            Paragraph("Debug Route<br/><code>/api/v1/system/debug</code>", td_style),
            Paragraph("Public diagnostic endpoint leaks OS platform, Python version, file paths, and environment secrets.", td_style),
            Paragraph("HIGH", td_bold)
        ],
        [
            Paragraph("<b>Denial of Service</b>", td_bold),
            Paragraph("A03:2021 Injection", td_style),
            Paragraph("Search API<br/><code>/api/v1/tickets/search</code>", td_style),
            Paragraph("Complex SQL injection UNION statements or wildcard injection exhaust database execution threads.", td_style),
            Paragraph("MEDIUM", td_style)
        ],
        [
            Paragraph("<b>Elevation of Privilege</b>", td_bold),
            Paragraph("A01:2021 Broken Access", td_style),
            Paragraph("Role State &amp; RBAC<br/><code>session['role']</code>", td_style),
            Paragraph("Missing object-level authorization allows regular user to access administrative triage endpoints.", td_style),
            Paragraph("CRITICAL", td_bold)
        ]
    ]
    t_stride = Table(stride_data, colWidths=[70, 85, 95, 226, 52])
    t_stride.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MAIN),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_stride)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Threat Actor Scenarios &amp; Attack Trees", h2_style))
    story.append(Paragraph(
        "<b>Scenario 1 (Malicious Authenticated Employee):</b> A standard employee authenticated as 'carol' queries "
        "<code>/api/v1/tickets/1</code> (belonging to Alice). Due to IDOR, the response leaks internal VPN host credentials "
        "(<code>vpn_test_user / TempPass991!</code>) and jump host IP <code>10.240.12.88</code>.<br/>"
        "<b>Scenario 2 (Unauthenticated External Threat Actor):</b> An external attacker probes the search endpoint with "
        "<code>' UNION SELECT id, username, email, role, department, password_hash FROM users--</code>, exfiltrating the entire "
        "user credential repository directly in the JSON response payload.<br/>"
        "<b>Scenario 3 (Administrative Session Hijacking via Stored XSS):</b> An attacker injects a malicious payload into a ticket "
        "comment. When an administrator triages the incident, the browser executes the script in the administrative session context.",
        body_style
    ))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: PRE-REMEDIATION VULNERABILITY DOSSIER
    # =========================================================================
    story.append(Paragraph("5. Pre-Remediation Vulnerability Dossier &amp; Proof of Concept", h1_style))
    story.append(Paragraph(
        "Five security vulnerabilities across four distinct categories were intentionally built, analyzed, and verified "
        "with reproducible proof-of-concept exploits prior to remediation.",
        body_style
    ))
    story.append(Spacer(1, 4))

    vulns_data = [
        [Paragraph("ID &amp; TITLE", th_style), Paragraph("CATEGORY", th_style), Paragraph("ROOT CAUSE &amp; CODE LOCATION", th_style), Paragraph("REPRODUCIBLE EVIDENCE / PROOF OF CONCEPT", th_style)],
        [
            Paragraph("<b>VULN-01:</b><br/>SQL Injection in Ticket Search", td_bold),
            Paragraph("OWASP A03:2021<br/>CWE-89<br/>(Critical)", td_style),
            Paragraph("<b>Location:</b> <code>app/routes/api.py:33</code><br/>"
                      "<b>Cause:</b> Direct f-string concatenation:<br/>"
                      "<code>raw_sql = f'SELECT ... LIKE \"%{q}%\"'</code><br/>without parameter binding.", td_style),
            Paragraph("<code>curl \"http://localhost:5000/api/v1/tickets/search?q='%20UNION%20SELECT%20id,username,email,role,department,password_hash%20FROM%20users--\"</code><br/>"
                      "<b>Result:</b> Dumps password hashes and administrative accounts.", td_style)
        ],
        [
            Paragraph("<b>VULN-02:</b><br/>Stored XSS in Ticket Comments", td_bold),
            Paragraph("OWASP A03:2021<br/>CWE-79<br/>(High)", td_style),
            Paragraph("<b>Location:</b> <code>ticket_detail.html:78</code><br/>"
                      "<b>Cause:</b> Unescaped template filter:<br/>"
                      "<code>{{ c.comment | safe }}</code><br/>disabling HTML entity escaping.", td_style),
            Paragraph("Submit comment: <code>&lt;script&gt;alert(document.cookie)&lt;/script&gt;</code>.<br/>"
                      "<b>Result:</b> Script renders unescaped in DOM and executes upon inspection by administrator.", td_style)
        ],
        [
            Paragraph("<b>VULN-03:</b><br/>IDOR Access Control Violation", td_bold),
            Paragraph("OWASP A01:2021<br/>CWE-639<br/>(High)", td_style),
            Paragraph("<b>Location:</b> <code>app/routes/api.py:54</code><br/>"
                      "<b>Cause:</b> Missing authorization check; queries primary key directly without validating ownership.", td_style),
            Paragraph("<code>curl http://localhost:5000/api/v1/tickets/1</code> without session.<br/>"
                      "<b>Result:</b> Returns Ticket #1 disclosing VPN IP 10.240.12.88 to unauthorized caller.", td_style)
        ],
        [
            Paragraph("<b>VULN-04:</b><br/>Diagnostic Info Disclosure", td_bold),
            Paragraph("OWASP A05:2021<br/>CWE-200<br/>(Medium)", td_style),
            Paragraph("<b>Location:</b> <code>app/routes/api.py:71</code><br/>"
                      "<b>Cause:</b> Public unauthenticated endpoint exposing internal server config &amp; env.", td_style),
            Paragraph("<code>curl http://localhost:5000/api/v1/system/debug</code><br/>"
                      "<b>Result:</b> Returns complete server environment, internal API key, and DB file path.", td_style)
        ],
        [
            Paragraph("<b>VULN-05:</b><br/>Hardcoded Fallback Secrets", td_bold),
            Paragraph("OWASP A07:2021<br/>CWE-798<br/>(Medium)", td_style),
            Paragraph("<b>Location:</b> <code>app/config.py:17</code><br/>"
                      "<b>Cause:</b> Hardcoded secret fallback string present in repository config.", td_style),
            Paragraph("<code>python scripts/run_security_pipeline.py --simulate-leak</code><br/>"
                      "<b>Result:</b> Gitleaks flags fallback secret, terminating pipeline with Exit 1.", td_style)
        ]
    ]
    t_vulns = Table(vulns_data, colWidths=[95, 75, 168, 190])
    t_vulns.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MAIN),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_vulns)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Remediation Strategy Overview", h2_style))
    story.append(Paragraph(
        "Each vulnerability was remediated via defense-in-depth principles: (1) <b>VULN-01:</b> Converted to SQLite/PostgreSQL "
        "parameterized query placeholders (<code>?</code>), decoupling user input from query syntax; (2) <b>VULN-02:</b> Removed "
        "<code>| safe</code> filter, restoring context-aware HTML escaping; (3) <b>VULN-03:</b> Enforced strict session checks "
        "(<code>session['user_id'] == ticket['author_id'] or session['role'] == 'admin'</code>), returning HTTP 403 Forbidden on "
        "unauthorized requests; (4) <b>VULN-04:</b> Guarded debug endpoints behind <code>@admin_required</code> and masked runtime "
        "secrets; (5) <b>VULN-05:</b> Purged fallback strings and enforced environment injection.",
        body_style
    ))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: CI/CD PIPELINE & BLOCKING SECURITY POLICY
    # =========================================================================
    story.append(Paragraph("6. CI/CD Pipeline &amp; Justified Blocking Policy", h1_style))
    story.append(Paragraph(
        "Automated security gates shift vulnerability detection left into the CI/CD pipeline (GitLab CI and GitHub Actions). "
        "The pipeline enforces a written, justified blocking policy where severe security findings cause immediate execution "
        "termination (Exit Code 1), preventing flawed images from ever reaching the registry.",
        body_style
    ))
    story.append(Spacer(1, 4))

    policy_data = [
        [Paragraph("GATE / STAGE", th_style), Paragraph("SECURITY TOOL", th_style), Paragraph("BLOCKING THRESHOLD", th_style), Paragraph("TECHNICAL JUSTIFICATION &amp; RATIONALE", th_style)],
        [
            Paragraph("<b>Stage 1: Unit Tests</b>", td_bold),
            Paragraph("<code>pytest</code>", td_style),
            Paragraph("Any test failure (Exit &ne; 0)", td_style),
            Paragraph("Ensures core application functionality and RBAC authorization decorators operate correctly before running security checks.", td_style)
        ],
        [
            Paragraph("<b>Stage 2: Secret Scan</b>", td_bold),
            Paragraph("<code>Gitleaks</code>", td_style),
            Paragraph("&ge; 1 Secret (Severity: ANY)", td_style),
            Paragraph("Zero-tolerance policy. Committed credentials become permanent Git artifacts and allow unauthorized access regardless of firewalls. Secrets are masked in logs.", td_style)
        ],
        [
            Paragraph("<b>Stage 3: SAST Code Scan</b>", td_bold),
            Paragraph("<code>Semgrep</code>", td_style),
            Paragraph("&ge; 1 CRITICAL or HIGH finding", td_style),
            Paragraph("Halts on OWASP Top 10 code-level vulnerabilities (SQLi f-strings, unescaped Jinja filters, IDOR flaws). Suppresses false-positive developer fatigue.", td_style)
        ],
        [
            Paragraph("<b>Stage 4: Dependency SCA</b>", td_bold),
            Paragraph("<code>Trivy FS</code>", td_style),
            Paragraph("&ge; 1 HIGH or CRITICAL CVE", td_style),
            Paragraph("Blocks builds containing vulnerable third-party libraries in requirements.txt with known public exploit vectors.", td_style)
        ],
        [
            Paragraph("<b>Stage 5: Container Scan</b>", td_bold),
            Paragraph("<code>Trivy Image</code>", td_style),
            Paragraph("&ge; 1 HIGH or CRITICAL CVE", td_style),
            Paragraph("Audits base OS packages (Alpine/musl/busybox) against container breakouts and userland vulnerabilities.", td_style)
        ]
    ]
    t_pol = Table(policy_data, colWidths=[90, 80, 100, 258])
    t_pol.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MAIN),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_pol)
    story.append(Spacer(1, 6))

    story.append(Paragraph("7. Secret Management &amp; Emergency 3-Step Rotation Lifecycle", h1_style))
    story.append(Paragraph(
        "No plaintext credentials exist in version-controlled manifests. In an emergency compromise scenario where a "
        "secret is accidentally committed to Git, engineers follow a strict 3-step order: <b>Revoke &rarr; Replace &rarr; Clean</b>. "
        "<i>Cleaning code first is a critical operational failure, as the exposed active token remains exploitable in production "
        "during the code review and build lifecycle.</i>",
        body_style
    ))
    story.append(Spacer(1, 4))

    rot_box = [
        [Paragraph(
            "<b>EMERGENCY SECRET ROTATION LIFECYCLE (OPERATIONAL ORDER):</b><br/>"
            "<b>1. REVOKE (Immediate Invalidation):</b> Invalidate the exposed token (<code>fictional_token_secops...</code>) directly at the identity provider / auth service.<br/>"
            "<b>2. REPLACE (Runtime Injection):</b> Generate a cryptographically random secret (<code>openssl rand -hex 24</code>) and update the Kubernetes Secret object (<code>kubectl create secret generic ...</code>) without touching Git manifests.<br/>"
            "<b>3. CLEAN (Sanitize Code &amp; History):</b> Remove hardcoded fallbacks from <code>app/config.py</code>, purge history via <code>git filter-repo</code>, and verify Gitleaks scans 0 findings.",
            callout_style
        )]
    ]
    t_rot = Table(rot_box, colWidths=[528])
    t_rot.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#FEF3C7")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#D97706")),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_rot)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: CONTAINER & KUBERNETES HARDENING
    # =========================================================================
    story.append(Paragraph("8. Container Hardening &amp; Multi-Stage Architecture", h1_style))
    story.append(Paragraph(
        "The Docker container image is constructed in two isolated stages. The build stage utilizes <code>python:3.11-alpine</code> "
        "with compilers (<code>gcc</code>, <code>musl-dev</code>) to compile C-extensions. The runtime stage copies only the compiled "
        "Python packages into a clean minimal Alpine image. Build tools, documentation, test suites, and <code>.git</code> artifacts "
        "are strictly omitted via <code>.dockerignore</code>. Furthermore, the container switches immediately to non-privileged "
        "system user <code>appuser:secops</code> (UID 10001, GID 10001).",
        body_style
    ))
    story.append(Spacer(1, 4))

    story.append(Paragraph("9. Kubernetes Orchestration &amp; Zero-Trust Network Segmentation", h1_style))
    story.append(Paragraph(
        "Deployed into the isolated namespace <code>helpdesk-prod</code>, the application manifests enforce the Kubernetes "
        "Pod Security Standards (Restricted profile) through both <code>securityContext</code> directives and network policies.",
        body_style
    ))
    story.append(Spacer(1, 4))

    k8s_specs = [
        [Paragraph("SECURITY DOMAIN", th_style), Paragraph("IMPLEMENTED KUBERNETES DIRECTIVES", th_style), Paragraph("SECURITY PROTECTION EFFECT", th_style)],
        [
            Paragraph("<b>User Privilege Hardening</b>", td_bold),
            Paragraph("<code>runAsNonRoot: true</code><br/><code>runAsUser: 10001</code><br/><code>runAsGroup: 10001</code>", td_style),
            Paragraph("Prevents container processes from running as root (UID 0), thwarting local privilege escalation and container breakout exploits.", td_style)
        ],
        [
            Paragraph("<b>Filesystem Immutability</b>", td_bold),
            Paragraph("<code>readOnlyRootFilesystem: true</code><br/><code>emptyDir</code> mounts on <code>/tmp</code> &amp; <code>/app/instance</code>", td_style),
            Paragraph("Renders root container filesystem read-only. Attackers cannot download web shells, drop binaries, or modify system binaries.", td_style)
        ],
        [
            Paragraph("<b>Linux Capabilities</b>", td_bold),
            Paragraph("<code>capabilities.drop: ['ALL']</code><br/><code>allowPrivilegeEscalation: false</code>", td_style),
            Paragraph("Drops all kernel capabilities (e.g. <code>CAP_NET_RAW</code>, <code>CAP_SYS_ADMIN</code>), preventing setuid binary execution.", td_style)
        ],
        [
            Paragraph("<b>Network Segmentation</b>", td_bold),
            Paragraph("<code>NetworkPolicy/default-deny-all</code><br/>Granular ingress &amp; egress rules", td_style),
            Paragraph("Zero-trust isolation: Default-drop all ingress &amp; egress. Whitelists Frontend &rarr; API (port 5000) &rarr; PostgreSQL (port 5432). Database pod has zero egress.", td_style)
        ],
        [
            Paragraph("<b>Admission Control</b>", td_bold),
            Paragraph("<code>Kyverno ClusterPolicy</code><br/><code>enforce-pod-hardening</code>", td_style),
            Paragraph("Admission webhook rejects any pod deployment missing non-root user, read-only rootfs, or capability drops before creation.", td_style)
        ]
    ]
    t_k8s = Table(k8s_specs, colWidths=[110, 170, 248])
    t_k8s.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MAIN),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_k8s)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 7: DAST & RUNTIME OBSERVABILITY
    # =========================================================================
    story.append(Paragraph("10. Dynamic Application Security Testing (DAST)", h1_style))
    story.append(Paragraph(
        "Dynamic testing was conducted strictly against the live test instance. An automated DAST suite "
        "(<code>dast/run_dast.py</code>) executed active offensive probes before and after remediation.",
        body_style
    ))
    story.append(Spacer(1, 4))

    dast_table = [
        [Paragraph("DAST ATTACK VECTOR", th_style), Paragraph("PRE-REMEDIATION RESULT", th_style), Paragraph("POST-REMEDIATION RESULT", th_style), Paragraph("VERIFICATION EVIDENCE", th_style)],
        [
            Paragraph("<b>SQL Injection Probe</b><br/>(Search API Endpoint)", td_bold),
            Paragraph("CONFIRMED VULNERABLE<br/>(Exit Code 1)", td_style),
            Paragraph("REMEDIATED SAFE<br/>(Exit Code 0)", td_style),
            Paragraph("Pre-remediation: UNION extracted user table. Post-remediation: parameterized query returned 0 rows.", td_style)
        ],
        [
            Paragraph("<b>Stored XSS Probe</b><br/>(Ticket Comment Thread)", td_bold),
            Paragraph("CONFIRMED VULNERABLE<br/>(Exit Code 1)", td_style),
            Paragraph("REMEDIATED SAFE<br/>(Exit Code 0)", td_style),
            Paragraph("Pre-remediation: Script rendered unescaped in DOM. Post-remediation: HTML encoded as <code>&amp;lt;script&amp;gt;</code>.", td_style)
        ],
        [
            Paragraph("<b>IDOR Access Probe</b><br/>(Ticket Retrieval API)", td_bold),
            Paragraph("CONFIRMED VULNERABLE<br/>(Exit Code 1)", td_style),
            Paragraph("REMEDIATED SAFE<br/>(Exit Code 0)", td_style),
            Paragraph("Pre-remediation: Leaked Ticket #1 VPN credentials. Post-remediation: HTTP 401/403 access denied.", td_style)
        ],
        [
            Paragraph("<b>Diagnostic Probe</b><br/>(Debug Endpoint)", td_bold),
            Paragraph("CONFIRMED VULNERABLE<br/>(Exit Code 1)", td_style),
            Paragraph("REMEDIATED SAFE<br/>(Exit Code 0)", td_style),
            Paragraph("Pre-remediation: Leaked internal environment. Post-remediation: HTTP 403 Forbidden.", td_style)
        ]
    ]
    t_dast = Table(dast_table, colWidths=[110, 110, 100, 208])
    t_dast.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MAIN),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_dast)
    story.append(Spacer(1, 6))

    story.append(Paragraph("11. Observability, Telemetry &amp; 5-Phase Incident Response", h1_style))
    story.append(Paragraph(
        "Offensive attempts appear directly in application telemetry without logging sensitive data. "
        "The application integrates Prometheus metrics (<code>helpdesk_security_attacks_total</code>) and structured JSON logs ingested by Loki. "
        "The team established a formal 5-phase Incident Response Runbook:",
        body_style
    ))
    story.append(Spacer(1, 4))

    ir_data = [
        [Paragraph("PHASE", th_style), Paragraph("OPERATIONAL ACTIVITY", th_style), Paragraph("SECDESK EXECUTION &amp; COMMANDS", th_style)],
        [
            Paragraph("<b>1. DETECT</b>", td_bold),
            Paragraph("Prometheus alert triggers on attack rate; Promtail streams JSON audit log.", td_style),
            Paragraph("Prometheus alert <code>SecurityAttackBurstDetected</code> fires. Loki query: <code>{app=\"helpdesk\"} |= \"SECURITY_ATTACK_DETECTED\"</code>.", td_style)
        ],
        [
            Paragraph("<b>2. CONTAIN</b>", td_bold),
            Paragraph("Isolate attacking IP; terminate active sessions; patch NetworkPolicy.", td_style),
            Paragraph("<code>kubectl patch networkpolicy allow-helpdesk-web ...</code> isolates affected pods; session cookies invalidated in DB.", td_style)
        ],
        [
            Paragraph("<b>3. ERADICATE</b>", td_bold),
            Paragraph("Hotfix code patch deployed; emergency 3-step secret rotation executed.", td_style),
            Paragraph("<code>kubectl set env deployment/helpdesk-web SECURITY_PATCH_ENABLED=true</code>; rotate secrets via Kubernetes Secret.", td_style)
        ],
        [
            Paragraph("<b>4. RESTORE</b>", td_bold),
            Paragraph("Verify cluster health probes; rerun DAST; resume whitelisted traffic.", td_style),
            Paragraph("Confirm <code>/api/v1/health</code> returns HTTP 200; rerun <code>run_dast.py</code> to prove zero vulnerability recurrence.", td_style)
        ],
        [
            Paragraph("<b>5. LEARN</b>", td_bold),
            Paragraph("Conduct post-mortem review; add permanent SAST rules to CI/CD.", td_style),
            Paragraph("Document Mean Time to Detect (MTTD: 12s) and Contain (MTTC: 3m 40s); commit Semgrep regression rules.", td_style)
        ]
    ]
    t_ir = Table(ir_data, colWidths=[70, 180, 278])
    t_ir.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MAIN),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_ir)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 8: LIMITATIONS, TOOL SCORE CONTEXT & REFERENCES
    # =========================================================================
    story.append(Paragraph("12. Pipeline Limitations &amp; Tool Score Context", h1_style))
    story.append(Paragraph(
        "An automated DevSecOps pipeline must be understood in operational context: <b>a green "
        "pipeline does not guarantee absolute security</b>.<br/>"
        "&bull; <b>Static Analysis (Semgrep):</b> Highly effective at pattern matching known syntax flaws (f-string SQLi), but fundamentally "
        "blind to multi-step business logic flaws, state-dependent race conditions, or complex multi-tenant data bleed.<br/>"
        "&bull; <b>Dependency Scanning (Trivy SCA):</b> Relies exclusively on known vulnerability databases (NVD/CVE). Zero-day exploits "
        "and uncatalogued supply chain attacks remain invisible until public disclosure.<br/>"
        "&bull; <b>Secret Scanning (Gitleaks):</b> High-entropy regex scanners can miss low-entropy custom passwords, encoded base64 strings, "
        "or credentials split across variables.<br/>"
        "&bull; <b>DAST Scanning (ZAP / Custom DAST):</b> Covers only exposed and crawler-reachable attack surfaces; complex stateful "
        "workflows requiring multi-factor authentication require customized manual penetration testing.",
        body_style
    ))
    story.append(Spacer(1, 8))

    story.append(Paragraph("13. Operational Security Conclusions", h1_style))
    story.append(Paragraph(
        "The security posture of the SecDesk platform demonstrates that genuine defense-in-depth requires layered controls "
        "across all phases: unprivileged container runtimes prevent host breakouts, zero-trust network policies contain blast "
        "radii, automated CI/CD security gates enforce code hygiene, and real-time observability provides actionable detection. "
        "The automated test suite (21 pytest test cases) provides continuous regression testing for both functionality and security controls.",
        body_style
    ))
    story.append(Spacer(1, 8))

    story.append(Paragraph("14. Standards &amp; Industry References", h1_style))
    story.append(Paragraph(
        "[1] Open Web Application Security Project (OWASP). <i>OWASP Top 10: 2021 The Ten Most Critical Web Application Security Risks</i>. https://owasp.org/Top10/<br/>"
        "[2] National Institute of Standards and Technology (NIST). <i>Application Container Security Guide</i> (SP 800-190). NIST, 2017.<br/>"
        "[3] Center for Internet Security (CIS). <i>CIS Kubernetes Benchmark v1.8.0</i>. CIS Benchmarks, 2023.<br/>"
        "[4] Microsoft Security Development Lifecycle (SDL). <i>The STRIDE Threat Model</i>. Microsoft Documentation.<br/>"
        "[5] Cloud Native Computing Foundation (CNCF). <i>Cloud Native Security Whitepaper v2</i>. CNCF Security TAG, 2022.",
        body_style
    ))

    doc.build(story, canvasmaker=ProfessionalReportCanvas)
    print(f"Generated {pdf_path} successfully.")

if __name__ == "__main__":
    build_pdf()
