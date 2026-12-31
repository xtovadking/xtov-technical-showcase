"""Local educational follow-up control plane; never contacts external services."""
from contextlib import contextmanager
import hashlib
import json
import sqlite3

class Conflict(ValueError):
    """A previously observed identifier was reused with different content."""

class DefiniteFailure(Exception):
    """The mock provider guarantees that no effect occurred."""

class AmbiguousDelivery(Exception):
    """The mock provider cannot confirm whether a side effect occurred."""

def fingerprint(*fields):
    return hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()

@contextmanager
def transaction(path):
    connection = sqlite3.connect(path, timeout=15, isolation_level=None)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("BEGIN IMMEDIATE")
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()

class MockProvider:
    """Separate durable effect ledger; not an actual messaging service."""
    def __init__(self, path):
        self.path = path
        with transaction(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS effects (key TEXT PRIMARY KEY, body TEXT NOT NULL)")

    def send(self, key, body, fault=None):
        if fault not in (None, "definite_failure", "timeout_before", "timeout_after"):
            raise ValueError("Unknown fault")
        if fault == "definite_failure":
            raise DefiniteFailure()
        if fault == "timeout_before":
            raise AmbiguousDelivery()
        with transaction(self.path) as db:
            old = db.execute("SELECT body FROM effects WHERE key=?", (key,)).fetchone()
            if old and old["body"] != body:
                raise Conflict("Provider key reused with different payload")
            db.execute("INSERT OR IGNORE INTO effects VALUES (?,?)", (key, body))
        if fault == "timeout_after":
            raise AmbiguousDelivery()

    def confirmed(self, key):
        # Positive evidence only. An absent row is not a generic delivery guarantee.
        with transaction(self.path) as db:
            return db.execute("SELECT 1 FROM effects WHERE key=?", (key,)).fetchone() is not None

    def effect_keys(self):
        with transaction(self.path) as db:
            return {row[0] for row in db.execute("SELECT key FROM effects")}

    def effect_count(self):
        with transaction(self.path) as db:
            return db.execute("SELECT COUNT(*) FROM effects").fetchone()[0]

class Workflow:
    """Persistent jobs and event deduplication; one logical effect per request/step."""
    def __init__(self, path, provider):
        self.path = path
        self.provider = provider
        with transaction(path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                key TEXT PRIMARY KEY, request_id TEXT NOT NULL, step TEXT NOT NULL,
                draft TEXT NOT NULL, state TEXT NOT NULL, paused INTEGER NOT NULL DEFAULT 0,
                attempts INTEGER NOT NULL DEFAULT 0,
                CHECK(state IN ('queued','sending','uncertain','sent')),
                CHECK(paused IN (0,1))
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY, key TEXT NOT NULL, payload_hash TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS audit (
                sequence INTEGER PRIMARY KEY, key TEXT NOT NULL, action TEXT NOT NULL
            )""")

    @staticmethod
    def _log(db, key, action):
        db.execute("INSERT INTO audit(key,action) VALUES (?,?)", (key, action))

    def ingest(self, event_id, request_id, step, draft):
        """Same business operation maps to same immutable effect key."""
        if not all(isinstance(s, str) and s.strip() for s in (event_id, request_id, step, draft)):
            raise ValueError("Identifiers and draft must be non-empty strings")
        key = fingerprint(request_id, step)
        payload_hash = fingerprint(request_id, step, draft)
        with transaction(self.path) as db:
            existing = db.execute("SELECT * FROM events WHERE event_id=?", (event_id,)).fetchone()
            if existing:
                if existing["payload_hash"] != payload_hash:
                    raise Conflict("Event ID reused with a different payload")
                self._log(db, key, "duplicate_event")
                return key
            job = db.execute("SELECT draft FROM jobs WHERE key=?", (key,)).fetchone()
            if job and job["draft"] != draft:
                raise Conflict("Immutable job reused with different draft")
            if not job:
                db.execute("INSERT INTO jobs(key,request_id,step,draft,state) VALUES (?,?,?,?,'queued')",
                           (key, request_id, step, draft))
            db.execute("INSERT INTO events VALUES (?,?,?)", (event_id, key, payload_hash))
            self._log(db, key, "duplicate_operation" if job else "queued")
            return key

    def get(self, key):
        with transaction(self.path) as db:
            row = db.execute("SELECT * FROM jobs WHERE key=?", (key,)).fetchone()
            if row is None:
                raise KeyError(key)
            return dict(row)

    def audit(self, key):
        with transaction(self.path) as db:
            return [r[0] for r in db.execute("SELECT action FROM audit WHERE key=? ORDER BY sequence", (key,))]

    def pause(self, key):
        """Human intervention blocks queued work; it cannot recall in-flight effects."""
        with transaction(self.path) as db:
            if not db.execute("UPDATE jobs SET paused=1 WHERE key=?", (key,)).rowcount:
                raise KeyError(key)
            self._log(db, key, "human_pause")

    def resume(self, key):
        """Explicit hand-back; it does not clear uncertain delivery."""
        with transaction(self.path) as db:
            if not db.execute("UPDATE jobs SET paused=0 WHERE key=?", (key,)).rowcount:
                raise KeyError(key)
            self._log(db, key, "human_resume")

    def claim(self, key):
        with transaction(self.path) as db:
            changed = db.execute("""UPDATE jobs SET state='sending', attempts=attempts+1
                WHERE key=? AND state='queued' AND paused=0""", (key,)).rowcount
            if not changed:
                return None
            self._log(db, key, "claimed")
            return db.execute("SELECT draft FROM jobs WHERE key=?", (key,)).fetchone()[0]

    def _settle(self, key, state, action, expected="sending"):
        with transaction(self.path) as db:
            changed = db.execute("UPDATE jobs SET state=? WHERE key=? AND state=?",
                                 (state, key, expected)).rowcount
            if changed:
                self._log(db, key, action)
            return bool(changed)

    def dispatch(self, key, fault=None):
        """One claim per attempt; known non-delivery can retry, unknown must reconcile."""
        draft = self.claim(key)
        if draft is None:
            return "blocked"
        try:
            self.provider.send(key, draft, fault)
        except DefiniteFailure:
            self._settle(key, "queued", "definite_failure")
            return "retryable"
        except AmbiguousDelivery:
            self._settle(key, "uncertain", "ambiguous_delivery")
            return "uncertain"
        # An unhandled process/provider failure leaves a durable 'sending' record.
        self._settle(key, "sent", "confirmed")
        return "sent"

    def recover_abandoned(self, key, *, workers_stopped):
        """Operator-only lab step. Caller must actually establish worker quiescence."""
        if workers_stopped is not True:
            raise ValueError("Stop workers before recovering an abandoned claim")
        return self._settle(key, "uncertain", "abandoned_claim", expected="sending")

    def reconcile(self, key):
        """Positive provider evidence can close an uncertain job; absence stays uncertain."""
        if self.get(key)["state"] != "uncertain":
            return False
        if not self.provider.confirmed(key):
            return False
        return self._settle(key, "sent", "reconciled", expected="uncertain")

    def counts(self):
        with transaction(self.path) as db:
            return {"jobs": db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
                    "events": db.execute("SELECT COUNT(*) FROM events").fetchone()[0],
                    "sent": db.execute("SELECT COUNT(*) FROM jobs WHERE state='sent'").fetchone()[0],
                    "attempts": db.execute("SELECT COALESCE(SUM(attempts),0) FROM jobs").fetchone()[0]}
