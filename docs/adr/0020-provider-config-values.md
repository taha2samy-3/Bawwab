# ADR-0020: Provider config values must not collide with section names

- **Status:** Accepted (Phase 0 finding) · **Date:** 2026-12-02
- **Amends:** ADR-0006

## Context
In Gate 0, `backend = default` in our provider section made OpenSSL fail with
`provider_conf_params_internal: recursive section reference`: OpenSSL treats a value equal to a section name as a nested section, and `default` is the name of the config file's global section.

## Decision
Backend values are prefixed: `backend = backend:fips` / `backend = backend:default`. `bawwabctl` generates them; the provider rejects unprefixed values with a clear error. Any future provider parameter uses prefixed or otherwise section-proof values.

## Consequences
- YAML keeps `backend: fips|default`; only the generated cnf changes.
