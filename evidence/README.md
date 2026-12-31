# Local validation evidence

[Back to showcase](../README.md)

The internal reference suites were rerun locally on December 31, 2026 with
Python 3.12.16 and the standard-library SQLite module. Only synthetic fixtures
were used. The recorded logs are included as evidence of execution, not as a
claim that the underlying private implementations are available in this repo.

| Internal prototype | Version | Tests passed | Trace evidence | Actual test log |
|---|---|---:|---|---|
| Lead intake | 0.1.1 | 21/21 | Concurrent tests included in suite | [Log](lead-intake-tests.txt) |
| WhatsApp / CRM | 0.2.0-dev.1 | 17/17 | 4 traces, 36/36 decisions | [Log](whatsapp-crm-tests.txt) |
| Overdue reminders | 0.2.0-dev.2 | 33/33 | 10 traces, 87/87 decisions | [Log](overdue-reminders-tests.txt) |
| Invoice approval | 0.1.0-dev.1 | 36/36 | Concurrent and rollback tests included | [Log](invoice-approval-tests.txt) |

**Total: 107/107 internal tests passed.** Trace counts are complementary
observations, not extra unit tests. Internal code and full test fixtures
remain private; the logs report measured local results. The results are
not independent third-party certification.

## Publicly reproducible checks

The standalone [public SQLite guard lab](../examples/acceptance_smoke.py)
runs 18 smaller, independently written tests using temporary databases.
It illustrates selected invariants, not the full internal workflows.

```bash
python examples/acceptance_smoke.py
```

**18/18 public lab tests passed** locally. [Recorded execution log](public-smoke-tests.txt).

The [machine-readable execution summary](execution-summary.json) records counts,
trace results and runtime information. No live authentication, CRM, billing,
financial or messaging integration was attempted. No actual messages or
payments were sent; local reservations are not external actions.
