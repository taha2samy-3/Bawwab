# `policy.bin` — Binary Format (v1 described below; **current is v2**)

> **v2 (ADR-0024, current):** payload 1408 B = header 96 · `class_defaults[16]` ·
> 11 × 64 B packed 2-bit mode tables (one per operation class, indexed by registry
> `(class, idx)`) · rsa 4×48 · ec 4×48 · pbkdf2 48 · hmac 16 · audit 16 · `TlsRule` 80 ·
> reserved 48. Header `min_openssl` = `major<<4 | minor`. Registry: append-only
> `crates/bawwab-format/registry/algorithms.tsv`. The reference layout is
> `crates/bawwab-format/src/layout.rs` (+ golden test). v1 below is kept for history; the
> framing, trailer, signing and verification order (§5) are unchanged.

Normative spec. The Rust types in `bawwab-format` are the reference implementation;
golden files in `tests/golden/` pin the byte layout.

## 1. Design rules (ADR-0008)

- **Fixed offsets, no pointers, no strings to parse.** Reading = bounds check + cast.
- **All multi-byte integers little-endian**, declared with `zerocopy::little_endian::{U16,U32,U64,I64}`.
  These are byte arrays internally ⇒ every struct has alignment 1 ⇒ **no `#[repr(packed)]`**,
  no unaligned references, no UB. Structs derive `FromBytes, IntoBytes, KnownLayout, Immutable, Unaligned`.
- **Every struct has a compile-time size assertion** (`const _: () = assert!(size_of::<T>() == N);`).
- **Reserved bytes must be zero.** Verifier rejects non-zero reserved bytes (prevents
  "hidden" fields being interpreted by a future version differently).
- **Algorithms are referenced by stable numeric IDs** from the registry (§4), never by name.
- Signature covers bytes `[0, payload_len)`. Trailer is variable-length so that a future
  ML-DSA signature (~3.3 KB) fits without a format break.

## 2. File layout

```
offset  size  section
0       96    Header
96      256   AlgModeTable        one u8 mode per algorithm ID (0..=255)
352     192   RsaRules[4]         keygen, sign, verify, asym_cipher   (48 B each)
544     192   EcRules[4]          keygen, sign, verify, keyexch       (48 B each)
736     48    Pbkdf2Rule
784     16    HmacRule
800     16    AuditConfig
816     48    Reserved (zero)
864     —     == payload_len (v1) ==
864     8     SigTrailerHeader    sig_alg u16, sig_len u16, reserved u32
872     N     signature bytes     N = sig_len, N ≤ 4096
```

Total file size = `payload_len + 8 + sig_len`. Loader rejects files larger than 8 KiB.

## 3. Structures

### 3.1 Header (96 bytes)

| Off | Type | Field | Notes |
|---|---|---|---|
| 0 | `[u8;4]` | `magic` | `b"BWAB"` |
| 4 | U16 | `format_version` | `1` |
| 6 | U16 | `header_len` | `96` |
| 8 | U32 | `payload_len` | `864` in v1; signed region |
| 12 | U32 | `flags` | bit0 = `break_glass`; others zero |
| 16 | U64 | `epoch` | monotonic, ADR-0014 |
| 24 | I64 | `not_before` | unix seconds |
| 32 | I64 | `not_after` | unix seconds; `0` forbidden |
| 40 | u8 | `backend` | `1`=fips, `2`=default — *asserted*, ADR-0006 |
| 41 | u8 | `default_action` | mode applied to algorithms whose table entry is `UNSPECIFIED` |
| 42 | u8 | `min_openssl_minor` | e.g. `5` → refuse on OpenSSL < 3.5 |
| 43 | u8 | reserved | 0 |
| 44 | `[u8;4]` | reserved | 0 |
| 48 | `[u8;32]` | `profile_id` | ASCII, NUL-padded |
| 80 | `[u8;16]` | `compiler_version` | ASCII, NUL-padded, for forensics |

### 3.2 Mode encoding

| Value | `AlgMode` (table) | `RuleMode` (param rules) |
|---|---|---|
| 0 | `UNSPECIFIED` → use `default_action` | `OFF` (rule not evaluated) |
| 1 | `DENY` — not exported at all | `AUDIT` — violation logged, operation proceeds |
| 2 | `AUDIT` — exported, use is logged | `ENFORCE` — violation logged, operation fails |
| 3 | `ALLOW` | — |

`DENY` at table level means the algorithm is **absent** from `query_operation`
results — the application gets "unsupported", exactly as if OpenSSL never had it.

### 3.3 `AlgSet` — 32 bytes

256-bit bitset over algorithm IDs. Bit `i` = byte `i/8`, bit `i%8`.

### 3.4 RsaRule (48 bytes) — indices: 0 keygen, 1 sign, 2 verify, 3 asym_cipher

| Off | Type | Field |
|---|---|---|
| 0 | U16 | `min_bits` |
| 2 | U16 | `max_bits` (0 = no max) |
| 4 | U32 | `min_e` (keygen only; 0 = unchecked) |
| 8 | u8 | `padding_mask` bit0 PSS, bit1 PKCS1v1.5, bit2 OAEP, bit3 none/raw |
| 9 | u8 | `mode` (`RuleMode`) |
| 10 | `[u8;6]` | reserved |
| 16 | AlgSet | `digests` allowed with this op (empty = any allowed digest) |

### 3.5 EcRule (48 bytes) — indices: 0 keygen, 1 sign, 2 verify, 3 keyexch

| Off | Type | Field |
|---|---|---|
| 0 | AlgSet | `curves` (curve IDs live in the same registry) |
| 32 | u8 | `mode` |
| 33 | `[u8;15]` | reserved |

### 3.6 Pbkdf2Rule (48) / HmacRule (16) / AuditConfig (16)

```
Pbkdf2Rule: min_iterations U32 | min_salt_len U16 | mode u8 | reserved[9] | digests AlgSet
HmacRule:   min_digest_bits U16 | min_key_len U16 | mode u8 | reserved[11]
AuditConfig: enabled u8 | reserved u8 | dedup_window_sec U16 | max_events_per_min U16 | reserved[10]
```

Audit socket path is **not** in the policy; it is a compile-time constant like the
policy path (`/run/bawwab/audit.sock`) — fewer knobs an attacker can point elsewhere.

### 3.7 Signature trailer

```
sig_alg U16   1 = ECDSA-P384-SHA384 (DER)   2 = Ed25519   3 = ML-DSA-65 (reserved for v2)
sig_len U16
reserved U32  (0)
sig  [u8; sig_len]
```

`sig_alg` must equal the algorithm the provider was **built** to accept (ADR-0007).
It is not a negotiation; it exists so mismatches give a clear error.

## 4. Algorithm registry

`bawwab-format/src/registry.rs` — the single table that both sides use:

```rust
pub struct AlgDef {
    pub id: u8,                     // stable forever; never reused
    pub class: AlgClass,            // Digest | Cipher | Mac | Kdf | Kem | Curve | Signature | Keymgmt | Rand
    pub canonical: &'static str,    // "SHA2-384"
    pub ossl_names: &'static [&'static str], // all aliases OpenSSL may report: "SHA2-384","SHA-384","SHA384","2.16.840.1.101.3.4.2.2"
    pub fips_since: Option<(u8,u8)>,// (3,0) / (3,4) / None
}
```

Provider matching: for each `OSSL_ALGORITHM` the inner backend returns, split its
`algorithm_names` on `:` and look up any alias → ID. **Unknown names** take
`default_action` (normally `DENY`) and produce a one-time `unknown_algorithm` audit
event, so new OpenSSL releases can't silently add algorithms to an allow-by-default
policy.

## 5. Verification order (shared by provider and `bawwabctl apply`)

1. `size ≥ 872`, `size ≤ 8192`.
2. `magic`, `format_version == 1`, `header_len == 96`, `payload_len == 864`.
3. `payload_len + 8 + sig_len == size`; `sig_alg` == built-in expected alg.
4. **Signature** over `[0, payload_len)` with the embedded public key.
5. Only after a valid signature: reserved bytes zero; enum values in range;
   `not_before ≤ now < not_after`; `backend` matches the loaded backend;
   OpenSSL runtime version ≥ `3.min_openssl_minor`.

Signature is checked **before** semantic parsing so that unauthenticated bytes are never
interpreted beyond fixed-offset header fields.

## 6. Versioning

- New fields go into reserved bytes **only** if old verifiers rejecting non-zero
  reserved bytes is the desired behaviour (it usually is: an old provider must refuse a
  policy it cannot fully enforce → fail closed).
- Incompatible changes bump `format_version`; the provider supports exactly the versions
  it was built with.
