# ADR-0025: Policy signing — ECDSA P-384, signed with the `openssl` CLI, verified by the backend

- **Status:** Accepted · **Date:** 2026-12-02
- **Implements:** ADR-0007 (signature algorithm), ADR-0003 (signed policy)

## Decision
- **Algorithm:** ECDSA P-384 with SHA-384 over the payload bytes `[0, PAYLOAD_LEN)`
  (trailer `sig_alg = 1`, DER signature). Accepted by both FIPS and default backends.
- **Signing (`bawwabctl build --sign-key <key>`):** `bawwabctl` links no crypto library; it runs
  `openssl dgst -sha384 -sign` with `OPENSSL_CONF=/dev/null` (so a host that already
  loads bawwab cannot influence its own policy signing). The key argument is whatever the
  CLI accepts — a PEM file today, a `pkcs11:` URI with the pkcs11 provider for an HSM.
  Every signature is self-verified before the file is written; non-P-384 keys are refused.
- **Trust anchors:** 1–4 uncompressed P-384 points compiled into the provider from
  `BAWWAB_TRUST_ANCHORS=<file>` (hex, produced by `bawwabctl anchor`). No anchors ⇒ every
  signed policy fails closed. Rotation = ship a provider with old + new anchor, re-sign,
  then drop the old one.
- **Verification:** inside the provider's *inner* libctx, i.e. by the backend itself
  (`fips.so` with the fips backend). The key is built with `EVP_PKEY_fromdata` from the
  raw point (keymgmt only — `fips.so` has no decoders). Errors from non-matching anchors
  are popped so the application's error queue stays clean.
- **Release vs dev:** release builds accept only `sig_alg = 1`. Dev builds (ADR-0018) also
  accept unsigned policies. `tests/keys/TEST-ONLY-*` exist for tests; a shipped `.so` must
  not embed that anchor (CI check to add with packaging).

## Consequences
- Gate 0 runs a release-like build (`--features test-policy-path` only): signed policy
  accepted; unsigned, wrong-key and tampered policies all fail closed — on `default` and
  `fips` backends.

## Alternatives considered
- Ed25519: not FIPS-approved in every module we target. ML-DSA-65: kept as `sig_alg = 3`
  for later (PQC), needs OpenSSL ≥ 3.5 on every target.
- Linking a Rust crypto crate in `bawwabctl`: a second crypto implementation to certify; HSM
  support would need its own PKCS#11 code.
