# ADR-0026: Operation-time checks with a ctx side table (T1, EC, PBKDF2, HMAC, audit use)

- **Status:** Accepted · **Date:** 2026-12-02
- **Relates to:** ADR-0005 (pass-through dispatch), ADR-0016 (provctx aliasing), provider.md §5

## Context
Parameter rules (RSA key size / padding / digest at sign & verify, EC curves, PBKDF2
iterations / salt / digest, HMAC digest strength / key length, RSA encryption padding)
need facts that only exist at run time, spread over several calls (`init` gets the key,
`set_ctx_params` may change padding later, `sign` does the work). Wrapping every backend
ctx in our own struct would mean re-implementing ~20 functions per operation.

## Decision
- **Backend ctx objects stay the backend's.** Only these functions are replaced:
  `newctx` (per-slot const-generic trampoline: it has no ctx yet), `freectx`, `dupctx`,
  the `*_init` functions (record key facts via the backend keymgmt's `get_params`), the
  parameter setters we must observe (KDF/MAC `set_ctx_params`, KDF `reset`), and the
  operation itself (`sign`, `verify`, `digest_sign[_final]`, `digest_verify[_final]`,
  `verify_recover`, `sign/verify_message_final`, keyexch `derive`, KDF `derive`,
  MAC `final`, asym `encrypt/decrypt`). Everything else keeps the backend pointer.
- **Side table** `ctx pointer → {slot, provctx, key bits | curve, digest, PBKDF2 / HMAC
  facts}`; created in `newctx`, copied in `dupctx`, removed in `freectx`. An operation on
  an unknown ctx fails closed.
- **Decide at the operation**, reading padding and digest from the backend's
  `get_ctx_params` at that moment, so later `set_ctx_params` cannot bypass the rule.
- **What is wrapped:** every `RSA`/`RSA-<md>` and `ECDSA`/`ECDSA-<md>` signature, `ECDH`,
  `PBKDF2`, `HMAC`, RSA asym cipher, and — for table mode `audit` — the `newctx` of any
  algorithm (event `audit_use`). EC/RSA/RSA-PSS key generation stays in `keymgmt.rs`
  (EC now checks `ec.keygen.curves`, including curves from a template key).
- Opaque-key entry points we cannot inspect (`*_DERIVE_SKEY`, `MAC_INIT_SKEY`, OpenSSL
  ≥ 3.5) are **removed** from wrapped tables → those paths fail rather than bypass.
- TLS: `get_capabilities` filters `TLS-GROUP` and `TLS-SIGALG` entries against
  `tls.groups` / `tls.signature_algorithms` (IANA names) when `tls.mode` is enforce.

## Consequences
- Per-operation cost: one mutex-protected hash lookup on the wrapped functions only
  (digests/ciphers in allow mode are untouched).
- Limitation R17: primitives the backend uses *internally* (inner libctx) are not seen.
