# ADR-0012: Target EL10 / OpenSSL 3.5 first

- **Status:** Proposed · **Date:** 2026-12-02

## Context
Dev hosts are AlmaLinux 10.2 with OpenSSL 3.5.8, `fips.so`, `pkcs11` provider and crypto-policies. 3.5 is an LTS with native ML-KEM/ML-DSA, the `TLS-SIGALG` capability and Ed25519 in FIPS. 3.0 (RHEL 9, Ubuntu 24.04) lacks these.

## Decision
Tier 1 = EL10 / OpenSSL 3.5. Bindings target the oldest supported headers; newer features are gated by `OpenSSL_version_num()` at runtime. Tier 2 (3.0) follows in Phase 2 with a reduced feature set (no PQC, sigalgs via `openssl.cnf` only).

## Consequences
- PQC readiness (CBE/SAMA direction) is demonstrable from day one.
- Many banks still run RHEL 8/9; Tier 2 can't slip too far.

## Alternatives considered
- 3.0 first — larger installed base, but least capable and nearing end of life.
