# Local validation evidence

[Back to showcase](../README.md)

The internal reference suites were rerun locally on December 31, 2026, with the overdue-reminder refinement rerun on January 1 and its pilot profile validated on January 2, 2027, using
Python 3.12.16 and the standard-library SQLite module. Only synthetic fixtures
were used. The recorded logs are included as evidence of execution, not as a
claim that the underlying private implementations are available in this repo.

| Internal prototype | Version | Tests passed | Trace evidence | Actual test log |
|---|---|---:|---|---|
| Lead intake | 0.1.1 | 21/21 | Concurrent tests included in suite | [Log](lead-intake-tests.txt) |
| WhatsApp / CRM | 0.2.0-dev.1 | 17/17 | 4 traces, 36/36 decisions | [Log](whatsapp-crm-tests.txt) |
| Overdue reminders | 0.3.0-dev.1 | 76/76 (48 inherited + 28 pilot) | 20 traces, 184/184 decisions | [Log](overdue-reminders-v0.3.0-dev.1-tests.txt) |
| Invoice approval | 0.1.0-dev.1 | 36/36 | Concurrent and rollback tests included | [Log](invoice-approval-tests.txt) |

**Total: 150/150 internal tests passed.** Trace counts are complementary
observations, not extra unit tests. Internal code and full test fixtures
remain private; the logs report measured local results. The results are
not independent third-party certification. The previous overdue-reminder suites remain available as historical evidence: v0.2.0-dev.2 passed 33/33 tests and 87/87 trace decisions ([log](overdue-reminders-tests.txt)); v0.2.0-dev.3 passed 48/48 tests and 106/106 trace decisions ([log](overdue-reminders-dev.3-tests.txt)). Neither historical run is added to the current total. The new 76-test suite includes 48 inherited regression tests and 28 pilot tests, with 12 legacy and eight pilot traces. Both blueprint structural checks passed; clean archive rerun passed. No participant workload, payment outcome or live delivery was measured.

## Publicly reproducible checks

The standalone [public SQLite guard lab](../examples/acceptance_smoke.py)
runs 18 smaller, independently written tests using temporary databases.
It illustrates selected invariants, not the full internal workflows.

```bash
python examples/acceptance_smoke.py
```

**18/18 public lab tests passed** locally. [Recorded execution log](public-smoke-tests.txt).

The separate [XTOV #002 newsletter companion](../examples/xtov-002-reliable-follow-up/README.md) has its own 19-test acceptance suite and synthetic workload, also covered by public CI. It is not included in the private-suite total.

The [machine-readable execution summary](execution-summary.json) records counts,
trace results and runtime information. No live authentication, CRM, billing,
financial or messaging integration was attempted. No actual messages or
payments were sent; local reservations are not external actions.
