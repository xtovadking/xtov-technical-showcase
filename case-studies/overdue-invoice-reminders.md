# XTOV: payment-aware overdue invoice reminders

**Technical review brief | v0.2.0-dev.2 (public brief; private prototype)**

**Xto Vadking • XTOV Engineering**

## The problem

Inspired by Ryan Allis's freelancer invoice-reminder scenario: an invoice
is scheduled for follow-up, but the client pays before the reminder is sent.
A workflow that relies only on its scheduled job or last payment webhook
may still chase a client who already paid.

The proposed design makes the latest authoritative invoice record a mandatory
dispatch precondition. No existing approval or queued reminder can override it.

## The blueprint

1. Obtain an authoritative invoice snapshot: status, outstanding balance,
   due date, revision and observation time.
2. Prepare a reminder only for an eligible overdue, unpaid invoice; record the
   occurrence and bind human approval to the exact message and invoice revision.
3. Immediately before locally authorizing the send, reconcile a fresh source
   snapshot. Block paid or void invoices. Hold partial, disputed, unknown,
   missing, stale or inconsistent status rather than guessing.
4. Persist the send reservation and idempotency record atomically. Duplicate
   jobs or concurrent deliveries cannot create a second reservation for an
   already reserved, uncertain or confirmed reminder occurrence.
5. Reconcile the outcome. If delivery is uncertain, do not blindly retry.
   Definitive proof of non-delivery, new approval and a new payment-status
   check are required before a bounded retry.

**Core semantic invariant:** a new simulated send reservation is permitted
only when the current source is authoritatively unpaid and overdue, the
exact approved message and its invoice revision remain valid, the cadence
is eligible, and no matching unresolved or successful delivery exists.

## Reproducible acceptance evidence

The offline reference validator was executed with Python and SQLite. All
33 automated tests passed, and all 87 independently authored event decisions
in 10 synthetic acceptance traces matched expected outcomes. The 33-test
suite includes trace replay, database persistence and concurrency tests;
these counts are complementary rather than additive.

| Scenario | Actual validated behavior |
|---|---|
| Client pays after reminder is scheduled | New dispatch blocked |
| Payment is only discovered on the final read | New dispatch blocked |
| Duplicate scheduler or webhook delivery | No second reservation |
| Concurrent distinct dispatch jobs | Exactly one local reservation in the test |
| Missing, stale or conflicting billing state | Block; reconcile and review |
| Partial payment or dispute | Block automatic reminder |
| Message differs from approved version | Block |
| Uncertain delivery outcome | No blind retry |
| Payment after uncertain delivery | No new send, even after proven non-effect |
| Proven non-effect while still eligible | Bounded retry only after fresh review |

## Boundary and review questions

This is a synthetic, platform-neutral blueprint and executable reference
validator, not a live invoice integration. The final source snapshot is
supplied by a fixture; a production implementation must authenticate it and
address any consistency delay or payment occurring between final verification
and actual external sending. The tests demonstrate local transactional
authorization and fail-closed behavior, not an absolute no-post-payment
delivery guarantee or exactly-once external transport.

I would especially value feedback on two operational decisions:

- Should partial payments trigger a revised-balance reminder after fresh
  review, or remain on hold by default?
- Should reminder cadence be based on the invoice due date, the last
  confirmed delivery, or a combination of both?

The current prototype has a conservative partial-payment hold and an
illustrative due-relative cadence. Both are open to refinement before
production integration.

**Review status:** ready for technical feedback; not enrolled in any
live payment or messaging system and not released as a commercial update.

---

**Stay connected:** [Subscribe to the free XTOV Engineering Newsletter](https://xtov-engineering.kit.com/newsletter) for technical case studies, AI automation insights, engineering resources, and product updates.

[Back to showcase](../README.md) · [Validation evidence](../evidence/README.md)
