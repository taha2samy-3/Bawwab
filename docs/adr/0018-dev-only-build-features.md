# ADR-0018: Development-only provider features (unsigned policies, policy path override)

- **Status:** Accepted · **Date:** 2026-12-02

## Context
Phase 0 must exercise the full load path before signing exists (Phase 1), and tests must point the provider at temporary policy files owned by a non-root user.

## Decision
Cargo features on `bawwab-provider`, bundled as `dev`:
- `dev-unsigned-policy` — accept trailer `sig_alg = 0 (None)`.
- `test-policy-path` — honour `BAWWAB_TEST_POLICY_PATH` and accept files owned by the euid.
- `debug-audit-stderr` — print audit events to stderr.
Release builds have none of them: unsigned policies are rejected (`SigAlgNotAccepted`), the path is the constant `/etc/bawwab/policy.bin`, files must be root-owned.

## Consequences
- Packaging CI must build without features and assert the shipped `.so` contains no `BAWWAB_TEST_POLICY_PATH` string (Phase 3 task).
- `bawwabctl dev-policy` writes unsigned policies and says so.

## Alternatives considered
- A dev signing key checked into the repo — normalises committing private keys; rejected.
