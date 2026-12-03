# Architecture Decision Records

Format: [0000-template.md](0000-template.md). Statuses: `Proposed` → `Accepted` → (`Superseded by NNNN` | `Deprecated`).
All ADRs below are **Proposed** until Gate 0 (PoC) evidence confirms or changes them.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-wrapper-provider-not-fork.md) | Wrapper provider on stock OpenSSL, never fork | Proposed |
| [0002](0002-rust-monorepo.md) | Rust monorepo for compiler and provider | Proposed |
| [0003](0003-compiled-signed-policy.md) | Compiled, signed policy; no parser in the provider | Proposed |
| [0004](0004-inner-libctx-new-from-dispatch.md) | Inner library context via `OSSL_LIB_CTX_new_from_dispatch` | Proposed |
| [0005](0005-passthrough-dispatch-wrapping.md) | Wrap only provctx-taking and decision functions | Accepted (T0 refined by 0016) |
| [0006](0006-backend-selection.md) | Backend chosen in openssl.cnf, asserted by policy | Proposed |
| [0007](0007-policy-signature-algorithm.md) | ECDSA P-384 signature, verified by inner backend | Proposed |
| [0008](0008-binary-format-zerocopy.md) | Fixed little-endian layout with zerocopy, no `packed` | Proposed |
| [0009](0009-fail-closed-semantics.md) | Fail-closed semantics | Accepted + amendment |
| [0010](0010-audit-telemetry-transport.md) | Audit via dedup + non-blocking datagram | Proposed |
| [0011](0011-entropy-out-of-scope-v1.md) | No custom entropy source in v1 | Proposed |
| [0012](0012-target-openssl-35-el10-first.md) | EL10 / OpenSSL 3.5 first | Proposed |
| [0013](0013-ffi-panic-and-unsafe-policy.md) | FFI panic and `unsafe` policy | Proposed |
| [0014](0014-anti-rollback-and-expiry.md) | Anti-rollback: epoch + expiry | Proposed |
| [0015](0015-phase1-generators-and-crypto-policies.md) | Integrate with crypto-policies on EL | Proposed |
| [0016](0016-provctx-aliasing.md) | Provctx aliasing: our provctx is the backend's | Accepted |
| [0017](0017-handwritten-ffi-generated-constants.md) | Hand-written FFI, header-generated constants (no bindgen) | Accepted |
| [0018](0018-dev-only-build-features.md) | Dev-only provider features | Accepted |
| [0019](0019-error-reporting.md) | Error reporting via `ERR_*` + `ERR_LIB_PROV` | Accepted |
| [0020](0020-provider-config-values.md) | Config values must not collide with section names | Accepted |
| [0021](0021-test-matrix-wolfi-containers.md) | Test matrix in Wolfi containers; OpenSSL 4.x experimental | Accepted |
| [0022](0022-null-guard-and-encoder-export.md) | `null` guard provider; bawwab exports encoders/decoders/store | Accepted |
| [0023](0023-yaml-profiles-serde-saphyr.md) | YAML profiles are the only rule source (`serde-saphyr`, bawwabctl only) | Accepted |
| [0024](0024-full-openssl-coverage-registry-v2.md) | Full OpenSSL coverage: per-class registry, format v2 | Accepted |
| [0025](0025-policy-signing-ecdsa-p384.md) | Policy signing: ECDSA P-384 via `openssl` CLI, verified by the backend | Accepted |
| [0026](0026-operation-checks-side-table.md) | Operation-time checks with a ctx side table (T1, EC, PBKDF2, HMAC, audit) | Accepted |
| [0027](0027-inner-police-fips-props-pkcs11.md) | `bawwab-inner` (backend-internal PBKDF2), `fips=yes` props, pkcs11 digest block | Accepted |
| [0028](0028-phase1-apply-generators-auditd.md) | Phase 1: `bawwabctl gen`/`apply`/`rollback`, staging smoke test, `bawwab-auditd` | Accepted |
| [0029](0029-rename-bawwab-and-ci-on-el10.md) | Rename to Bawwab; CI build jobs on EL10 (OpenSSL 3.5 headers) | Accepted |
| [0030](0030-java-generator-and-agent.md) | Java: `bawwabctl gen java` + `bawwab-agent.jar` (Java 8 → latest), not a JCA provider | Proposed |
