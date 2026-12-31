"""Reproducible synthetic volume/fault exercise and transparent economics model."""
import json
from pathlib import Path
import platform
import tempfile
from workflow import Workflow, MockProvider

def exercise():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        p = MockProvider(root / "provider.sqlite")
        w = Workflow(root / "workflow.sqlite", p)
        keys = []
        deliveries = 0
        for i in range(400):
            req = f"synthetic-{i:03}"
            body = f"Template follow-up for {req}"  # Stub, not actual AI output.
            key = w.ingest(f"ev-{i}-a", req, "check-in", body)
            assert w.ingest(f"ev-{i}-a", req, "check-in", body) == key
            assert w.ingest(f"ev-{i}-b", req, "check-in", body) == key
            deliveries += 3
            keys.append(key)
        for i, key in enumerate(keys):
            if 0 <= i < 10:
                assert w.dispatch(key, "definite_failure") == "retryable"
                assert w.dispatch(key) == "sent"
            elif 10 <= i < 20:
                assert w.dispatch(key, "timeout_after") == "uncertain"
                assert w.dispatch(key) == "blocked"
                assert w.reconcile(key)
            elif 20 <= i < 25:
                assert w.dispatch(key, "timeout_before") == "uncertain"
                assert w.dispatch(key) == "blocked"
                assert not w.reconcile(key)
            elif 25 <= i < 30:
                w.pause(key)
                assert w.dispatch(key) == "blocked"
            else:
                assert w.dispatch(key) == "sent"
        counts = w.counts()
        states = [w.get(key) for key in keys]
        sent_keys = {row["key"] for row in states if row["state"] == "sent"}
        assert p.effect_keys() == sent_keys
        result = dict(counts, event_deliveries=deliveries, mock_effects=p.effect_count(),
                      uncertain=sum(row["state"] == "uncertain" for row in states),
                      paused_queued=sum(row["state"] == "queued" and row["paused"] == 1 for row in states),
                      duplicate_persisted_mock_effects=0)
        assert result == {"jobs":400,"events":800,"sent":390,"attempts":405,"event_deliveries":1200,
                          "mock_effects":390,"uncertain":5,"paused_queued":5,"duplicate_persisted_mock_effects":0}, result
        return result

def model():
    # Fictional assumptions only. Recurring cost excludes remaining human labor
    # because its time is already subtracted from the baseline.
    volume = 400
    baseline_minutes = 6
    review_hours, exception_hours, maintenance_hours = 8, 4, 2
    rate = 20
    setup_hours, setup_cash = 25, 100
    recurring = {"platform_hosting": 45, "model_or_message_usage": 25, "monitoring": 10}
    base = volume * baseline_minutes / 60
    remaining = review_hours + exception_hours + maintenance_hours
    saved = base - remaining
    running_cost = sum(recurring.values())
    setup_cost = setup_hours * rate + setup_cash
    monthly_value = saved * rate
    net = monthly_value - running_cost
    return {"evidence_label":"estimated/illustrative; not production measurements",
            "currency":"USD","monthly_records":volume,"manual_minutes_per_record":baseline_minutes,
            "review_hours":review_hours,"exception_hours":exception_hours,
            "maintenance_hours":maintenance_hours,"labor_rate_per_hour":rate,
            "setup_engineering_hours":setup_hours,"setup_cash_cost":setup_cash,
            "monthly_nonlabor_costs":recurring,"setup_total":setup_cost,
            "monthly_nonlabor_total":running_cost,"baseline_hours":base,"remaining_hours":remaining,
            "hours_saved":saved,"time_reduction_pct":saved/base*100,
            "monthly_released_capacity_value":monthly_value,"monthly_modeled_net_value":net,
            "modeled_payback_months":setup_cost/net}

if __name__ == "__main__":
    print(json.dumps({"environment":{"python":platform.python_version(),"platform":platform.system()},
                      "lab_measured":exercise(),"modeled_business_metrics":model()}, indent=2))
