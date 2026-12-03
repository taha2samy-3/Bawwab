# ADR-0017: Hand-written FFI; constants and layouts generated from system headers

- **Status:** Accepted · **Date:** 2026-12-02
- **Supersedes:** the "bindgen" part of ADR-0002

## Context
bindgen needs libclang, which isn't installed on the dev/target hosts (EL10 without `clang-devel`); requiring it on every build host is friction. We use a small, stable subset of the OpenSSL API (~25 functions, ~60 constants, 4 structs).

## Decision
- `bawwab-ossl-sys/build.rs` writes a C program that `printf`s every constant and every struct's `sizeof`/`offsetof`, compiles it with the system C compiler against the installed OpenSSL headers, runs it, and `include!`s the output. Rust constants therefore always equal the headers we link against, and struct layouts are checked by compile-time asserts.
- Function declarations are hand-written, copied from OpenSSL 3.0 headers (oldest supported ABI); newer functions are only used via runtime checks.
- Constants that only exist in newer headers are generated as `Option<c_int>`.

## Consequences
- Only `cc` + OpenSSL dev headers needed (already required to link).
- Hand-written signatures can still be wrong; mitigated by keeping the list small and by integration tests exercising every declared function.

## Alternatives considered
- bindgen — libclang dependency. `openssl-sys` crate — doesn't expose the provider API.
