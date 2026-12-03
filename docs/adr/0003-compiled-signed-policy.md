# ADR-0003: Compiled, signed policy; no parser in the provider

- **Status:** Proposed · **Date:** 2026-12-02

## Context
Build-time-only rules need a rebuild for every regulatory change or temporary exception. A YAML parser inside the provider enlarges the attack surface of every process, and a YAML typo could stop `sshd` from starting.

## Decision
YAML in Git is the source of truth. `cpolc` validates and compiles it into a fixed-layout `policy.bin`, signs it offline, and deploys it atomically. The provider only does bounds-checked fixed-offset reads after verifying the signature. Policy path is a compile-time constant at `/etc/crypto-policy/policy.bin`, read via `open(O_NOFOLLOW|O_CLOEXEC)` + `fstat` ownership/mode checks + `read`; no `mmap`, no env override in release builds.

## Consequences
- Policy changes = new signed file + service reload, no rebuild.
- Validation happens where errors are cheap (CI), not inside `sshd`.
- We own a binary format and its versioning (ADR-0008).

## Alternatives considered
- **Rules compiled into the `.so`** — secure but operationally rigid.
- **Runtime YAML/JSON in provider** — attack surface + lockout risk.
- **`mmap`** — no benefit at ~1 KB, adds SIGBUS-on-truncate risk.
