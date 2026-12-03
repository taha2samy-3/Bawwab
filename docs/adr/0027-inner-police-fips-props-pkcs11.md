# ADR-0027: `bawwab-inner`, `fips=yes` default properties, and blocking pkcs11 digests

- **Status:** Accepted · **Date:** 2026-12-02
- **Resolves / mitigates:** R17, R15, R3 (risks-and-open-questions.md)

## Context
Three ways a rule could be bypassed without touching bawwab's own tables:
1. **R17** — the backend fetches primitives *for itself* from bawwab's inner libctx, e.g.
   PBKDF2 for PBES2 inside the PKCS#8 encoder/decoder (2048 iterations), never seen by bawwab.
2. **R15** — with the `fips` backend the parent context still activates `base` (fips.so has
   no encoders). From OpenSSL 3.6 `base` also exports MD5 and SHA-1.
3. **R3** — `pkcs11-provider` exports the digests its token implements (SHA-1, SHA-2…). A
   digest bawwab denies is then fetched from the token instead.

## Decision
1. **`bawwab-inner`** (crates/bawwab-provider/src/inner.rs): a builtin provider added to the
   inner libctx with `OSSL_PROVIDER_add_builtin`. It serves only the *wrapped* backend
   PBKDF2 (same slot, side table and audit events as the outer export; its provctx is the
   backend's provctx, ADR-0016). The inner libctx gets `EVP_set_default_properties
   "?provider=bawwab-inner"`, so backend-internal PBKDF2 fetches prefer it; everything else
   still resolves to the backend. It is installed after the policy signature is verified.
2. **fips backend config:** `default_properties = fips=yes,?provider=bawwab`. Verified on
   Wolfi 3.6: base's MD5/SHA-1 do not match `fips=yes`; base's encoders/decoders do.
3. **pkcs11 sections:** `bawwabctl` adds `pkcs11-module-block-operations = digest` to every
   pkcs11 provider section it writes. Keys, signatures and TLS with HSM keys keep working.

## Consequences
- NCA/SAMA: `openssl pkey -aes-256-cbc` (2048 iterations) and reading such a key now fail
  with `IterationsTooLow`; CBE (pbkdf2 audit) logs `audit_pass`. Use
  `openssl pkcs8 -topk8 -v2 aes-256-cbc -iter 600000` to (re)encrypt keys.
- Remaining, documented: an explicit non-FIPS property query on OpenSSL ≥ 3.6 with the fips
  backend (R15 residual); operations on HSM keys (key size, in-token hashing) are outside
  bawwab by design and belong to the HSM's policy (`tests/poc/pkcs11.sh` reports them as GAP).
- New test assets: `tests/poc/pkcs11.sh`, `tests/containers/el10/` (AlmaLinux 10 with
  fips.so, SoftHSM, pkcs11-provider: Gate 0 on both backends, every profile, R3).

## Alternatives considered
- R17: wrapping encoder parameters — the encoder takes no iteration count, nothing to check.
- R15: load `base` into the inner libctx under `bawwab` — unsafe: the core passes key objects
  directly between an encoder/decoder and a keymgmt of the *same* provider, so `base` code
  would read fips.so key structures. A separate provider identity (`bawwab-codec`) avoids
  that; deferred until a FIPS ≥ 3.6 module can be tested.
- R3: `default_properties = provider=bawwab` (mandatory) — would also hide pkcs11's
  keymgmt/signature/store and break HSM keys.

## Addendum (2026-12-03): pkcs11 + software tokens that link OpenSSL
While testing R3 a digest served by pkcs11-provider failed with `Too many sessions open
(1024)`. Reproduced **without bawwab** (config: `null` + `pkcs11` only). gdb shows a re-entry
loop: `openssl dgst` → pkcs11-provider `digest_init` → SoftHSM `C_DigestInit` →
SoftHSM's `OSSLEVPHashAlgorithm::hashInit` → EVP in the *global* libctx → pkcs11-provider
`digest_init` → `C_OpenSession` → … until the session limit. Known upstream class: software
tokens that use OpenSSL without a private libctx loop back into the provider (pkcs11-provider
release notes; maintainer comment on OpenSC/libp11#432). Upstream CI still tests SoftHSM, but
its "force token" config (`?provider=pkcs11`) also blocks digests (`tests/setup.sh`). Exact trigger: pkcs11
must win the digest fetch in the global libctx (`default_properties = ?provider=pkcs11`, or no
other provider offers the digest); with `default` loaded and no preference it does not loop.
Relevance to bawwab: when bawwab *denies* a digest that the token's own OpenSSL code needs, the
fetch falls to pkcs11 and loops — the `pkcs11-module-block-operations = digest` line we
generate prevents it. Real HSMs don't link OpenSSL in-process.

**Upstream outcome.** Filed as openssl-projects/pkcs11-provider#845. The issue asked for a
fail-fast re-entrancy guard or documentation. It reproduced on 1.0 (EL10 package) and on `main`
`6efdb6f` built from source. The maintainer (simo5) closed it the same day as won't-fix.
pkcs11-provider has no way to tell that a call is a recursion, and they don't want a workaround
for what they see as a SoftHSM2 defect: SoftHSM2 should create its own libctx with only the
providers it needs. The maintainer recommended Kryoptic instead. No change upstream, so the
digest block stays mandatory in what we generate.

**Kryoptic check (2026-12-03, EL10, `kryoptic-1.5.0-3.el10_3` from EPEL).** Same configs:
`?provider=pkcs11` and `null` + `pkcs11`. SHA-256 works and doesn't loop. pkcs11 serves 11
digests, and HSM ECDSA P-384 signing works with the digest block. Kryoptic doesn't re-enter
the global libctx here (no loop observed). Decision: keep SoftHSM in `tests/poc/pkcs11.sh` for now. The block line
keeps it safe, and the existing test already covers the R3 bypass with it.
Adding a Kryoptic variant of the R3 test is a backlog item, not a blocker.
