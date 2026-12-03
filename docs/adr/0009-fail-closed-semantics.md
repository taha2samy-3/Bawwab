# ADR-0009: Fail-closed semantics

- **Status:** Accepted with amendment (Phase 0 evidence) · **Date:** 2026-12-02

## Context
If the provider fails to initialise and OpenSSL silently continues, libcrypto auto-loads `default` → the host runs with **no** policy and nobody notices.

## Decision
- Generated config sets `config_diagnostics = 1`, so a provider init failure fails OpenSSL initialisation.
- Provider init returns failure on: missing/unreadable policy, bad ownership/mode, bad signature, expired (`not_after`), backend mismatch, unsupported format version, OpenSSL version below `min_openssl_minor`.
- Break-glass is a *signed* all-audit policy, not "remove the file" (threat-model §5).

## Consequences
- A broken deploy is loud (services fail to start) instead of silently non-compliant — hence smoke tests and staged rollout are mandatory.
- `bawwabctl apply` must never leave config and policy inconsistent (ordered atomic renames).

## Alternatives considered
- Fail open with alert — rejected as default; may be offered per-profile later only with explicit regulator sign-off.

## Amendment (2026-12-02, Gate 0 evidence on OpenSSL 3.5.8)
`config_diagnostics = 1` does **not** make OpenSSL initialisation fail when our provider's
init returns 0 — the process starts with only `base` active. Fail-closed is still achieved,
by a different mechanism:
- a guard provider is always activated (`base` then, `null` since ADR-0022), so libcrypto does **not** auto-load `default`;
- with `bawwab` absent, no digest/cipher/keymgmt/RAND is available, so every crypto operation
  fails with "unsupported" (verified for corrupted, missing, world-writable and
  backend-mismatched policies).

Consequences: activating the guard provider is a **security requirement**, not a convenience
(`bawwabctl` must always emit it; `bawwabctl apply` must verify it). Tests assert that crypto
operations fail, not that process start-up fails. `config_diagnostics = 1` stays (it still
surfaces other config errors).
