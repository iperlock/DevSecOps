import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

def create_architecture_diagram():
    fig = plt.figure(figsize=(16.5, 9.5), dpi=300)
    ax = fig.add_subplot(111)
    ax.set_xlim(0, 16.5)
    ax.set_ylim(0, 9.5)
    ax.axis('off')

    # Color Palette - Professional DevSecOps Theme
    BG_COLOR = "#F8FAFC"
    HEADER_BG = "#0F172A"
    CARD_BG = "#FFFFFF"
    BORDER_DEFAULT = "#CBD5E1"
    ACCENT_BLUE = "#0284C7"
    ACCENT_PURPLE = "#7C3AED"
    ACCENT_AMBER = "#D97706"
    ACCENT_EMERALD = "#059669"
    ACCENT_RED = "#DC2626"
    TEXT_MAIN = "#0F172A"
    TEXT_MUTED = "#475569"

    fig.patch.set_facecolor(BG_COLOR)

    # -------------------------------------------------------------
    # HEADER BANNER
    # -------------------------------------------------------------
    header_box = FancyBboxPatch((0.5, 8.4), 15.5, 0.9,
                                boxstyle="round,pad=0.08,rounding_size=0.15",
                                facecolor=HEADER_BG, edgecolor="none")
    ax.add_patch(header_box)

    ax.text(0.8, 8.95, "TEK-UP UNIVERSITY | ING-5-SSIR DEVSECOPS PROJECT",
            fontsize=10, fontweight='bold', color="#38BDF8", family='sans-serif')
    ax.text(0.8, 8.60, "REFERENCE ARCHITECTURE: SECURE CONTAINERIZED 'HELPDESK' APPLICATION",
            fontsize=14, fontweight='heavy', color="#FFFFFF", family='sans-serif')
    ax.text(15.7, 8.75, "MILESTONE 1 DELIVERABLE\nTeam: SecDesk-SSIR",
            fontsize=9, fontweight='medium', color="#94A3B8", family='sans-serif', ha='right', va='center')

    # Helper function for card boxes
    def draw_card(x, y, w, h, title, title_color, border_color=BORDER_DEFAULT, bg=CARD_BG):
        card = FancyBboxPatch((x, y), w, h,
                              boxstyle="round,pad=0.05,rounding_size=0.15",
                              facecolor=bg, edgecolor=border_color, linewidth=1.5)
        ax.add_patch(card)
        # Title bar
        t_bar = FancyBboxPatch((x, y + h - 0.45), w, 0.45,
                               boxstyle="round,pad=0.03,rounding_size=0.15",
                               facecolor=title_color, edgecolor="none")
        ax.add_patch(t_bar)
        ax.text(x + 0.2, y + h - 0.23, title,
                fontsize=10.5, fontweight='bold', color="#FFFFFF", family='sans-serif', va='center')

    # -------------------------------------------------------------
    # BLOCK 1: SOURCE & VERSION CONTROL (Top-Left)
    # -------------------------------------------------------------
    draw_card(0.5, 5.1, 3.4, 3.0, "1. SOURCE & VCS (GITLAB)", "#1E293B", "#94A3B8")
    
    # Dev node
    dev_box = FancyBboxPatch((0.7, 6.7), 3.0, 0.9, boxstyle="round,pad=0.04,rounding_size=0.1",
                             facecolor="#F1F5F9", edgecolor="#64748B", linewidth=1.2)
    ax.add_patch(dev_box)
    ax.text(0.85, 7.35, "Developer Workstation", fontsize=9.5, fontweight='bold', color=TEXT_MAIN)
    ax.text(0.85, 7.05, "• Local feature branching & code\n• Pre-commit hooks & secret linting",
            fontsize=8, color=TEXT_MUTED)

    # GitLab Repo node
    repo_box = FancyBboxPatch((0.7, 5.3), 3.0, 1.1, boxstyle="round,pad=0.04,rounding_size=0.1",
                              facecolor="#EFF6FF", edgecolor="#3B82F6", linewidth=1.2)
    ax.add_patch(repo_box)
    ax.text(0.85, 6.15, "GitLab Repository", fontsize=9.5, fontweight='bold', color="#1D4ED8")
    ax.text(0.85, 5.65, "• Branch Protection ('main' / 'develop')\n• Verified GPG commit signatures\n• Webhook triggers CI/CD pipeline",
            fontsize=8, color=TEXT_MUTED)

    # Arrow Dev -> Repo
    a1 = FancyArrowPatch((2.2, 6.7), (2.2, 6.4), arrowstyle='->', mutation_scale=15, color="#2563EB", lw=2)
    ax.add_patch(a1)
    ax.text(2.3, 6.55, "git push", fontsize=7.5, fontweight='bold', color="#2563EB")

    # -------------------------------------------------------------
    # BLOCK 2: CI/CD SECURITY PIPELINE (Top-Center)
    # -------------------------------------------------------------
    draw_card(4.2, 4.3, 7.8, 3.8, "2. AUTOMATED CI/CD PIPELINE (GITLAB CI - BLOCKING GATES)", "#0284C7", "#38BDF8")

    # Sub-stages inside Pipeline
    stages = [
        ("STAGE 1: BUILD & UNIT TEST", "• Dependency resolution & compilation\n• Python pytest execution (API logic)\n• Validates application baseline", "#F8FAFC", "#64748B"),
        ("STAGE 2: SECRET SCANNING (Gitleaks)", "• Detects exposed API keys/tokens\n• Fails build on high-entropy secrets\n• Strict zero-leak blocking policy", "#FEF2F2", "#EF4444"),
        ("STAGE 3: SAST ANALYSIS (Semgrep)", "• OWASP Top 10 rule pattern matching\n• Detects SQLi & Stored XSS flaws\n• Reports location, cause, & severity", "#FEF3C7", "#D97706"),
        ("STAGE 4: DEPENDENCY SCAN (Trivy FS)", "• Software Composition Analysis (SCA)\n• Matches packages against CVE DB\n• Blocks on unpatched CRITICAL flaws", "#F5F3FF", "#8B5CF6"),
        ("STAGE 5: CONTAINER BUILD & SCAN (Trivy)", "• Multi-stage minimal Dockerfile build\n• Enforces non-root USER (UID 10001)\n• Trivy image scan blocks HIGH/CRIT CVEs", "#ECFDF5", "#10B981")
    ]

    for idx, (st_title, st_desc, bg_col, edge_col) in enumerate(stages):
        sy = 7.15 - (idx * 0.58)
        sbox = FancyBboxPatch((4.4, sy), 7.4, 0.52, boxstyle="round,pad=0.03,rounding_size=0.08",
                              facecolor=bg_col, edgecolor=edge_col, linewidth=1.2)
        ax.add_patch(sbox)
        ax.text(4.55, sy + 0.35, st_title, fontsize=8.5, fontweight='bold', color=TEXT_MAIN)
        ax.text(4.55, sy + 0.16, st_desc.replace("\n", " | "), fontsize=7.2, color=TEXT_MUTED)

    # Arrow Repo -> Pipeline
    a2 = FancyArrowPatch((3.7, 5.8), (4.2, 5.8), arrowstyle='->', mutation_scale=15, color="#0284C7", lw=2.2)
    ax.add_patch(a2)
    ax.text(3.75, 6.0, "Trigger", fontsize=8, fontweight='bold', color="#0284C7")

    # -------------------------------------------------------------
    # BLOCK 3: CONTAINER REGISTRY (Top-Right)
    # -------------------------------------------------------------
    draw_card(12.3, 5.1, 3.7, 3.0, "3. SECURE CONTAINER REGISTRY", "#047857", "#34D399")
    reg_box = FancyBboxPatch((12.5, 5.3), 3.3, 2.3, boxstyle="round,pad=0.04,rounding_size=0.1",
                             facecolor="#ECFDF5", edgecolor="#10B981", linewidth=1.2)
    ax.add_patch(reg_box)
    ax.text(12.7, 7.25, "GitLab Container Registry", fontsize=9.5, fontweight='bold', color="#065F46")
    ax.text(12.7, 6.30,
            "• Immutable image tagging:\n  image:helpdesk-api:sha-<commit>\n• Hardened minimal base (Alpine/Distroless)\n• No embedded credentials or .git history\n• Verified signature & vulnerability clean",
            fontsize=8, color=TEXT_MUTED)

    # Arrow Pipeline -> Registry
    a3 = FancyArrowPatch((12.0, 5.8), (12.3, 5.8), arrowstyle='->', mutation_scale=15, color="#047857", lw=2.2)
    ax.add_patch(a3)
    ax.text(12.03, 6.0, "Push Image", fontsize=7.5, fontweight='bold', color="#047857")

    # -------------------------------------------------------------
    # BLOCK 4: KUBERNETES RUNTIME ENVIRONMENT (Bottom-Left)
    # -------------------------------------------------------------
    draw_card(0.5, 0.4, 10.3, 3.65, "4. HARDENED ORCHESTRATION (LOCAL K8S - MINIKUBE / KIND)", "#4338CA", "#818CF8")

    # Pod Containers Box inside K8s
    ns_box = FancyBboxPatch((0.7, 0.6), 9.9, 3.0, boxstyle="round,pad=0.04,rounding_size=0.1",
                            facecolor="#F8FAFC", edgecolor="#6366F1", linewidth=1.2, linestyle='--')
    ax.add_patch(ns_box)
    ax.text(0.9, 3.35, "Kubernetes Namespace: helpdesk-prod", fontsize=8.5, fontweight='bold', color="#4338CA")

    # Pod 1: Ingress / Frontend
    p1 = FancyBboxPatch((0.9, 1.8), 2.7, 1.35, boxstyle="round,pad=0.04,rounding_size=0.08",
                        facecolor="#FFFFFF", edgecolor="#94A3B8", linewidth=1)
    ax.add_patch(p1)
    ax.text(1.05, 2.9, "Frontend / Ingress Pod", fontsize=8.5, fontweight='bold', color=TEXT_MAIN)
    ax.text(1.05, 2.1, "• Client Web UI (Ticketing)\n• TLS Termination & Routing\n• Role-based login portal\n• Port: 80 / 443",
            fontsize=7.5, color=TEXT_MUTED)

    # Pod 2: HelpDesk API (Backend)
    p2 = FancyBboxPatch((4.2, 1.8), 3.0, 1.35, boxstyle="round,pad=0.04,rounding_size=0.08",
                        facecolor="#FFFFFF", edgecolor="#0284C7", linewidth=1.5)
    ax.add_patch(p2)
    ax.text(4.35, 2.9, "HelpDesk Backend API Pod", fontsize=8.5, fontweight='bold', color="#0369A1")
    ax.text(4.35, 2.05, "• Python (FastAPI / Flask) Service\n• Ticket creation, triage & auth logic\n• Deliberate injection & script endpoints\n• Runs as non-root UID 10001 (Port 8000)",
            fontsize=7.5, color=TEXT_MUTED)

    # Pod 3: Database (PostgreSQL)
    p3 = FancyBboxPatch((7.7, 1.8), 2.7, 1.35, boxstyle="round,pad=0.04,rounding_size=0.08",
                        facecolor="#FFFFFF", edgecolor="#059669", linewidth=1)
    ax.add_patch(p3)
    ax.text(7.85, 2.9, "PostgreSQL Database Pod", fontsize=8.5, fontweight='bold', color="#047857")
    ax.text(7.85, 2.1, "• Dedicated isolated DB pod\n• Encrypted persistent volume\n• Fictional sensitive ticket records\n• Port: 5432 (Internal only)",
            fontsize=7.5, color=TEXT_MUTED)

    # Inter-pod arrows with NetworkPolicy indicators
    a_net1 = FancyArrowPatch((3.6, 2.5), (4.2, 2.5), arrowstyle='<->', mutation_scale=12, color="#0284C7", lw=1.8)
    ax.add_patch(a_net1)
    a_net2 = FancyArrowPatch((7.2, 2.5), (7.7, 2.5), arrowstyle='<->', mutation_scale=12, color="#059669", lw=1.8)
    ax.add_patch(a_net2)

    # Hardening banner inside K8s (Bottom area)
    h_box = FancyBboxPatch((0.9, 0.75), 9.5, 0.85, boxstyle="round,pad=0.03,rounding_size=0.08",
                           facecolor="#EEF2FF", edgecolor="#4F46E5", linewidth=1)
    ax.add_patch(h_box)
    ax.text(1.05, 1.35, "HARDENING & SECURITY ENFORCEMENT", fontsize=8, fontweight='heavy', color="#3730A3")
    ax.text(1.05, 0.9,
            "• Pod securityContext: runAsNonRoot: true | readOnlyRootFilesystem: true | allowPrivilegeEscalation: false | drop: ['ALL']\n• NetworkPolicy: Default-Deny Ingress/Egress | Explicit Whitelisting: Frontend -> API (8000), API -> PostgreSQL (5432)\n• Decoupled Secrets: Credentials injected via Kubernetes Secrets (No raw secrets in Git manifests or images)",
            fontsize=7.2, color="#312E81")

    # Arrow Registry -> K8s
    a_deploy = FancyArrowPatch((14.0, 5.1), (10.8, 2.8),
                               connectionstyle="arc3,rad=-0.15",
                               arrowstyle='->', mutation_scale=16, color="#4338CA", lw=2.2)
    ax.add_patch(a_deploy)
    ax.text(12.7, 3.8, "Kubectl Deploy\n(Pull Verified Image)", fontsize=8, fontweight='bold', color="#4338CA", ha='center')

    # -------------------------------------------------------------
    # BLOCK 5: OBSERVABILITY & INCIDENT DETECTION (Bottom-Right)
    # -------------------------------------------------------------
    draw_card(11.1, 0.4, 4.9, 3.65, "5. OBSERVABILITY & INCIDENT DETECTION", "#7C2D12", "#FB923C")

    obs_box = FancyBboxPatch((11.3, 0.6), 4.5, 3.0, boxstyle="round,pad=0.04,rounding_size=0.1",
                            facecolor="#FFF7ED", edgecolor="#EA580C", linewidth=1.2)
    ax.add_patch(obs_box)

    ax.text(11.5, 3.25, "Runtime Telemetry Stack", fontsize=9.5, fontweight='bold', color="#9A3412")
    
    # Sub items
    ax.text(11.5, 2.55,
            "• Prometheus (Metrics):\n  Scrapes pod, container & node performance\n  Monitors HTTP status rates (4xx, 5xx)",
            fontsize=7.8, color=TEXT_MUTED)
    ax.text(11.5, 1.85,
            "• Promtail & Grafana Loki (Logs):\n  Streams sanitized container stdout/stderr\n  Detects attack payloads (SQLi / XSS probes)",
            fontsize=7.8, color=TEXT_MUTED)
    ax.text(11.5, 1.0,
            "• Incident Response Plan:\n  Detect -> Contain -> Eradicate -> Restore -> Learn\n  Real-time Grafana dashboard alerting",
            fontsize=7.8, color=TEXT_MUTED)

    # Arrow K8s -> Observability
    a_telemetry = FancyArrowPatch((10.4, 2.5), (11.1, 2.5), arrowstyle='->', mutation_scale=14, color="#C2410C", lw=2)
    ax.add_patch(a_telemetry)
    ax.text(10.45, 2.7, "Logs & Metrics", fontsize=7.5, fontweight='bold', color="#C2410C")

    # -------------------------------------------------------------
    # FOOTER / LEGEND
    # -------------------------------------------------------------
    ax.text(0.5, 0.15, "DevSecOps Verification Flow: Write (GitLab) -> Build & Test (CI) -> Scan (Gitleaks/Semgrep/Trivy) -> Store (Registry) -> Deploy (K8s Hardened) -> Observe (Prometheus/Loki)",
            fontsize=7.5, color="#64748B", style='italic')

    plt.tight_layout()
    output_pdf = "DevSecOps_HelpDesk_Architecture_Diagram.pdf"
    output_png = "DevSecOps_HelpDesk_Architecture_Diagram.png"
    plt.savefig(output_pdf, format="pdf", bbox_inches='tight', pad_inches=0.1)
    plt.savefig(output_png, format="png", bbox_inches='tight', pad_inches=0.1)
    plt.close()
    print(f"Generated {output_pdf} and {output_png} successfully.")

if __name__ == "__main__":
    create_architecture_diagram()
