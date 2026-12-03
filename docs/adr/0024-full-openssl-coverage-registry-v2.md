# ADR-0024: Full OpenSSL coverage — per-class registry, format v2, generated from real builds

- **Status:** Accepted · **Date:** 2026-12-02
- **Supersedes:** the `u8` global-ID registry of policy-format.md §4 (format v1)
- **Relates to:** ADR-0008, ADR-0021, ADR-0023

## Context
Requirement: a profile must be able to govern **every** algorithm OpenSSL exposes.
Measured inventories (`tools/inventory/*.tsv`, produced by `tools/openssl-inventory.sh`):
EL10 3.5.8 default+legacy+base serves 338 algorithm implementations (158 ciphers, 58
signatures, 39 key managers …); 3.6 and 4.0 add SLH-DSA, LMS-era names, new KDFs. The v1
registry had one `u8` ID space for all classes (≤ 255 entries total) — it could not.
Also: v1's `min_openssl_minor` made a "≥ 3.5" policy reject OpenSSL 4.0.

## Decision
1. **IDs are `(class, idx)`**, `idx` 1..=255 per class. 14 classes: the 11 provider
   operations (digest, cipher, mac, kdf, rand, keymgmt, keyexch, signature, asym_cipher,
   kem, **skeymgmt**) + parameter domains (curve, tls_group, tls_sigalg).
2. **Source of truth `crates/bawwab-format/registry/algorithms.tsv`**, append-only;
   `build.rs` generates the table and rejects duplicate indices or ambiguous aliases at
   compile time. `tools/registry-sync.py` merges inventories from any OpenSSL build
   (new names → next index, new aliases → appended; never renumbers).
3. **Drift gate:** `bawwabctl registry check <inventory>` fails if any implementation of the
   running OpenSSL is unknown to the registry. Gate 0 runs it on every OpenSSL in the
   test matrix (EL10 3.5 default + FIPS, Wolfi 3.6, 4.0).
4. **Format v2** (1408-byte payload): 2-bit packed mode table per operation class
   (64 B each), `class_defaults[16]`, `TlsRule` (allowed groups/sigalgs, min protocol,
   mode), `min_openssl` packed as `major<<4 | minor`.
5. **Resolution order** at run time: explicit entry → class default → global
   `default_action`. Algorithms a future OpenSSL adds (not yet in the registry) resolve
   via the defaults, so deny-by-default profiles stay closed against unreviewed algorithms.
6. **YAML**: per-class `default:` and `*`/`?` patterns over all aliases (exact names win
   over patterns; conflicting patterns are an error).
7. ENCODER / DECODER / STORE stay unclassified pass-through: they only (de)serialise; every
   primitive they need (e.g. PBE ciphers, KDFs) is fetched through policed classes.

## Consequences
- Initial registry: 440 entries (cipher 158/255 is the fullest class).
- v1 policies are rejected (`UnsupportedVersion`); nothing was deployed.
- Curves list only what our builds expose (EL10 restricts to 13); unseen curves fall to
  defaults until a build that ships them is inventoried.

## Alternatives considered
- `u16` global IDs + 1-byte modes: 2+ KiB tables, no per-class defaults.
- Name strings in the policy: unbounded parsing in the provider, no fixed layout.
