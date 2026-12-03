# ADR-0007: Sign `policy.bin` with ECDSA P-384/SHA-384, verified by the inner backend

- **Status:** Proposed · **Date:** 2026-12-02

## Context
Ed25519 is not in `fips.so` before OpenSSL 3.4/3.5, and Tier-2 targets run 3.0. Adding our own verifier (e.g. `ed25519-dalek`) means non-validated crypto code inside every process.

## Decision
`sig_alg = ECDSA-P384-SHA384` (DER). The provider verifies via the inner backend with a public key embedded at build time (`keys/policy-verify.pub.der`). Signing happens offline / via HSM (PKCS#11) in `bawwabctl sign`. The trailer is variable-length so ML-DSA-65 can be added later (`sig_alg = 3`).

## Consequences
- Works on 3.0 FIPS and 3.5; no extra crypto library.
- Key rotation requires a new provider build (public key is embedded) — acceptable; document a rotation runbook. (Optional later: embed two keys: current + next.)

## Alternatives considered
- Ed25519 via backend — fails on 3.0 FIPS. Via `ed25519-dalek` — extra crypto surface.
- RSA-PSS-3072 — larger signatures and keys, no advantage.
- HMAC — symmetric key would have to be on every host.
