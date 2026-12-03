# ADR-0004: Inner library context via `OSSL_LIB_CTX_new_from_dispatch`

- **Status:** Proposed · **Date:** 2026-12-02

## Context
The provider needs a backend to delegate to without libcrypto routing back into us. Options: `OSSL_LIB_CTX_new()` (fully detached: no core upcalls), `OSSL_LIB_CTX_new_child()` (mirrors the parent's providers — including us → recursion), `OSSL_LIB_CTX_new_from_dispatch()` (independent context wired to the core upcalls, no mirroring).

## Decision
Create the inner context with `OSSL_LIB_CTX_new_from_dispatch(handle, in)` and explicitly `OSSL_PROVIDER_load` the backend into it. `default`/`fips` are **not** activated in the parent context.

## Consequences
- No recursion; backend fully under our control.
- We must obtain inner algorithms via `OSSL_PROVIDER_query_operation` and the inner provctx via `OSSL_PROVIDER_get0_provider_ctx`.
- Loading `fips.so` here (with its config/integrity check) is unproven → risk R1, Gate 0.

## Alternatives considered
- `new_child` + property queries to avoid ourselves — fragile; one missed query recurses.
- `new()` — breaks core-BIO and error upcalls.
