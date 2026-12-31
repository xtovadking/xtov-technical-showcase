"""Public, synthetic SQLite guard lab. Not XTOV's commercial validator.

Run: python examples/acceptance_smoke.py
No payment, CRM, mail, network, credentials, or production integration.
Each test supplies trusted fixture facts; real identity, authentication, source
freshness, and provider reconciliation are intentionally outside this lab.
"""
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


class Lab:
    def __init__(self, path):
        self.path = path
        with sqlite3.connect(path) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS receipts (
                    tenant TEXT NOT NULL, event_id TEXT NOT NULL,
                    fingerprint TEXT NOT NULL, status TEXT NOT NULL,
                    PRIMARY KEY (tenant, event_id));
                CREATE TABLE IF NOT EXISTS reservations (
                    tenant TEXT NOT NULL, operation TEXT NOT NULL,
                    PRIMARY KEY (tenant, operation));
            """)

    def reserve(self, tenant, event, operation, fingerprint, permitted):
        """Fixture-approved local reservation; never a real side effect."""
        with sqlite3.connect(self.path, timeout=5) as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT fingerprint FROM receipts WHERE tenant=? AND event_id=?",
                (tenant, event),
            ).fetchone()
            if previous:
                return "prior_event" if previous[0] == fingerprint else "event_conflict"
            if not permitted:
                result = "blocked"
            else:
                cursor = db.execute(
                    """INSERT INTO reservations VALUES (?,?)
                       ON CONFLICT(tenant, operation) DO NOTHING""",
                    (tenant, operation),
                )
                result = "reserved" if cursor.rowcount == 1 else "existing"
            db.execute("INSERT INTO receipts VALUES (?,?,?,?)",
                       (tenant, event, fingerprint, result))
            return result

    def counts(self):
        with sqlite3.connect(self.path) as db:
            return (
                db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0],
                db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0],
            )


def lead_guard(verified_identity):
    return verified_identity is True


def message_guard(active, approved_payload, current_payload, outcome):
    return (active is True and approved_payload is not None
            and approved_payload == current_payload and outcome == "none")


def reminder_guard(status, outstanding, fresh, overdue, approved_revision, current_revision):
    return (status == "unpaid" and type(outstanding) is int and outstanding > 0
            and fresh is True and overdue is True and approved_revision is not None
            and approved_revision == current_revision)


def invoice_guard(status, fresh, requester, reviewer, approved_digest,
                  current_digest, approval_valid, denied=False):
    return (status == "open" and fresh is True and bool(requester) and bool(reviewer)
            and requester != reviewer and approved_digest is not None
            and approved_digest == current_digest and approval_valid is True
            and denied is False)


class PublicSmokeTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.lab = Lab(str(Path(work.name) / "synthetic.sqlite"))

    def reserve(self, event="event-1", operation="company:example",
                permitted=True, fingerprint=None, tenant="tenant-a"):
        return self.lab.reserve(tenant, event, operation,
                                fingerprint or operation, permitted)

    def test_lead_distinct_events_one_company(self):
        self.assertEqual(self.reserve(permitted=lead_guard(True)), "reserved")
        self.assertEqual(self.reserve("event-2", permitted=lead_guard(True)), "existing")
        self.assertEqual(self.lab.counts(), (1, 2))

    def test_lead_eight_concurrent_events(self):
        with ThreadPoolExecutor(max_workers=8) as executor:
            statuses = list(executor.map(lambda i: self.reserve(f"event-{i}"), range(8)))
        self.assertEqual(statuses.count("reserved"), 1)
        self.assertEqual(statuses.count("existing"), 7)
        self.assertEqual(self.lab.counts(), (1, 8))

    def test_lead_unverified_identity(self):
        self.assertEqual(self.reserve(permitted=lead_guard(False)), "blocked")
        self.assertEqual(self.lab.counts(), (0, 1))

    def test_exact_event_replay(self):
        self.assertEqual(self.reserve(), "reserved")
        self.assertEqual(self.reserve(), "prior_event")
        self.assertEqual(self.lab.counts(), (1, 1))

    def test_event_conflict(self):
        self.reserve()
        self.assertEqual(self.reserve(fingerprint="changed"), "event_conflict")
        self.assertEqual(self.lab.counts(), (1, 1))

    def test_tenant_isolation(self):
        self.assertEqual(self.reserve(), "reserved")
        self.assertEqual(self.reserve(tenant="tenant-b"), "reserved")
        self.assertEqual(self.lab.counts(), (2, 2))

    def test_message_matching_approval(self):
        self.assertEqual(self.reserve(operation="message:step-1", permitted=
                         message_guard(True, "text-A", "text-A", "none")), "reserved")

    def test_message_human_takeover(self):
        self.assertEqual(self.reserve(operation="message:step-1", permitted=
                         message_guard(False, "text-A", "text-A", "none")), "blocked")

    def test_message_changed_payload(self):
        self.assertEqual(self.reserve(operation="message:step-1", permitted=
                         message_guard(True, "text-A", "text-B", "none")), "blocked")

    def test_message_ambiguous_outcome(self):
        self.assertEqual(self.reserve(operation="message:step-1", permitted=
                         message_guard(True, "text-A", "text-A", "unknown")), "blocked")

    def test_reminder_eligible(self):
        self.assertEqual(self.reserve(operation="reminder:invoice-1:stage-1", permitted=
                         reminder_guard("unpaid", 12000, True, True, 1, 1)), "reserved")

    def test_reminder_paid_after_approval(self):
        self.assertEqual(self.reserve(operation="reminder:invoice-1:stage-1", permitted=
                         reminder_guard("paid", 0, True, True, 1, 2)), "blocked")
        self.assertEqual(self.lab.counts(), (0, 1))

    def test_reminder_stale_read(self):
        self.assertEqual(self.reserve(operation="reminder:invoice-1:stage-1", permitted=
                         reminder_guard("unpaid", 12000, False, True, 1, 1)), "blocked")

    def test_invoice_release_then_duplicate(self):
        guard = invoice_guard("open", True, "clerk", "reviewer", "v1", "v1", True)
        self.assertEqual(self.reserve(operation="invoice:supplier-1:inv-1",
                                       permitted=guard), "reserved")
        self.assertEqual(self.reserve("event-2", operation="invoice:supplier-1:inv-1",
                                       permitted=guard), "existing")

    def test_invoice_changed_digest(self):
        self.assertEqual(self.reserve(operation="invoice:supplier-1:inv-1", permitted=
                         invoice_guard("open", True, "clerk", "reviewer", "v1", "v2", True)),
                         "blocked")

    def test_invoice_separation_of_duties(self):
        self.assertEqual(self.reserve(operation="invoice:supplier-1:inv-1", permitted=
                         invoice_guard("open", True, "clerk", "clerk", "v1", "v1", True)),
                         "blocked")

    def test_invoice_denial(self):
        self.assertEqual(self.reserve(operation="invoice:supplier-1:inv-1", permitted=
                         invoice_guard("open", True, "clerk", "reviewer", "v1", "v1",
                                       True, denied=True)), "blocked")

    def test_invoice_already_paid(self):
        self.assertEqual(self.reserve(operation="invoice:supplier-1:inv-1", permitted=
                         invoice_guard("paid", True, "clerk", "reviewer", "v1", "v1", True)),
                         "blocked")


if __name__ == "__main__":
    unittest.main(verbosity=2)
