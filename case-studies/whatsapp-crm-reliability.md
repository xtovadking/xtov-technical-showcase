# WhatsApp and CRM automation: reliable human handoff

[Back to showcase](../README.md) · [Validation evidence](../evidence/README.md)

**Reference design:** internal prototype v0.2.0-dev.1; synthetic conversations.

## Problem

A reminder sequence may receive the same webhook twice, continue after a
human has taken over, or send text different from an approved version.
An ambiguous provider response may conceal an already accepted message.

## Design

Separate message lifecycle (awaiting approval, approved, reserved,
sent, uncertain) from conversation control (active, human takeover).
The local transaction checks conversation scope, stable occurrence identity,
exact outgoing payload digest, current review epoch and attempt budget.
Human takeover blocks new reservations; explicit handback and renewed
approval are required. Previously reserved or uncertain effects remain
recorded rather than being erased.

Identical replays are logged without duplicating the intended effect.
Different event IDs for the same logical send cannot create a second
reservation while the prior effect is confirmed or unresolved. A timeout is
not evidence of non-delivery; a bounded retry requires definitive simulated
non-effect evidence, fresh review, and a new guarded reservation.

**Invariant:** a new local send reservation requires active automation and
an authorized review of the precise current payload, with no unresolved
or confirmed effect for the logical occurrence.

## Offline evidence

| Case | Observed local behavior |
|---|---|
| Repeated webhook or same logical occurrence | No new reservation |
| Human takes over | New automated reservations blocked |
| Stale approval or changed text | Send blocked pending fresh review |
| Concurrent requests | One local reservation |
| Provider outcome uncertain | Held until reconciliation |
| Process restart | State persists in the same local database |

17 internal tests passed and all 36 expected decisions in four synthetic
traces matched. These counts overlap; the trace results are not independent
extra tests. The [public lab](../examples/acceptance_smoke.py) demonstrates
selected guards using synthetic payloads and local reservations.

## Integration boundary

No WhatsApp, CRM or other provider was contacted; the example does not
include customer records or private collaborator material. A production
implementation needs verified actor identity, scoped conversation control,
provider idempotency and reconciliation, fencing between reservations and
external submissions, and a digest covering all final provider parameters.
Human takeover cannot recall a message already in flight, and a local
reservation does not guarantee exactly-once external delivery.
