# Roadmap & Exit Gates

Estimates assume 2–3 engineers. Each phase ends with a gate; failing a gate means
re-planning, not pushing on.

## Phase 0 — PoC / risk burn-down (weeks 1–3)

Goal: prove the risky mechanics on **EL10 / OpenSSL 3.5** (ADR-0012). Throwaway code is fine
except `bawwab-format`, which starts for real.

- [ ] Workspace skeleton, `bawwab-ossl-sys` bindgen, provider exporting only `OSSL_provider_init`.
- [ ] Inner libctx via `new_from_dispatch` + `default` backend; pass-through of DIGEST,
      CIPHER, MAC, KDF, RAND, KEYMGMT, SIGNATURE, KEYEXCH + TLS-GROUP/TLS-SIGALG capabilities.
- [ ] Same with **`fips` backend** (risk R1).
- [ ] Const-generic trampolines for DIGEST; deny MD5 at table level.
- [ ] RSA keygen gen-wrapper: 2048 rejected, 3072 accepted.
- [ ] RSA signature T1 wrapper: sign-2048 rejected, verify-2048 passes with audit event to stdout stub.
- [ ] Hard-coded unsigned policy in memory (signing comes in Phase 1).

**Gate 0 (Go / No-Go):**
- `openssl dgst -md5` fails; `openssl genpkey RSA 2048` fails; `3072` succeeds.
- `openssl s_client` / `curl https://…` TLS 1.3 works through the provider with both backends.
- Python `ssl` + `hashlib`, and `openssl verify` on an RSA-2048 chain, work.
- `valgrind`/ASan-instrumented `openssl` runs clean; `openssl speed sha256 aes-256-gcm` within 2 %.
- R1–R5 in [risks-and-open-questions.md](risks-and-open-questions.md) resolved or explicitly re-scoped.
- **Business check:** inventory says enough target workloads are OpenSSL-3-dynamic to justify
  Phase 2. If most are Java/Go/BoringSSL → stop after Phase 1.

## Phase 1 — Control plane (weeks 4–7)

- [ ] YAML schema v1 + registry + cross-layer validator.
- [ ] `policy.bin` serializer + golden tests; `inspect`, `diff`.
- [ ] `sign` (file key for dev, PKCS#11 for prod) + verify shared with provider.
- [ ] Generators: crypto-policies subpolicy (EL), `openssl.cnf` fragment (non-EL),
      `java.security`, `sshd_config.d`.
- [ ] `apply` with smoke test, atomic deploy, `rollback`, break-glass bundle.
- [ ] Profiles drafted for NCA Moderate and CBE — values marked UNVERIFIED until the
      compliance owner signs `controls/*.yaml`.

**Gate 1:** bundle for each profile builds, signs, applies and rolls back on a clean EL10 VM
with zero manual steps; Java + sshd configs verified by connecting with test clients.
*Phase 1 is shippable on its own* (TLS/Java/SSH coverage, no provider).

## Phase 2 — Provider, audit mode (weeks 8–15)

- [ ] All operations per [provider.md](provider.md) §4–5, incl. KEM / ML-DSA on 3.5.
- [ ] Signed policy loading, fail-closed paths, expiry.
- [ ] Audit dedup + socket; `bawwab-auditd` with journald JSON + Prometheus.
- [ ] Compatibility matrix: openssl, curl, nginx, haproxy, sshd, python, libpq/postgresql,
      php-openssl, node (system OpenSSL builds only).
- [ ] Tier-2 targets (Ubuntu 24.04 / RHEL 9, OpenSSL 3.0) with reduced feature set.

**Gate 2:** one week soak in `audit` mode on staging under load: zero crashes, zero leaks
(ASan build + long-running RSS check), < 2 % overhead, audit volume bounded.

## Phase 3 — Hardening & enforce (weeks 16–20)

- [ ] Continuous fuzzing (loader, param inspection, audit decoder).
- [ ] Fork/thread stress: nginx reload loops, prefork apache, sshd under load.
- [ ] Tamper tests: missing/forged/expired/rolled-back policy, symlink, `0666` perms → all fail closed.
- [ ] RPM + DEB packaging, systemd unit for `bawwab-auditd`, Ansible role.
- [ ] Audit evidence pack: control mapping, fuzz/coverage reports, SBOM, FIPS boundary statement.
- [ ] Per-rule promotion `audit → enforce` driven by audit data (runbook).

**Gate 3:** external security review of `bawwab-provider` + `bawwab-format`; pilot host group in
`HYBRID` mode (enforce keygen/sign, audit verify) for two weeks without incident.
