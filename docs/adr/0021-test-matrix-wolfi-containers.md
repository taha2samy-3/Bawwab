# ADR-0021: Test matrix in Chainguard Wolfi containers; OpenSSL 4.x as experimental tier

- **Status:** Accepted · **Date:** 2026-12-02
- **Amends:** ADR-0012 (targets)

## Context
Tests must run on more than the developer's EL10 host, reproducibly and with current OpenSSL lines. Chainguard Wolfi publishes `openssl-3.6` and `openssl-4.0` (default `openssl` = 4.0.4) and a recent Rust; it publishes **no public FIPS provider package**.

## Decision
- `tests/containers/wolfi/Containerfile` (base `cgr.dev/chainguard/wolfi-base`, build-arg `OPENSSL=openssl-3.6|openssl-4.0`) + `tests/containers/run.sh` run the same `tests/poc/gate0.sh` suite. Source is bind-mounted read-only; `target/` and the cargo cache live in a named volume per OpenSSL line.
- Matrix:

| Where | OpenSSL | Backends tested |
|---|---|---|
| EL10 host (tier 1) | 3.5.x | `default`, `fips` |
| Wolfi container | 3.6.x | `default` |
| Wolfi container (experimental) | 4.0.x | `default` |

- The provider accepts a runtime libcrypto only if its **major** equals the major of the headers it was compiled against, and that major is 3 or 4.
- `fips` backend stays host-tested until a FIPS-capable image is available (Chainguard commercial FIPS images, or an EL-based container).

## Consequences
- OpenSSL 3.6 testing immediately found a real gap (ADR-0022) that EL10 alone would have hidden.
- 4.x is built and tested but not supported for customers until promoted by a later ADR.

## Alternatives considered
- Only the host — misses newer OpenSSL behaviour. Distroless/Alpine — older OpenSSL lines; Wolfi tracks upstream closest.
