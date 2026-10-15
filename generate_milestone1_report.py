from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
import os

def generate_pdf():
    pdf_filename = "Milestone_1_Deliverable_SecDesk.pdf"
    doc = SimpleDocTemplate(
        pdf_filename,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    # Custom styles
    primary_color = colors.HexColor("#0F172A")
    accent_blue = colors.HexColor("#0284C7")
    slate_600 = colors.HexColor("#475569")
    border_color = colors.HexColor("#CBD5E1")

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=primary_color,
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=accent_blue,
        spaceAfter=12
    )

    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=primary_color,
        spaceBefore=12,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B")
    )

    bold_body = ParagraphStyle(
        'BoldBody',
        parent=body_style,
        fontName='Helvetica-Bold'
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=12,
        textColor=colors.white
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12.5,
        textColor=colors.HexColor("#1E293B")
    )

    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12.5,
        textColor=colors.HexColor("#0F172A")
    )

    story = []

    # Title & Metadata Banner
    story.append(Paragraph("TEK-UP University - ING-5-SSIR", subtitle_style))
    story.append(Paragraph("DevSecOps Project Deliverable - Milestone 1", title_style))
    story.append(Paragraph("Theme Approval, Initial Architecture &amp; Security Lifecycle Specifications", ParagraphStyle(
        'SubDesc', parent=styles['Normal'], fontName='Helvetica', fontSize=10, leading=14, textColor=slate_600
    )))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=accent_blue, spaceBefore=4, spaceAfter=14))

    # SECTION 1: Appendix A
    story.append(Paragraph("1. Completed Appendix A - Theme Reservation Form", section_heading))
    story.append(Spacer(1, 4))

    col_widths = [160, 372]
    table_data = [
        [
            Paragraph("FIELD", table_header_style),
            Paragraph("SUBMISSION DETAILS", table_header_style)
        ],
        [
            Paragraph("Team Name", table_cell_bold),
            Paragraph("SecDesk-SSIR  <i>(or customizable: [Insert Team Name])</i>", table_cell_style)
        ],
        [
            Paragraph("Members (3 to 4)", table_cell_bold),
            Paragraph(
                "1. [Student 1 Name - Lead DevSecOps / Architecture]<br/>"
                "2. [Student 2 Name - CI/CD & Pipeline Security]<br/>"
                "3. [Student 3 Name - Container Hardening & Kubernetes]<br/>"
                "4. [Student 4 Name - DAST, Telemetry & Incident Response]",
                table_cell_style
            )
        ],
        [
            Paragraph("Theme - First Choice", table_cell_bold),
            Paragraph("<b>HelpDesk</b> (Ticketing system with role-based access control, injection vulnerabilities, and stored scripts)", table_cell_style)
        ],
        [
            Paragraph("Theme - Second Choice", table_cell_bold),
            Paragraph("<b>DocVault</b> (Document sharing portal with file access controls, sensitive repositories, and privilege escalation)", table_cell_style)
        ],
        [
            Paragraph("Application in One Sentence", table_cell_bold),
            Paragraph("A web-based ticketing system featuring user and admin roles, ticket creation/management, and deliberate injection/stored script vulnerabilities for security pipeline demonstration.", table_cell_style)
        ],
        [
            Paragraph("Backend, Database, Roles, and Fictional Data?", table_cell_bold),
            Paragraph(
                "<b>Yes</b><br/>"
                "- <b>Backend:</b> Python (FastAPI / Flask) REST API application layer.<br/>"
                "- <b>Database:</b> PostgreSQL relational database engine.<br/>"
                "- <b>Roles:</b> End-User (create/view own tickets) &amp; Admin (full triage, manage all tickets/users).<br/>"
                "- <b>Fictional Sensitive Data:</b> Simulated IT support tickets containing mock server IPs, employee emails, and reset tokens.",
                table_cell_style
            )
        ]
    ]

    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), primary_color),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, border_color),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))

    story.append(t)
    story.append(Spacer(1, 14))

    # SECTION 2: Architecture Overview & Diagram
    story.append(Paragraph("2. Initial Reference Architecture &amp; System Flow", section_heading))
    story.append(Paragraph(
        "The architecture implements a complete DevSecOps lifecycle: <i>Write -> Build -> Test -> Deliver -> Deploy -> Observe</i>. "
        "The diagram below maps out the continuous feedback loop from developer commit to hardened runtime monitoring.",
        body_style
    ))
    story.append(Spacer(1, 8))

    # Embed PNG Diagram
    diagram_path = "DevSecOps_HelpDesk_Architecture_Diagram.png"
    if os.path.exists(diagram_path):
        img_w = 532
        img_h = 532 * (9.5 / 16.5) # Maintain aspect ratio
        img = Image(diagram_path, width=img_w, height=img_h)
        story.append(img)
        story.append(Spacer(1, 12))

    # Component Breakdown
    story.append(Paragraph("3. Technical Specifications by Architecture Block", section_heading))
    
    blocks = [
        ("Block 1 - Source &amp; VCS (GitLab Repository):",
         "Developer workstations utilize local pre-commit hooks for secret pattern checking. Code is pushed to GitLab with branch protection on <code>main</code> and enforced merge request reviews."),
        
        ("Block 2 - CI/CD Pipeline &amp; Blocking Security Gates (GitLab CI):",
         "Automated stages enforce a strict zero-tolerance blocking policy: (1) <b>Build &amp; Test:</b> Python pytest suite; (2) <b>Secret Scanning:</b> <b>Gitleaks</b> detects hardcoded API tokens/passwords without leaking values; (3) <b>SAST:</b> <b>Semgrep</b> matches OWASP Top 10 rules for SQLi and stored XSS; (4) <b>Dependency SCA:</b> <b>Trivy</b> filesystem scans for CVEs; (5) <b>Image Hardening:</b> Multi-stage Dockerfile built and scanned with <b>Trivy Image</b>, halting on unpatched critical vulnerabilities."),
        
        ("Block 3 - Secure Container Registry:",
         "Verified images are pushed to the GitLab Container Registry with immutable digest tags (<code>sha-&lt;commit&gt;</code>). The image runs as an unprivileged user (UID 10001) with no embedded secrets or <code>.git</code> artifacts."),
        
        ("Block 4 - Hardened Local Kubernetes Orchestration (Minikube / kind):",
         "The application is isolated within namespace <code>helpdesk-prod</code> under strict <b>securityContext</b> (<code>runAsNonRoot: true</code>, <code>readOnlyRootFilesystem: true</code>, <code>allowPrivilegeEscalation: false</code>, <code>capabilities.drop: ['ALL']</code>). Network segmentation is enforced via a default-deny <b>NetworkPolicy</b>, whitelisting only essential ingress traffic (Frontend -> API on port 8000; API -> PostgreSQL on port 5432). Sensitive DB passwords are injected dynamically via Kubernetes Secrets."),
        
        ("Block 5 - Observability &amp; Telemetry (Prometheus, Loki, Grafana):",
         "Runtime observability collects metrics via <b>Prometheus</b> and aggregates sanitized container logs via <b>Grafana Loki</b>. Dashboards enable automated detection of anomalous requests, 500-error bursts, or deliberate injection attempts, feeding into the 5-stage incident response plan: <i>Detect -> Contain -> Eradicate -> Restore -> Learn</i>.")
    ]

    for title, desc in blocks:
        story.append(Paragraph(f"<b>{title}</b> {desc}", body_style))
        story.append(Spacer(1, 5))

    doc.build(story)
    print(f"Generated {pdf_filename} successfully.")

if __name__ == "__main__":
    generate_pdf()
