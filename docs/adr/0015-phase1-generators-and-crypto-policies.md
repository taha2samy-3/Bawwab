# ADR-0015: On EL, integrate with crypto-policies instead of writing raw openssl.cnf

- **Status:** Proposed · **Date:** 2026-12-02

## Context
On RHEL/Alma, `/etc/pki/tls/openssl.cnf` includes crypto-policies output, and `update-crypto-policies` regenerates OpenSSL, GnuTLS, NSS, Java and OpenSSH backends. Writing our own `openssl.cnf` there would fight that tool and get overwritten. EL10 supports custom policies and subpolicy modules (`.pmod`, e.g. the shipped `NO-PQ`, `TEST-PQ`).

## Decision
- On EL: `bawwabctl` emits a custom policy / subpolicy module (`BAWWAB.pmod`) for the TLS layer, plus a separate include file for provider activation, and applies via `update-crypto-policies --set DEFAULT:BAWWAB` (or a custom base policy).
- On non-EL: emit an `openssl.cnf` include fragment, `java.security` and `sshd_config.d` drop-ins directly.

## Consequences
- We get Java/GnuTLS/NSS/OpenSSH coverage on EL for free and stay compatible with OS tooling.
- Need to verify that provider activation can live alongside crypto-policies' includes without conflict (PoC task).

## Alternatives considered
- Always generate raw `openssl.cnf` — conflicts on EL, duplicates Red Hat's work.
