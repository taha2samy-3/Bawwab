# ADR-0022: `null` as the fail-closed guard; bawwab exports encoders/decoders/store

- **Status:** Accepted (Wolfi OpenSSL 3.6 finding) · **Date:** 2026-12-02
- **Amends:** ADR-0009 amendment, provider.md §1–2

## Context
Fail-closed relies on *some* activated provider so libcrypto doesn't auto-load `default` (ADR-0009 amendment). We used `base`, which also provides encoders/decoders. On OpenSSL **3.6** `base` additionally exports **MD5, SHA-1** (and SEED-SRC); on 3.5 only SEED-SRC. With `base` active in the parent context, `openssl dgst -md5` succeeded despite the policy denying it.

## Decision
- **`default` backend:** parent activates `bawwab` + OpenSSL's built-in **`null`** provider (exports nothing; pure guard). `bawwab` exports ENCODER, DECODER and STORE from the inner `default` backend (valid under provctx aliasing, ADR-0016).
- **`fips` backend:** fips.so has no encoders, so the parent still activates `base` for now. Safe on OpenSSL 3.5 (EL10 tier 1); **not** safe on ≥ 3.6 → risk R15. Fix: load `base` into the inner context and export its encoders/decoders/store through provctx-swapping trampolines; then `null` everywhere.
- `bawwabctl` generates the guard section; `bawwabctl apply` will refuse a config without a guard.

## Consequences
- Wolfi 3.6 / 4.0 and EL10 3.5: Gate 0 passes 22/22 incl. PEM decode and TLS 1.3.
- Policy now also governs which encoders/decoders exist (registry class to be added; currently allowed as a class).

## Alternatives considered
- Keep `base` and deny MD5 elsewhere — impossible: we don't control another provider's tables.
- No guard — provider failure would silently fall back to `default` (fail-open).
