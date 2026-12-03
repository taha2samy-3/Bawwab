# ADR-0005: Wrap only provctx-taking and decision functions; keep inner keydata

- **Status:** Accepted, T0 refined by ADR-0016 · **Date:** 2026-12-02

## Context
The original plan wrapped every dispatch table and introduced a wrapper key struct around keydata. That multiplies code, overhead and the chance of diverging from upstream semantics (`EVP_PKEY_eq`, `X509_verify`, `SSL_CTX_check_private_key`). Key observation: libcrypto passes back to the provider whatever object the provider returned from `newctx`/`gen`/`import`.

## Decision
Three tiers (see `architecture/provider.md` §5):
- **T0** (digest, cipher, MAC, KDF, RAND): wrap only functions taking our `provctx`; return the inner algctx; all algctx functions are the inner pointers.
- **T1** (signature, asym cipher, keyexch, KEM, PBKDF2, HMAC): small `WrapCtx`; check at point of use using the inner context's *effective* params (`get_ctx_params`), cached per ctx.
- **T2** (keymgmt): wrap gen context only; keydata stays the inner object; key size read via inner keymgmt `get_params`.
Per-algorithm dispatch uses const-generic `extern "C"` trampolines indexed by slot.

## Consequences
- Zero hot-path overhead for T0; far less code; upstream key semantics preserved.
- Depends on every needed param being gettable from inner ctxs (R7) and keydata round-trips working (R2).
- `MAX_SLOTS` build constant per operation (R5).

## Alternatives considered
- **Wrap everything + wrapper key** (original plan) — more code, more divergence, more overhead.
- **Parse `OSSL_PARAM`s in `set_ctx_params` ourselves** — duplicates OpenSSL defaults logic; misses defaults never explicitly set.
