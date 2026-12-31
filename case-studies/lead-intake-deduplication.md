# Lead intake: event replay is not company deduplication

[Back to showcase](../README.md) · [Validation evidence](../evidence/README.md)

**Reference design:** v0.1.1 correction; synthetic SQLite target.

## Problem

Two lead submissions can arrive with different webhook event IDs but represent
the same company. Recording event IDs prevents exact replay; it does not
enforce one record per company. Concurrent workers can both see a missing
company and attempt creation.

## Design

1. Validate the fixture event, consent, tenant and actor.
2. Resolve a verified organization identity from an authoritative registry.
   The fixture uses a normalized ASCII domain scoped to the tenant; a name or
   contact email alone is not proof. Hold ambiguity or conflicting identity.
3. Independently record event identity and normalized payload fingerprint.
   Return the recorded outcome on an exact replay; hold conflicting re-use.
4. Require an authorized reviewer bound to the event, tenant, company and
   proposed immutable payload.
5. Enforce a unique tenant/company key in the synthetic target and atomically
   insert or select the company and persist the event receipt in one transaction.
6. Reconcile unknown effects before any bounded authorized retry.

**Invariant:** distinct events for a verified company may have distinct
receipts but must not create a second company record.

## Offline evidence

| Case | Observed local behavior |
|---|---|
| Same event twice | Recorded outcome; no second effect |
| Distinct events for one verified company | One company; separate receipts |
| Eight concurrent submissions | One company; eight event receipts |
| Different verified identities or tenant | Isolated records |
| Unknown identity or changed approval | Hold; no unauthorized write |
| Local transaction rollback | No committed company or event receipt; guarded retry |

The internal reference package passed 21 automated tests. A smaller
[public lab](../examples/acceptance_smoke.py) independently demonstrates event
receipts, atomic unique reservations, concurrent requests and fixture identity
guards. The lab is not the full reference implementation.

## Integration boundary

A real CRM must provide reliable identity provenance, uniqueness or a
conditional upsert, authenticated authorization and reconciliation semantics.
Local SQLite atomicity cannot establish external CRM uniqueness or recover an
unknown provider write on its own. The marketplace package is distributed
through its commercial listing; this page documents the design, not the
downloadable paid package or its current review status.
