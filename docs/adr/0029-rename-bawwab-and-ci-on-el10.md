# ADR-0029: Rename to Bawwab; CI build jobs on EL10

- **Status:** Accepted
- **Date:** 2026-12-03
- **Deciders:** project owner

## Context
The working name `cpol` was generic and unbranded. The project is moving to its own GitHub
repository, and later to an org with one repo per regulatory profile. Two names were checked:
- `Haris` (حارس) collides with HAARIS, a UAE cybersecurity product (CyberGate Defense) in
  the same market.
- `Bawwab` (بوّاب, gatekeeper) had no collision in a web search. The crate names are free on
  crates.io. The GitHub org `bawwab` is taken; `bawwab-dev` is free.

No formal trademark search has been done yet.

The first push to GitHub also failed CI for two reasons unrelated to the rename:
- `ubuntu-24.04` ships OpenSSL 3.0 headers, which lack `OSSL_CAPABILITY_TLS_SIGALG_*`
  (OpenSSL 3.4 and later).
- `docker build` looks for `Dockerfile`, but our files are named `Containerfile`.

## Decision
1. **Name.** Everything is renamed to Bawwab: crates, binaries, the provider name and
   property, environment variables, paths, metrics and docs. Nothing has been deployed, so
   there is no compatibility shim.

   | Old | New |
   |---|---|
   | `cpol-provider`, `cpol-format`, `cpol-ossl-sys` | `bawwab-provider`, `bawwab-format`, `bawwab-ossl-sys` |
   | `cpolc` | `bawwabctl` |
   | `cpol-auditd` | `bawwab-auditd` |
   | provider `cpol` / `cpol-inner` (`?provider=cpol`) | `bawwab` / `bawwab-inner` (`?provider=bawwab`) |
   | `CPOL_*` / `CPOLC_*` env | `BAWWAB_*` / `BAWWABCTL_*` |
   | `/etc/crypto-policy/` | `/etc/bawwab/` |
   | `/run/cpol/`, EL drop-in `cpol.conf`, `CPOL.pmod` | `/run/bawwab/`, `bawwab.conf`, `BAWWAB.pmod` |
   | `cpol_*` Prometheus metrics | `bawwab_*` |
   | `policy.bin` magic `CPOL` | `BWAB` (format v2 layout unchanged) |

2. **CI.** `lint-unit` and `release-artifact` run in `almalinux:10`, which has OpenSSL 3.5.
   That is the oldest supported version (ADR-0012), so the build catches any API newer than
   our floor. The OpenSSL 3.6 and 4.0 runtimes stay covered by the Wolfi `containers` jobs.
   `tests/containers/run.sh` passes `-f Containerfile` so it works with docker as well as
   podman. `BAWWAB_TRUST_ANCHORS` is set at runtime from `$GITHUB_WORKSPACE`, because
   `${{ github.workspace }}` gives the host path, not the path inside the container.

## Consequences
- Old `policy.bin` files (magic `CPOL`) are rejected with "bad magic", and must be rebuilt
  with `bawwabctl`.
- Results after the rename are identical to those before it:
  - Host: Gate 0 37, each profile 50 + 1 SKIP, auditd 11.
  - Wolfi 3.6 and 4.0: unchanged.
  - EL10: fips 34, pkcs11 14 + 2 GAP, memcheck 11, apply 27.
  - Unit tests: 16 + 4 + 10 + 1.
  - The CI build jobs were reproduced in a clean `almalinux:10`.
- Historical text in earlier ADRs was rewritten with the new names, and this ADR records the
  mapping. Upstream issue openssl-projects/pkcs11-provider#845 never mentioned the old name.

## Alternatives considered
- **Haris:** loses because of the HAARIS collision in the same market.
- **Raqib, Muhtasib:** good meanings, but noisier search results (Raqib) or harder to
  pronounce, with a religious-policing connotation (Muhtasib).
- **Keep `cpol`:** generic, and a weak identity for a product.
- **Build on Wolfi in CI:** would build against 3.6 headers, above our 3.5 floor.
