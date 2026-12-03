# ADR-0002: Rust monorepo for compiler and provider

- **Status:** Proposed · **Date:** 2026-12-02

## Context
The provider is loaded into `sshd`, `nginx` and core-banking processes; a memory-safety bug there is a fleet-wide vulnerability. The compiler and provider must agree byte-for-byte on `policy.bin`. Candidate stacks: Rust+Rust, C11 provider + Go compiler. Go is unusable as a provider (`c-shared` runtime threads break `fork()`); C++ drags `libstdc++` and exception-ABI risk into every process.

## Decision
One Cargo workspace. `bawwab-format` (`no_std`) is shared by `bawwabctl` and `bawwab-provider`, so the binary layout is defined once. The provider is a `cdylib`; raw FFI lives only in `bawwab-ossl-sys` (hand-written + header-generated constants, see ADR-0017).

## Consequences
- Memory safety outside a small, reviewable `unsafe` surface (ADR-0013) — a strong argument with auditors.
- Need per-OpenSSL-version CI; Rust std is statically linked into the `.so` (~0.5–1.5 MB).
- Hiring: fewer Rust+OpenSSL engineers in the Egypt/Gulf market than C engineers; mitigated by keeping the FFI layer thin and well-documented.

## Alternatives considered
- **C11 + Go** — smallest `.so`, closest to OpenSSL examples, but layout defined twice and memory safety rests on discipline + sanitizers. Remains the fallback if the team turns out to have no Rust capacity.
- **Zig** — pre-1.0, hard to defend in a bank audit.
