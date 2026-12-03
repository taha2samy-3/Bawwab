# Control Plane — `bawwabctl` (Crypto Policy Compiler)

![System overview — the bawwabctl pipeline is section ①](../diagrams/system-overview.png)

## 1. Responsibilities

1. Parse and validate YAML profiles (strict schema, `deny_unknown_fields`).
2. Cross-layer consistency: TLS settings must be satisfiable by the libcrypto rules.
3. Serialize the `crypto` section into `policy.bin` ([policy-format.md](policy-format.md)).
4. Sign `policy.bin` (ADR-0007). The private key never reaches production hosts.
5. Generate native configs (ADR-0015): `openssl.cnf` fragment or crypto-policies subpolicy,
   `java.security`, `sshd_config.d/99-bawwab.conf`.
6. Smoke-test the bundle in a subprocess with `OPENSSL_CONF` pointed at staging.
7. Atomic deploy + rollback bookkeeping.

`bawwabctl` is the **only** place that understands YAML. The provider never does.

## 2. Commands

| Command | Where it runs | Needs signing key? |
|---|---|---|
| `bawwabctl validate <profile.yaml>` | Dev laptop, CI | No |
| `bawwabctl build <profile.yaml> --out <dir>` | CI | No (produces unsigned `policy.bin.unsigned`) |
| `bawwabctl sign <dir> --key <pkcs11:… \| file>` | Offline signing host / HSM | **Yes** |
| `bawwabctl inspect <policy.bin>` | Anywhere | No — prints decoded rules + signature status |
| `bawwabctl diff <a.bin> <b.bin>` | Anywhere | No — semantic diff for PR review / CAB |
| `bawwabctl apply <bundle-dir>` | Target host (root) | No — verifies, smoke-tests, deploys atomically |
| `bawwabctl rollback` / `bawwabctl apply --break-glass` | Target host (root) | No |

Splitting `build` and `sign` means CI never holds the key; signing is a separate,
auditable, ideally HSM-backed step.

## 3. YAML schema (v1) — shape

The full example lives in `profiles/` once the repo exists; the shape is:

```yaml
schema_version: 1
profile_id: "nca-ncs-moderate"        # ≤ 31 bytes, ASCII
epoch: 2026120201                     # monotonic, see ADR-0014
not_after: "2027-06-30T00:00:00Z"     # policy expiry, see ADR-0014
backend: fips                         # fips | default — asserted, see ADR-0006
default_action: deny                  # for algorithms not mentioned
controls_ref: "controls/nca-ncs-1.yaml"  # mapping file, see compliance-mapping.md

tls:            # → openssl.cnf / crypto-policies only (libssl)
  min_protocol: TLSv1.2
  max_protocol: TLSv1.3
  tls13_ciphersuites: [TLS_AES_256_GCM_SHA384]
  tls12_ciphers: [ECDHE-ECDSA-AES256-GCM-SHA384, ECDHE-RSA-AES256-GCM-SHA384]
  groups: [P-384, P-256, X25519]
  signature_algorithms: [rsa_pss_rsae_sha384, ecdsa_secp384r1_sha384]

crypto:         # → policy.bin (libcrypto, provider)
  rsa:
    keygen:      { min_bits: 3072, max_bits: 8192, min_e: 65537, mode: enforce, control: "NCS-1 2-3-1" }
    sign:        { min_bits: 3072, paddings: [pss], mode: enforce }
    verify:      { min_bits: 2048, paddings: [pss, pkcs1], mode: audit }
    asym_cipher: { min_bits: 3072, paddings: [oaep], mode: enforce }
  ec:
    keygen: { curves: [P-256, P-384, X25519], mode: enforce }
    verify: { curves: [P-256, P-384, P-521, X25519], mode: audit }
  digests:
    allow: [SHA256, SHA384, SHA512, SHA3-256, SHA3-384]
    audit: [SHA1]
  ciphers:
    allow: [AES-256-GCM, AES-128-GCM, AES-256-CCM]
    audit: [AES-256-CBC]
  macs:   { allow: [HMAC, GMAC, CMAC, KMAC256], hmac_min_digest: SHA256 }
  kdfs:
    allow: [HKDF, TLS13-KDF, TLS1-PRF, PBKDF2, SSKDF, X963KDF]
    pbkdf2: { min_iterations: 600000, digests: [SHA256, SHA384, SHA512], mode: enforce }
  kem:    { allow: [ML-KEM-768, ML-KEM-1024, X25519MLKEM768], mode: audit }

audit:
  enabled: true
  dedup_window_sec: 300
```

Every rule may carry `control:` — the regulator control ID. The compiler copies these
into a sidecar `policy.controls.json` (not into `policy.bin`) so audit events can be
joined to controls by the collector without bloating the binary.

Differences from the original plan's YAML, and why:

| Change | Reason |
|---|---|
| Removed `random:` section | ADR-0011 — no custom seed source in v1 |
| `backend` is asserted, not chosen | ADR-0006 — chicken-and-egg with signature verification |
| Added `not_after` | ADR-0014 |
| `signature_algorithms` use IANA/OpenSSL TLS names | Must match what libssl and `TLS-SIGALG` capabilities use |
| `allow_tls_kdfs: true` flag removed | Replaced by explicit `kdfs.allow`; the cross-layer check *fails the build* if TLS needs a KDF that is not allowed |

## 4. Validation rules (non-exhaustive)

Schema-level:
- Unknown keys → error. Unknown algorithm names → error (names come from a registry
  table in `bawwab-format`, one source of truth for bit positions).
- `min_bits ≤ max_bits`; `min_bits` multiple of 8; `mode ∈ {allow,audit,enforce}`.

Cross-layer (the "don't brick `sshd`" checks):
- Every `tls13_ciphersuites` entry ⇒ its AEAD cipher, its hash and `TLS13-KDF`/`HKDF` allowed (not `audit`-only? — allowed *or* audit; never denied).
- Every TLS 1.2 cipher ⇒ `TLS1-PRF` + its hash + its cipher allowed.
- Every `groups` entry ⇒ corresponding keymgmt/keyexch (or KEM for hybrid PQ) allowed.
- Every `signature_algorithms` entry ⇒ sign + verify rules admit it.
- `backend: fips` ⇒ every allowed algorithm exists in the target `fips.so` version
  (table per OpenSSL version shipped in `bawwab-format`).
- DRBG prerequisites (`CTR-DRBG` cipher, `HMAC-DRBG` digest) never denied.

## 5. Outputs (bundle)

```
bundle/
├── policy.bin                 # signed
├── policy.controls.json       # rule → control ID mapping, for the collector
├── openssl/bawwab.cnf           # included from the system openssl.cnf  (non-EL)
├── crypto-policies/BAWWAB.pmod  # subpolicy module                       (EL)
├── java/java.security.bawwab    # jdk.tls/certpath.disabledAlgorithms
├── ssh/99-bawwab.conf           # sshd_config.d drop-in
└── MANIFEST.json              # sha256 of every file, epoch, profile_id, bawwabctl version
```

## 6. Apply on host (atomic)

1. Verify `policy.bin` signature with the same embedded public key the provider uses
   (shared code in `bawwab-format`). Refuse lower `epoch` than currently installed (ADR-0014).
2. Copy bundle to `/etc/bawwab/staging/`.
3. Smoke test in a subprocess: `OPENSSL_CONF=staging/openssl.cnf` plus a test-only
   provider build flag that reads the staging policy path (release provider ignores it —
   see repo-layout.md "test-only features"). Tests: provider loads; allowed alg works
   (RSA-3072 keygen, SHA-384, local TLS 1.3 self-handshake); denied alg fails (MD5,
   RSA-2048 keygen under enforce).
4. For each file: write `X.tmp` (`0644 root:root`) → `fsync` → `rename(X.tmp, X)` → `fsync(dir)`.
   `policy.bin` is renamed **last-but-one**, the `openssl.cnf`/crypto-policies change **last**,
   so a new config never points at a missing policy.
5. Keep previous bundle in `/etc/bawwab/previous/` for `rollback`.
6. Print which services must be reloaded (running processes keep the old policy until
   restart — by design, same as `openssl.cnf`).
