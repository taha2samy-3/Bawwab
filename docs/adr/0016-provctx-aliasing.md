# ADR-0016: Provctx aliasing — our provctx is the backend's provctx

- **Status:** Accepted (Phase 0 evidence) · **Date:** 2026-12-02
- **Refines:** ADR-0005 (T0 tier)

## Context
ADR-0005 planned to wrap every function that receives our `provctx` (`newctx`, `gettable_*`, …) because backend functions must receive the *backend's* provctx. That needs per-algorithm trampolines for almost every algorithm.

## Decision
`OSSL_provider_init` returns the inner backend's provctx (`OSSL_PROVIDER_get0_provider_ctx(inner_prov)`) as **our** provctx. libcrypto then passes the right provctx to backend functions automatically, so algorithms we don't inspect are exported with the backend's **own dispatch table, unmodified**. Our provider-level functions (`query_operation`, `get_capabilities`, `teardown`) find their state through a fixed lock-free registry keyed by that pointer (`state.rs`, max 16 loads per process).

## Consequences
- T0 needs no wrapping at all; trampolines only exist where policy needs a decision (keymgmt gen today; signature/audit-mode `newctx` later).
- `OSSL_PROVIDER_get0_provider_ctx(bawwab)` called by an *application* returns the backend's ctx — harmless; no known app depends on it.
- Verified in Gate 0: digest/cipher/RAND/KEM/TLS 1.3 work unchanged on both backends.

## Alternatives considered
- Own provctx + wrap all provctx-taking functions (ADR-0005 original) — far more code and trampolines for the same behaviour.
