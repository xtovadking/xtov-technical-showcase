# XTOV: payment-aware overdue invoice reminders

**Technical review brief | v0.3.0-dev.1 (public brief; private prototype)**

**Xto Vadking • XTOV Engineering**

## The problem

Inspired by Ryan Allis's freelancer invoice-reminder scenario: an invoice
is scheduled for follow-up, but the client pays before the reminder is sent.
A workflow relying only on its scheduled job or last payment webhook may
still chase a client who already paid. Partial payments also deserve a
different tone from an unaddressed balance; disputes require human judgment.

The design makes the latest authoritative invoice record a mandatory
dispatch precondition. No approval or queued reminder can override it.

## The refined blueprint

1. Obtain an authoritative invoice snapshot: payment status, cumulative
   verified payment, remaining balance, due date, revision and observation time.
2. Use a due-relative cadence: three days before due, due day, +7, +14 and +30
   days. Each slot is a 24-hour interval from its due-relative instant. Missed
   slots are skipped rather than replayed. Open invoices enter human review
   after the final window when next processed.
3. For verified partial payments, acknowledge the amount paid and request
   only the balance in a friendly tone. Do not repeat a completed or
   unresolved occurrence or reset the calendar. Require a new exact approval
   when the invoice revision or message changes.
4. Persist human handover when a dispute or due-date revision is observed.
   Hold automation rather than automatically reopening it. Unknown, missing,
   stale or inconsistent billing state also blocks dispatch.
5. Immediately before locally authorizing every send, reconcile a full fresh
   source snapshot. Paid or void invoices are suppressed. Verify exact
   approval, the active cadence window, prior unresolved effects and retry budget.
6. Persist the send reservation and idempotency record atomically. Duplicate
   jobs or concurrent events cannot create a second active or successful
   reservation for the same logical occurrence. If delivery is uncertain,
   require definitive non-delivery evidence, fresh approval and another
   payment-status check before a bounded retry.

**Core invariant:** a new simulated send requires eligible, authoritatively
verified unpaid or partial USD status with positive balance, an active
cadence slot, current exact approval, no human handover, and no conflicting
unresolved or successful effect.

## Supervised small-business pilot refinement

Community feedback from Aleksandr Krykun in the [AI Lounge pilot discussion](https://ai.lounge.ai/p/looking-for-one-small-business-free-supervised-invoice-jan-1-2027#c-b753424b-3332-4f88-9268-b1ed8a7b2ef4) informed the following extensions: initial days overdue, the business's baseline weekly follow-up effort, explicit customer-level do-not-remind exclusions, and caution when interpreting payment outcomes. Thanks to Aleksandr and Ryan Allis for helping shape the requirements.

The private pilot profile adds three controls to the existing invoice safeguards:

- **Baseline:** one immutable, business-approved cohort of one to ten eligible overdue invoices, with business-local calendar age, verified outstanding balance, prior follow-up, and a seven-day workload baseline. Required baseline or cohort evidence missing means no simulated reminder authorization.
- **Exclusion policy:** an explicit business-owned customer policy applies across all of that customer's invoices within its tenant. Recheck at review and at the final dispatch gate alongside payment verification. Excluded, unknown, stale or conflicting policy blocks dispatch. Changes invalidate pending approvals; a newer explicit owner release requires fresh approval and never replays expired slots. Local simulated reservations committed before an exclusion change are held for reconciliation rather than assumed recallable.
- **Evidence:** record effort by category with measured and estimated inputs kept separate. Capture reviewer time, exception effort and optional tone feedback. Report payment status descriptively; a small uncontrolled pilot cannot establish that automation caused faster payment or financial savings.

**Pilot invariant:** all inherited eligibility, exact approval, billing freshness and duplicate/recovery controls still apply. A new local reservation also requires a recorded cohort baseline and current authoritative customer policy permitting the reminder.

## Recorded local acceptance evidence

The offline reference validator was executed with Python 3.12.16 and
SQLite 3.55.0 on January 2, 2027. All **76 automated tests passed**
(48 inherited regression tests and 28 added pilot-profile tests). Both
blueprint structural checks passed. Across 20 authored synthetic traces,
all **184 expected event decisions matched** (106 legacy and 78 pilot).
The packaged private prototype was extracted into a fresh directory and
the checks rerun successfully. The suite includes trace replay, persistence
and concurrency checks; counts are complementary, not additive.
See the [actual test log](../evidence/overdue-reminders-v0.3.0-dev.1-tests.txt)
and [evidence index](../evidence/README.md). The earlier 33- and 48-test
versions are preserved historically. The complete private implementation
and trace fixtures are not published here.

| Scenario | Actual validated behavior |
|---|---|
| Client pays after scheduling or only on final read | New dispatch blocked |
| Partial payment or subsequent balance change | Friendly acknowledgment, only remaining amount; fresh approval |
| Repeat occurrence after partial payment | No second reservation |
| Dispute detected at final read | Persistent human handover; no automated resume |
| Due-relative windows and missed slots | Exact boundary checks; no catch-up |
| Open invoice after final window or changed due date | Human handover required |
| Duplicate or concurrent dispatch | At most one active or confirmed local reservation per occurrence |
| Missing, stale or conflicting billing state | Block; reconcile and review |
| Altered approved message | Block |
| Unknown prior delivery | No blind retry or later-stage dispatch |
| Proven non-effect while still eligible | Bounded retry after new approval and final read |
| Missing baseline or out-of-cohort invoice | Pilot authorization blocked |
| Customer excluded across several invoices | Reminders suppressed under the shared customer policy |
| Exclusion added after approval | Approval invalidated; new dispatch blocked |
| Missing, stale, unknown or conflicting exclusion read | Hold for verification or reconciliation |
| Exclusion released explicitly | Fresh review and approval; no catch-up sends |
| Exclusion during local reservation or retry | No new reservation after recorded exclusion; earlier reserved effect may be uncertain |
| Initial age and weekly effort | Immutable baseline; measured and estimated effort remain distinct |
| Payment observed during pilot | Paid invoice suppressed; no causal payment attribution |

Example synthetic message for a USD 125 invoice with USD 75 paid:

> Thank you for your payment of USD 75.00 on invoice INV-001. A friendly
> reminder: only USD 50.00 remains outstanding. Please let us know if you
> need help.

## Boundaries

This is a synthetic, platform-neutral blueprint and private executable
reference validator, not a live invoice integration. It supports USD cents
in the fixture; unsupported currencies, inconsistent totals and refunds
require reconciliation. The fixture supplies the authoritative snapshot;
there is no live billing query or human notification. The handover state
is persisted locally; a production operator queue and manual resolution
workflow are still required.

Production also needs scheduling and quiet-hours rules, authenticated
adapters, durable transport and reconciliation, and a policy for
consistency delays between final verification and actual external sending.
The tests demonstrate local transactional authorization and fail-closed
behavior, not an absolute no-post-payment delivery guarantee or exactly-once
external transport.

**Review status:** refined and locally validated; technical feedback welcome.
Recruitment is open for one willing business for a free, supervised evaluation
of up to ten eligible overdue invoices. No participant has been evaluated
and no live operation is authorized by this validation. Before any real
dispatch, confirm the business's authorization and privacy terms, supported
currency, cadence, baseline, exclusion list and exact human approvals;
exercise the agreed scope in shadow mode first. The prototype does not
authenticate business roles, send reminders, notify operators or measure
real collection outcomes. No commercial package update or live payment
or messaging integration was released.

---

**Stay connected:** [Subscribe to the free XTOV Engineering Newsletter](https://xtov-engineering.kit.com/newsletter) for technical case studies, AI automation insights, engineering resources, and product updates.

[Back to showcase](../README.md) · [Validation evidence](../evidence/README.md)
