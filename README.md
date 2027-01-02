# XTOV Engineering — Technical Showcase

**Build Better AI Systems.**

[![Public acceptance CI](https://github.com/xtovadking/xtov-technical-showcase/actions/workflows/public-acceptance.yml/badge.svg?branch=main)](https://github.com/xtovadking/xtov-technical-showcase/actions/workflows/public-acceptance.yml)

Practical AI and automation engineering, grounded in explicit requirements,
failure-aware design, and reproducible acceptance evidence. This public
portfolio documents how workflows behave when events repeat, approvals
change, human operators intervene, or external state becomes uncertain.

[XTOV Automation Workflow Architect](https://www.agensi.io/skills/xtov-automation-workflow-architect) ·
[Free engineering newsletter](https://xtov-engineering.kit.com/newsletter) ·
[GitHub profile](https://github.com/xtovadking)

## Technical case studies

| Case study | Engineering focus | Internal offline suite |
|---|---|---:|
| [01 · Lead intake and company deduplication](case-studies/lead-intake-deduplication.md) | Verified entity identity, event replay, atomic uniqueness | 21/21 |
| [02 · WhatsApp/CRM workflow reliability](case-studies/whatsapp-crm-reliability.md) | Idempotency, human takeover, version-bound approval, uncertain delivery | 17/17 |
| [03 · Payment-aware overdue invoice reminders](case-studies/overdue-invoice-reminders.md) | Fresh billing state, partial payments, cadence, customer exclusions, supervised pilot baseline | 76/76 |
| [04 · Invoice approval and duplicate payment prevention](case-studies/invoice-approval.md) | Supplier invoice identity, exact approval, separation of duties, unique local reservations | 36/36 |

**150 internal prototype tests passed** across the four separate suites.
The WhatsApp/CRM and reminder suites also exercise authored event traces;
trace counts are not additional independent tests.

## Run a public acceptance lab

The repository includes a deliberately small, standalone [SQLite guard lab](examples/acceptance_smoke.py)
with **18 runnable synthetic tests** covering selected patterns from all four
case studies. It is separate from the complete internal prototype suites and
does not reproduce the commercial skill or all of its tests.

Use Python 3.10+ with its standard-library SQLite module:

```bash
python examples/acceptance_smoke.py
```

No dependency installation, API keys, network connection, CRM, messaging
system, or financial account is required.

The public acceptance workflow runs these checks on Python 3.10, 3.12, and
3.14 on pushes and pull requests targeting `main`, and on manual dispatch.
See the [actual CI runs](https://github.com/xtovadking/xtov-technical-showcase/actions/workflows/public-acceptance.yml)
and [validation evidence](evidence/README.md) for the distinction between
public reproduction and the recorded internal runs. CI does not execute the
private suites or live integrations.

## Newsletter engineering resource — XTOV #001

[Building Reliable AI Automation Workflows: Beyond the Happy Path](https://xtov-engineering.kit.com/posts/xtov-001-building-reliable-ai-automation-workflows-beyond-the-happy-path)

Explore practical engineering principles for idempotency, human intervention, version-bound approvals, uncertain execution outcomes, and reproducible acceptance testing.

## Newsletter case study lab — XTOV #002

**Read the published article:** [Reliable AI Automation: Cost, Time Savings & Business Impact](https://xtov-engineering.kit.com/posts/xtov-002-reliable-ai-automation).

[Engineering Reliable AI Automation: Measuring Cost, Time Savings, and Business Impact](examples/xtov-002-reliable-follow-up/README.md)
is a separate reproducible educational companion. Its **19 local acceptance tests**
exercise duplicate events, concurrent claims, human pauses, restart recovery,
and ambiguous outcomes. A synthetic 400-job exercise records 390 confirmed
mock effects, five unresolved uncertain jobs and five paused jobs. The cost
and time-savings model contains illustrative assumptions, not customer results.

```bash
python -m unittest discover -s examples/xtov-002-reliable-follow-up -v
python examples/xtov-002-reliable-follow-up/scenario.py
```

The public CI runs both the original 18-test guard lab and the newsletter
companion tests and workload exercise on the configured Python versions.
These are separate from the 150 internal prototype tests. No actual LLM,
customer system or messaging provider is contacted.

## Engineering principles

- Separate delivery-event identity from business-entity or effect identity.
- Enforce uniqueness atomically; do not rely on an unguarded lookup-then-write.
- Scope human authorization to the exact proposed version and target.
- Verify authoritative state immediately before a local action reservation.
- Treat ambiguous external outcomes as reconciliation cases, not blind retries.
- Distinguish tested local behavior from unverified distributed integration.

## Scope and product

These are synthetic architecture examples **not production integrations**.
The public lab accepts trusted test fixtures, uses a local SQLite database,
and never sends messages, modifies a CRM, or initiates payments. Live identity
verification, external authorization, provider-specific schemas, delivery
reconciliation and integration acceptance remain separate engineering tasks.
A unique local reservation does not guarantee exactly-once external execution.

The [commercial XTOV Automation Workflow Architect](https://www.agensi.io/skills/xtov-automation-workflow-architect)
provides a structured workflow-design methodology, reusable blueprint
contracts, platform mapping guidance, approval and recovery controls, and
offline structural validation. The full paid package and private prototype
implementations are not distributed here.

## Feedback and updates

Technical review is welcome: particularly identity provenance, authorization
boundaries, consistency of source data, and ambiguous external outcomes.
Use the [technical feedback form](https://github.com/xtovadking/xtov-technical-showcase/issues/new/choose)
and [review guide](CONTRIBUTING.md) for reproducible feedback without posting
private data, credentials, customer records, or payment details.

Subscribe to the [XTOV Engineering Newsletter](https://xtov-engineering.kit.com/newsletter)
for engineering case studies, practical AI workflows, resources, and product updates.

— **Xto Vadking, XTOV Engineering**
