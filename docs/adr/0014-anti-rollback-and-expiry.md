# ADR-0014: Anti-rollback with epoch + expiry

- **Status:** Proposed · **Date:** 2026-12-02

## Context
The plan had an `epoch` for rollback protection but no place to remember the last-seen epoch: each process starts fresh, and any on-disk "highest epoch" file can be rolled back by root too.

## Decision
- `epoch` (monotonic) is enforced by `bawwabctl apply`, which refuses lower epochs than the installed one (except `rollback` to the immediately previous bundle, which is logged).
- Every policy has `not_before`/`not_after`; the provider fails closed outside the window. Expiry bounds how long an old, looser policy can be replayed.
- `bawwab-auditd` reports the running `(profile_id, epoch)` per process so a fleet view detects stragglers.

## Consequences
- Policies must be re-signed before expiry → a scheduled CI job; expiry alerts in auditd.
- Root can still roll back within the validity window — consistent with the threat model (root out of scope).

## Alternatives considered
- TPM monotonic counters — strong but heavy and not universally available; revisit for high-assurance customers.
