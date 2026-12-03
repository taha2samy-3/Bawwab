# ADR-0013: FFI panic and `unsafe` policy

- **Status:** Proposed · **Date:** 2026-12-02

## Context
A Rust panic unwinding into C is UB; `panic = "abort"` would kill `sshd`/`nginx` on any bug. The provider lives in processes that `fork()` and use signals.

## Decision
- `panic = "unwind"`; every `extern "C"` entry point is wrapped in `ffi_guard(default, || …)` = `catch_unwind` → on panic, raise an OpenSSL error and return the failure value.
- `unsafe_code = "deny"` workspace-wide; allowed only in `bawwab-ossl-sys`, `bawwab-provider/src/lib.rs`, `trampolines.rs`; every block needs `// SAFETY:`.
- Provider creates no threads, installs no signal/atfork handlers, holds no locks across calls; immutable state after init.
- Exported symbols: only `OSSL_provider_init`.

## Consequences
- A bug becomes a failed crypto operation, not a crashed daemon.
- Slightly larger binary (unwind tables).

## Alternatives considered
- `panic = "abort"` — unacceptable blast radius.
