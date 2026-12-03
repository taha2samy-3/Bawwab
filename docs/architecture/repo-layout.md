# Repository Layout — Rust Monorepo

```text
crypto-policy-engine/
├── Cargo.toml                 # [workspace], shared lints, profiles
├── rust-toolchain.toml        # pinned toolchain
├── deny.toml                  # cargo-deny: licenses, advisories, banned crates
├── profiles/                  # YAML policies (GitOps source of truth)
│   ├── nca-ncs-moderate.yaml
│   ├── nca-ncs-advanced.yaml
│   └── cbe-egfincsf-v2.yaml
├── controls/                  # regulator control catalogues (ID → text → source doc)
├── keys/
│   └── policy-verify.pub.der  # public key embedded at build time (private key: never in repo)
├── crates/
│   ├── cpol-format/           # no_std: policy.bin + audit event layouts, registry, verify logic
│   ├── cpol-ossl-sys/         # hand-written FFI + header-generated constants (ADR-0017); ALL raw FFI lives here
│   ├── cpol-provider/         # cdylib → cpol.so
│   │   └── src/
│   │       ├── lib.rs         # OSSL_provider_init, ffi_guard
│   │       ├── loader.rs      # open/fstat/read/verify
│   │       ├── inner.rs       # inner libctx + backend
│   │       ├── tables.rs      # filtered OSSL_ALGORITHM building
│   │       ├── trampolines.rs # const-generic slot functions
│   │       ├── caps.rs        # TLS-GROUP / TLS-SIGALG filtering
│   │       ├── audit.rs       # dedup table + socket
│   │       ├── errors.rs      # reason strings
│   │       └── ops/{digest,cipher,mac,kdf,rand,keymgmt,signature,asym_cipher,keyexch,kem}.rs
│   ├── cpolc/                 # CLI: validate/build/sign/inspect/diff/apply/rollback
│   │   └── src/{schema,crosscheck,serialize,sign,smoke,deploy}.rs + generators/
│   ├── cpol-auditd/           # collector daemon
│   └── cpol-testkit/          # helpers: build policies in tests, run openssl CLI, TLS self-handshake
├── tests/
│   ├── golden/                # pinned policy.bin bytes per profile
│   ├── integration/           # openssl, curl, python ssl/hashlib, nginx, sshd, libpq
│   └── matrix/                # container defs: el10/openssl-3.5, ubuntu24.04/3.0, rhel9/3.0-fips
├── fuzz/                      # cargo-fuzz targets: policy loader, audit decoder, param inspection
└── docs/                      # this directory
```

## Crate dependency rules

```
cpolc ──► cpol-format ◄── cpol-provider ──► cpol-ossl-sys
cpol-auditd ──► cpol-format
```

- `cpol-format` is `#![no_std]` (+ `alloc` not required), deps: `zerocopy` only.
  Shared by everything ⇒ binary layout cannot drift between compiler and provider (ADR-0002).
- `cpol-provider` deps are an allow-list: `cpol-format`, `cpol-ossl-sys`, `libc`,
  `zerocopy`. **No** `tokio`, no logging frameworks, no allocator crates, no YAML,
  nothing that spawns threads. Enforced by `cargo-deny` `[bans]` per-crate rules + a CI
  check on `cargo tree -p cpol-provider`.
- `cpolc` may use anything reasonable: `clap`, `serde`, `serde_yaml`-successor (pick a
  maintained one at implementation time), `openssl` crate or the system `openssl` for signing
  via PKCS#11.

## Build profiles

```toml
[profile.release]
panic = "unwind"      # needed for catch_unwind at FFI boundary (ADR-0013)
lto = "fat"
codegen-units = 1
debug = "line-tables-only"   # split into separate debuginfo package
strip = "symbols"
overflow-checks = true       # keep integer overflow checks in release for the provider
```

- `cpol.so` exports exactly one symbol: `OSSL_provider_init` (linker version script; CI
  checks `nm -D --defined-only`).
- Linked against system `libcrypto.so.3` dynamically; never vendored OpenSSL.
- `cpol-ossl-sys` generates constants from the installed headers (ADR-0017); declarations follow the **oldest** OpenSSL we support; newer
  APIs are behind runtime version checks (`OpenSSL_version_num()`), not compile-time.

## Test-only features

`cpol-provider` feature `test-policy-path` lets tests point at a temp policy via env var.
It is a **compile error** to enable it together with the `release-build` feature used by
packaging, and CI asserts the packaged `.so` contains no `CPOL_TEST_POLICY_PATH` string.

## Lints

Workspace `[lints]`: `unsafe_code = "deny"` everywhere except `cpol-ossl-sys` and the two
provider modules that must deref FFI pointers (`lib.rs`, `trampolines.rs`), which use
`#![allow(unsafe_code)]` locally and require `// SAFETY:` comments
(`clippy::undocumented_unsafe_blocks = "deny"`).

## CI gates (every PR)

`fmt`, `clippy -D warnings`, unit tests, golden-file tests, `cargo deny`, integration tests
on the EL10 container, `miri` on `cpol-format`, 5-minute fuzz smoke per target, symbol-export
check, dependency allow-list check for `cpol-provider`.
