# ADR-0011: No custom entropy / seed source in v1

- **Status:** Proposed · **Date:** 2026-12-02

## Context
The plan added a custom `BAWWAB-SEED-SRC` with jitter/kernel/hybrid (XOR) modes. Issues: (1) in FIPS mode the DRBG seed chain and its ESV certificate belong to the validated module/OS — a home-made combiner would sit outside any validation and XOR-combining is not a SP 800-90C construction; (2) it puts `libjitterentropy` and lazy init into every process; (3) our EL10 OpenSSL 3.5.8 build doesn't expose `JITTER` (`openssl list -random-generators` shows only `SEED-SRC`), so the "built-in jitter" path isn't available on the first target anyway.

## Decision
v1 passes RAND through to the backend unchanged except for an allow-list of DRBG names, and reports the active DRBG/seed source in the `loaded` audit event. Entropy-source policy is expressed as host configuration (kernel, OS jitter RNG, HSM via `pkcs11`) outside the provider.

## Consequences
- Smaller scope, no new validated-crypto questions.
- Customers requiring jitter/hybrid seeding: revisit in v2 with a FIPS-lab opinion (open decision 4).

## Alternatives considered
- Plan's custom seed provider — see Context.
