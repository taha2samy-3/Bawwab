# ADR-0023: YAML profiles are the only source of rules; parsed with `serde-saphyr` in `bawwabctl` only

- **Status:** Accepted · **Date:** 2026-12-02
- **Relates to:** ADR-0003 (compiled signed policy), control-plane.md §3–4

## Context
Phase-0 `bawwabctl dev-policy` hard-coded the rules. Rules must instead be written by the
policy owner in YAML (one file per standard: NCA, SAMA, CBE, …), reviewed like code and
compiled into `policy.bin`. `serde_yaml` is deprecated and `serde_yml` is unmaintained.

## Decision
- `profiles/*.yaml` (schema v1, `crates/bawwabctl/src/schema.rs`) is the **only** place rules
  live. `bawwabctl` has no built-in rule sets; `dev-policy` is removed and Gate 0 builds
  `profiles/dev-poc.yaml`.
- Parser: **`serde-saphyr` 2.x** (pure Rust, maintained, serde-compatible). It is a
  dependency of `bawwabctl` only — the provider never parses YAML (ADR-0003).
- Every struct is `deny_unknown_fields`; unknown algorithm names and patterns that match
  nothing are errors. A typo can never silently drop a rule.
- `bawwabctl validate` / `build` collect **all** errors, and run cross-layer checks that refuse
  profiles which would break OpenSSL itself (no DRBG, CTR-DRBG without AES-256-CTR) or the
  profile's own TLS lists (TLS 1.3 suites without TLS13-KDF/HKDF/HMAC, hybrid groups
  without their X25519/ECDH/ML-KEM components, `rsa_pss_*` sigalgs with PSS excluded …).
- `control:` and `standard_ref` are parsed and type-checked now; they feed the compliance
  report (compliance-mapping.md), not the binary policy.

## Consequences
- Standards are data: adding a regulator = adding a YAML file + `controls/*.yaml`.
- Draft profiles exist for NCA NCS-1 Moderate, SAMA CSF (via NCA alignment) and CBE
  EG-FinCSF — all marked UNVERIFIED until checked against the official texts.

## Alternatives considered
- TOML: no anchors, awkward for long nested lists of algorithms.
- `serde_yaml` / `serde_yml`: deprecated / unmaintained.
