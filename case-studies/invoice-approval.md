# Invoice approval: prevent duplicate payment reservations

[Back to showcase](../README.md) · [Validation evidence](../evidence/README.md)

**Reference design:** internal prototype v0.1.0-dev.1; synthetic accounts payable.

## Problem

A supplier invoice may arrive via multiple delivery events, be amended after
approval, or already be paid by the time an automation tries to release it.
A job ID or generic approval checkbox alone cannot prevent duplicate payments.

## Design

Verified supplier invoice identity → immutable proposal digest → distinct
requester and reviewer → fresh payment-status verification → atomic local
reservation and event receipt → simulated operator reconciliation.

The fixture scopes the invoice number to a tenant and verified supplier,
and binds approval to source revision, status, amount, outstanding balance,
currency and verified destination token. A denial of the current version
vetoes release; the approval expires. Fresh authoritative state must remain
open and fully outstanding. Already paid, partially paid, disputed, void,
unknown, conflicting or stale records block release.

The local transaction enforces a unique reservation per supplier invoice
and an independent event ledger. Uncertain or confirmed outcomes block new
reservations; proven non-effect is held for manual review in this conservative
fixture rather than automatically retrying payment.

**Invariant:** a new simulated reservation is allowed only for a verified
current invoice, with a live exact-version approval from a distinct reviewer,
no denial, and no existing reservation.

## Offline evidence

| Case | Observed local behavior |
|---|---|
| Approved current invoice | One local reservation |
| Eight concurrent distinct release requests | One reservation; eight receipts |
| Invoice paid after approval | No reservation |
| Amount or revision changed | New approval required |
| Denial, expiry, wrong target or unauthorized actor | Block |
| Conflicting source data | Hold |
| Transaction failure before commit | Local rollback |
| Simulated ambiguous outcome | No new reservation |

The internal reference passed 36 automated tests. The
[public lab](../examples/acceptance_smoke.py) shows a smaller test of approval
identity, separation of duties, fresh state and local uniqueness.

## Integration boundary

A reservation is a simulated local record, **not a payment instruction**.
No bank accounts, payment credentials, APIs or real financial records are
used. This reference excludes split payments, refunds, credit notes, multi-level
approval policies and currency conversion. A live ERP/payment integration
must verify supplier identity and destination, approval policy, authoritative
state freshness, provider idempotency, reconciliation evidence, audit retention
and cross-system race behavior. Local atomicity is not external exactly-once.
