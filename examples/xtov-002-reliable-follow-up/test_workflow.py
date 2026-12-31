import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import unittest
from workflow import Workflow, MockProvider, Conflict

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.provider = MockProvider(self.path / "provider.sqlite")
        self.w = Workflow(self.path / "workflow.sqlite", self.provider)

    def job(self, event="e1", request="request-1", draft="Synthetic follow-up"):
        return self.w.ingest(event, request, "follow-up-1", draft)

    def test_normal_delivery(self):
        key = self.job()
        self.assertEqual(self.w.dispatch(key), "sent")
        self.assertEqual(self.w.get(key)["state"], "sent")
        self.assertEqual(self.provider.effect_count(), 1)

    def test_same_event_is_noop(self):
        self.assertEqual(self.job(), self.job())
        self.assertEqual(self.w.counts()["events"], 1)
        self.assertEqual(self.w.counts()["jobs"], 1)

    def test_semantic_duplicate_is_noop(self):
        self.assertEqual(self.job(), self.job("e2"))
        self.assertEqual(self.w.counts()["events"], 2)
        self.assertEqual(self.w.counts()["jobs"], 1)

    def test_event_payload_conflict(self):
        self.job()
        with self.assertRaises(Conflict):
            self.job(draft="Changed draft")

    def test_operation_payload_conflict(self):
        key = self.job()
        with self.assertRaises(Conflict):
            self.job("e2", draft="Changed draft")
        self.assertEqual(self.w.get(key)["draft"], "Synthetic follow-up")
        self.assertEqual(self.w.counts()["events"], 1)

    def test_concurrent_duplicate_ingest(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            keys = list(pool.map(lambda i: self.job("e" + str(i % 4)), range(24)))
        self.assertEqual(len(set(keys)), 1)
        self.assertEqual(self.w.counts()["events"], 4)

    def test_concurrent_dispatch_single_effect(self):
        key = self.job()
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(lambda _: self.w.dispatch(key), range(16)))
        self.assertEqual(outcomes.count("sent"), 1)
        self.assertEqual(outcomes.count("blocked"), 15)
        self.assertEqual(self.provider.effect_count(), 1)
        self.assertEqual(self.w.get(key)["attempts"], 1)

    def test_human_pause_and_explicit_resume(self):
        key = self.job()
        self.w.pause(key)
        self.assertEqual(self.w.dispatch(key), "blocked")
        self.assertEqual(self.provider.effect_count(), 0)
        self.w.resume(key)
        self.assertEqual(self.w.dispatch(key), "sent")

    def test_pause_survives_restart(self):
        key = self.job()
        self.w.pause(key)
        restarted = Workflow(self.path / "workflow.sqlite", self.provider)
        self.assertEqual(restarted.dispatch(key), "blocked")

    def test_definite_failure_allows_retry(self):
        key = self.job()
        self.assertEqual(self.w.dispatch(key, "definite_failure"), "retryable")
        self.assertEqual(self.provider.effect_count(), 0)
        self.assertEqual(self.w.dispatch(key), "sent")
        self.assertEqual(self.w.get(key)["attempts"], 2)

    def test_timeout_after_effect_reconciles_once(self):
        key = self.job()
        self.assertEqual(self.w.dispatch(key, "timeout_after"), "uncertain")
        self.assertEqual(self.provider.effect_count(), 1)
        self.assertEqual(self.w.dispatch(key), "blocked")
        self.assertTrue(self.w.reconcile(key))
        self.assertEqual(self.w.get(key)["state"], "sent")
        self.assertFalse(self.w.reconcile(key))
        self.assertEqual(self.provider.effect_count(), 1)

    def test_timeout_before_effect_stays_uncertain(self):
        key = self.job()
        self.assertEqual(self.w.dispatch(key, "timeout_before"), "uncertain")
        self.assertFalse(self.w.reconcile(key))
        self.assertEqual(self.w.dispatch(key), "blocked")
        self.assertEqual(self.w.get(key)["state"], "uncertain")
        self.assertEqual(self.provider.effect_count(), 0)

    def test_human_resume_does_not_clear_uncertainty(self):
        key = self.job()
        self.w.dispatch(key, "timeout_before")
        self.w.pause(key)
        self.w.resume(key)
        self.assertEqual(self.w.dispatch(key), "blocked")

    def test_crash_after_claim_requires_quiescence(self):
        key = self.job()
        self.assertIsNotNone(self.w.claim(key))
        restarted = Workflow(self.path / "workflow.sqlite", self.provider)
        self.assertEqual(restarted.dispatch(key), "blocked")
        with self.assertRaises(ValueError):
            restarted.recover_abandoned(key, workers_stopped=False)
        self.assertTrue(restarted.recover_abandoned(key, workers_stopped=True))
        self.assertFalse(restarted.reconcile(key))
        self.assertEqual(restarted.get(key)["state"], "uncertain")

    def test_crash_after_effect_reconciles(self):
        key = self.job()
        draft = self.w.claim(key)
        self.provider.send(key, draft)
        restarted = Workflow(self.path / "workflow.sqlite", MockProvider(self.path / "provider.sqlite"))
        self.assertTrue(restarted.recover_abandoned(key, workers_stopped=True))
        self.assertTrue(restarted.reconcile(key))
        self.assertEqual(restarted.dispatch(key), "blocked")
        self.assertEqual(self.provider.effect_count(), 1)

    def test_completed_job_persists_across_restart(self):
        key = self.job()
        self.w.dispatch(key)
        restarted = Workflow(self.path / "workflow.sqlite", MockProvider(self.path / "provider.sqlite"))
        self.assertEqual(restarted.dispatch(key), "blocked")
        self.assertEqual(restarted.get(key)["state"], "sent")

    def test_mock_provider_immutable_idempotency(self):
        key = self.job()
        self.provider.send(key, "Synthetic follow-up")
        self.provider.send(key, "Synthetic follow-up")
        with self.assertRaises(Conflict):
            self.provider.send(key, "Different")
        self.assertEqual(self.provider.effect_count(), 1)

    def test_inflight_pause_cannot_recall_effect(self):
        key = self.job()
        draft = self.w.claim(key)
        self.w.pause(key)
        self.provider.send(key, draft)
        self.assertTrue(self.w.recover_abandoned(key, workers_stopped=True))
        self.assertTrue(self.w.reconcile(key))
        self.assertEqual(self.w.get(key)["paused"], 1)
        self.assertEqual(self.provider.effect_count(), 1)

    def test_audit_trace(self):
        key = self.job()
        self.job()
        self.w.pause(key)
        self.w.resume(key)
        self.w.dispatch(key)
        self.assertEqual(self.w.audit(key), ["queued", "duplicate_event", "human_pause",
                                             "human_resume", "claimed", "confirmed"])

if __name__ == "__main__":
    unittest.main()
