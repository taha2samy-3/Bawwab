# Architecture Overview

## 1. Problem

OpenSSL 3 gives us two policy levers, and neither is enough for NCA NCS / SAMA / CBE:

| Lever | Scope | Gap |
|---|---|---|
| `fipsmodule.cnf` | FIPS self-test MAC + a few NIST flags | Cannot express "RSA ≥ 3072", "PSS only", "no AES-CBC" |
| `openssl.cnf` `[system_default_sect]` (`SECLEVEL`, `MinProtocol`, `Groups`…) | **libssl only** (TLS handshakes, certs inside TLS) | Direct `libcrypto` calls (`EVP_PKEY_keygen`, `EVP_EncryptInit_ex`, `EVP_DigestInit`) are never checked; apps can override from code |
| RHEL `crypto-policies` | Generates libssl / Java / OpenSSH / GnuTLS / NSS config | Same libssl-only limit for OpenSSL; no per-operation telemetry |

We need: **one policy source**, enforced consistently on the TLS layer *and* on direct
`libcrypto` calls, with an **audit mode** that tells us what would break before we
enforce.

## 2. Solution in one picture

![System overview](../diagrams/system-overview.png)

Two planes, deliberately separated (ADR-0003):

- **Control plane (build / deploy time)** — `bawwabctl`, a Rust CLI. Reads YAML profiles from
  Git, validates them (schema + cross-layer consistency), emits:
  - `policy.bin` — flat, fixed-layout, signed (ADR-0007, ADR-0008)
  - `openssl.cnf` fragment — libssl settings + provider activation (ADR-0009)
  - `java.security`, `sshd_config.d/*.conf` — optional generators
  - on EL hosts: a `crypto-policies` subpolicy module instead of a raw `openssl.cnf` (ADR-0015)
- **Data plane (runtime)** — `libbawwab_provider.so`, a Rust `cdylib` OpenSSL 3 provider.
  At `OSSL_provider_init` it reads and verifies `policy.bin` (no parser, no YAML),
  creates a **private inner `OSSL_LIB_CTX`** (ADR-0004) that loads the real backend
  (`fips` or `default`, ADR-0006), and re-exports a **filtered** set of the backend's
  algorithms. Functions that need a policy decision are wrapped; everything else is
  passed straight through (ADR-0005).
- **Audit side-channel** — dedup'd, non-blocking datagrams to a local collector
  (ADR-0010).

## 3. Components

| Component | Crate | Kind | Runs where |
|---|---|---|---|
| Policy format | `bawwab-format` | `no_std` lib | Linked into compiler *and* provider |
| Compiler | `bawwabctl` | bin | CI / config-management host, deploy agent |
| Provider | `bawwab-provider` | `cdylib` | Inside every OpenSSL-linked process |
| OpenSSL FFI | `bawwab-ossl-sys` | lib (bindgen) | Provider only |
| Audit collector | `bawwab-auditd` | bin (systemd) | Each host |
| Test harness | `bawwab-testkit` | lib + tests | CI |

Details: [repo-layout.md](repo-layout.md).

## 4. Goals

1. One YAML policy → consistent enforcement on libssl **and** libcrypto.
2. Per-operation granularity: `keygen` / `sign` / `verify` / `encrypt` are separate rules
   (RSA-2048 *verify* of external certs must not break production).
3. Three modes per rule: `allow`, `audit` (log + pass), `enforce` (log + fail).
4. Never put a parser, network client, or thread inside host processes.
5. Never modify `fips.so` or OpenSSL itself (ADR-0001).
6. Fail closed when the policy is missing, tampered, expired, or mismatched (ADR-0009, ADR-0014).
7. Produce audit evidence: which rule, which regulator control, which process, which decision.

## 5. Non-goals (stated so nobody sells them by accident)

- **Not a sandbox against a local attacker or a malicious developer.** Any process that
  can set `OPENSSL_CONF`, load `default` explicitly, or links OpenSSL statically bypasses
  the provider. See [threat-model.md](threat-model.md).
- **No coverage for non-OpenSSL crypto**: Java JCA/JCE, Go `crypto/*`, BoringSSL (Envoy),
  Rust `ring`/`aws-lc-rs`, NSS, GnuTLS. The control plane *generates config* for some of
  these; the provider cannot see them.
- **No coverage for keys living in other providers** (e.g. the `pkcs11` provider already
  active on our EL10 hosts). Those operations never pass through us. HSM policy covers them.
- **Not a FIPS module.** We do no cryptography of our own on application data; the backend
  does. We are not in the FIPS boundary and must not claim to be.
- **No custom entropy source in v1** (ADR-0011).

## 6. Target platforms (ADR-0012)

| Tier | Platform | OpenSSL | Notes |
|---|---|---|---|
| 1 (first) | EL10 (RHEL 10 / Alma 10) | 3.5.x | Dev machine. PQC (ML-KEM / ML-DSA) native, `TLS-SIGALG` capability available, Ed25519 in FIPS |
| 2 | Ubuntu 24.04 | 3.0.x | No `TLS-SIGALG` capability, no PQC; reduced feature set |
| 2 | RHEL 9 | 3.0.x / 3.2 FIPS | Same as above + FIPS constraints |

## 7. Key decisions at a glance

| ADR | Decision |
|---|---|
| [0001](../adr/0001-wrapper-provider-not-fork.md) | Wrapper provider on stock OpenSSL; never fork/patch OpenSSL |
| [0002](../adr/0002-rust-monorepo.md) | Rust for compiler + provider in one Cargo workspace |
| [0003](../adr/0003-compiled-signed-policy.md) | YAML → compiled, signed `policy.bin`; provider has no parser |
| [0004](../adr/0004-inner-libctx-new-from-dispatch.md) | Inner context via `OSSL_LIB_CTX_new_from_dispatch` |
| [0005](../adr/0005-passthrough-dispatch-wrapping.md) | Wrap only provctx-taking + policy-decision functions; pass algctx/keydata functions through |
| [0006](../adr/0006-backend-selection.md) | Backend (`fips`/`default`) chosen in `openssl.cnf`, *asserted* by the signed policy |
| [0007](../adr/0007-policy-signature-algorithm.md) | `policy.bin` signed with ECDSA P-384/SHA-384, verified by the inner backend |
| [0008](../adr/0008-binary-format-zerocopy.md) | Fixed little-endian layout via `zerocopy`, no `packed` |
| [0009](../adr/0009-fail-closed-semantics.md) | Fail closed: `config_diagnostics = 1` + provider init refusal |
| [0010](../adr/0010-audit-telemetry-transport.md) | Dedup cache + `MSG_DONTWAIT` unix datagram; never syslog from the provider |
| [0011](../adr/0011-entropy-out-of-scope-v1.md) | No custom seed source in v1; use backend/OS seed, report it |
| [0012](../adr/0012-target-openssl-35-el10-first.md) | EL10 / OpenSSL 3.5 first |
| [0013](../adr/0013-ffi-panic-and-unsafe-policy.md) | `catch_unwind` on every FFI entry, no threads, `unsafe` confined to one crate |
| [0014](../adr/0014-anti-rollback-and-expiry.md) | Epoch + `not_after` expiry; rollback checked by deploy agent |
| [0015](../adr/0015-phase1-generators-and-crypto-policies.md) | On EL, emit crypto-policies subpolicy instead of fighting it |
