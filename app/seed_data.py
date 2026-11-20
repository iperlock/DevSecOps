from werkzeug.security import generate_password_hash
from app.database import connect_with_retry, init_schema, acquire_seed_lock, release_seed_lock


def seed_database(config):
    """Create the schema and load fictional enterprise data (idempotent).

    Safe with several replicas / gunicorn workers starting at once: on
    PostgreSQL a transaction-independent advisory lock serialises seeding.
    """
    db = connect_with_retry(config)
    try:
        acquire_seed_lock(db)
        init_schema(db)
        if db.execute("SELECT COUNT(*) FROM users;").fetchone()[0] > 0:
            return
        _insert_seed_rows(db)
        db.commit()
        print("Database seeded with fictional users and tickets.")
    finally:
        release_seed_lock(db)
        db.close()


def _insert_seed_rows(db):
    # 1. Seed Users (Admin & Standard Users)
    users = [
        ("admin", "admin@tekup.tn", generate_password_hash("AdminPass2026!"), "admin", "Cybersecurity & IT Ops"),
        ("alice", "alice.smith@tekup.tn", generate_password_hash("AliceSecure#1"), "user", "Software Engineering"),
        ("bob", "bob.martin@tekup.tn", generate_password_hash("BobSupport$2"), "user", "DevOps & Cloud"),
        ("carol", "carol.dev@tekup.tn", generate_password_hash("CarolQA#2026"), "user", "Quality Assurance")
    ]

    for row in users:
        db.execute("""
        INSERT INTO users (username, email, password_hash, role, department)
        VALUES (?, ?, ?, ?, ?);
    """, row)

    # 2. Seed Fictional Sensitive Tickets
    # author_id: 1=admin, 2=alice, 3=bob, 4=carol
    tickets = [
        (
            "CRITICAL: VPN Gateway authentication failure on jump host 10.240.12.88",
            "Security Incident",
            "Critical",
            "Open",
            "Employees in Subnet-B cannot authenticate through the OpenVPN portal (https://vpn-gw01.internal.tekup.tn). "
            "Logs on gateway host 10.240.12.88 show repeated PAM radius timeouts. "
            "Fictional test creds used: vpn_test_user / TempPass991! Please investigate LDAP sync service.",
            2, # Alice
            1  # Assigned to Admin
        ),
        (
            "Staging PostgreSQL cluster backup token renewal",
            "Cloud Infrastructure",
            "High",
            "In Progress",
            "The automated WAL backup worker for internal DB cluster 'pg-staging-internal.tekup.local:5432' failed. "
            "Service account 'pg_backup_svc' token expired. Requires rotation in Kubernetes Secret 'db-backup-credentials'.",
            3, # Bob
            1  # Assigned to Admin
        ),
        (
            "BitLocker recovery key request for engineering workstation LT-8821",
            "Hardware",
            "High",
            "Open",
            "Following firmware BIOS upgrade, workstation LT-8821 is prompted for BitLocker recovery key. "
            "Device ID: 88F1-99C2-A004. Fictional recovery key ID: 449210-983120-112093-551029.",
            4, # Carol
            1
        ),
        (
            "AWS S3 developer bucket IAM policy review (arn:aws:s3:::fictional-tekup-data)",
            "Cloud Infrastructure",
            "Medium",
            "Resolved",
            "Audit finding: The staging bucket allowed public read access to /temp-logs. "
            "Policy updated to restrict access exclusively to role 'arn:aws:iam::123456789012:role/DevSecOpsWorker'.",
            2, # Alice
            3  # Assigned to Bob
        ),
        (
            "Production Redis cache eviction rate spike during peak traffic",
            "Cloud Infrastructure",
            "Low",
            "Closed",
            "Cluster redis-prod-01 reported 85% memory utilization. Maxmemory-policy adjusted to allkeys-lru.",
            3, # Bob
            None
        )
    ]

    for row in tickets:
        db.execute("""
        INSERT INTO tickets (title, category, priority, status, description, author_id, assigned_to)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """, row)

    # 3. Seed Ticket Comments
    comments = [
        (1, 1, "Admin acknowledged: Verified radius daemon status. Restarting LDAP synchronization service at 10.240.12.90."),
        (1, 2, "Alice: Confirmed, VPN tunnel established after radius service restart."),
        (2, 1, "Admin: Secret rotation initiated. New secret manifest will be committed via CI/CD pipeline."),
        (4, 3, "Bob: Verified S3 bucket ACL via AWS CLI test suite. Public access blocked.")
    ]

    for row in comments:
        db.execute("""
        INSERT INTO comments (ticket_id, author_id, comment)
        VALUES (?, ?, ?);
    """, row)

    # 4. Seed Audit Logs
    audit = [
        (1, "LOGIN_SUCCESS", "192.168.1.10", "Admin logged in from administrative subnet"),
        (2, "TICKET_CREATED", "192.168.1.25", "Alice created ticket #1"),
        (3, "TICKET_CREATED", "192.168.1.42", "Bob created ticket #2")
    ]
    for row in audit:
        db.execute("""
        INSERT INTO audit_logs (user_id, action, ip_address, details)
        VALUES (?, ?, ?, ?);
    """, row)
