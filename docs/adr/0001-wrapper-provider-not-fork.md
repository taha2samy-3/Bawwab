# ADR-0001: Wrapper provider on stock OpenSSL, never fork or patch OpenSSL

- **Status:** Proposed · **Date:** 2026-12-02

## Context
We need algorithm/parameter policy on direct `libcrypto` calls. Patching OpenSSL would make this easy but invalidates the FIPS 140-3 certificate of `fips.so` and forces us to rebase every CVE fix ourselves.

## Decision
Implement enforcement as an OpenSSL 3 provider loaded through `openssl.cnf`, delegating all cryptography to the unmodified distro `fips.so` or built-in `default` provider. We ship no OpenSSL code.

## Consequences
- Distro security updates apply automatically; FIPS boundary untouched.
- We are limited to what the provider API can see (no TLS protocol state; bypassable by apps that load `default` explicitly — see threat model).
- We must track provider-API changes across OpenSSL minors (R11).

## Alternatives considered
- **Fork/patch OpenSSL** — loses FIPS cert, perpetual rebase cost.
- **LD_PRELOAD interposer on EVP_*** — fragile, misses internal calls, breaks setuid/static binaries, worse audit story.
