# Progress & Project Map

> Last updated: 2026-12-03 · Current phase: **Phase 0 done; Phase 1 core done** — signed policies, `bawwabctl gen/apply/rollback`, `bawwab-auditd`; next: pilot hardening (Phase 3 items) and regulatory review of the profiles
> Legend: ✅ done & tested · 🟡 partial / PoC-grade · ⬜ planned (not started) · 🧪 test asset

## 1. Where we are

| Phase | Goal | Status |
|---|---|---|
| Design | Architecture docs, 28 ADRs, diagrams | ✅ |
| **Phase 0 — PoC** | Prove the provider mechanics on real OpenSSL | ✅ slices 1–2, R2/R3/R13/R14/R17/R18 closed; R15 mitigated |
| **Phase 1 — Control plane** | YAML → signed `policy.bin` + native configs, `bawwabctl apply` | ✅ `validate`/`build --sign-key`/`verify`/`inspect`/`registry`, `gen openssl-cnf\|el-dropin\|pmod`, `apply` (staging + smoke test + anti-rollback + auto-rollback), `rollback`, `status` · ⬜ break-glass, sshd / java.security generators for non-EL |
| Phase 2 — Provider, audit mode | All operations, audit telemetry, compatibility matrix | 🟡 rule checks + audit events + `bawwab-auditd` (journald, hash chain, Prometheus) ✅ · ⬜ app compatibility matrix (nginx, sshd, python, curl, libpq …) |
| Phase 3 — Hardening & enforce | Fuzzing, packaging, evidence pack, pilot | 🟡 valgrind memcheck, release-artifact check, CI workflow, systemd unit ✅ · ⬜ fuzzing, RPM, evidence pack, pilot |

### Test results

| Suite | What | EL10 host 3.5.8 | EL10 container 3.5.9 | Wolfi 3.6.5 | Wolfi 4.0.4 (exp.) |
|---|---|---|---|---|---|
| Gate 0 `default` | provider mechanics, fail-closed, signed-only build, R2 key paths | ✅ 37/37 | ✅ 37/37 | ✅ 37/37 | ✅ 36/36 + 1 SKIP |
| Gate 0 `fips` | same with fips.so | ✅ 34/34 | ✅ 34/34 | — | — |
| each profile ×3 | ~50 real `openssl` operations, expectations from `bawwabctl inspect`, run with the **generated** openssl.cnf | ✅ 50 + 1 SKIP | ✅ 50 + 1 SKIP | ✅ 51/51 | ✅ 51/51 |
| `auditd.sh` | collector: peer pid, 4 decisions, hash chain, metrics | ✅ 11/11 | ✅ 11/11 | ✅ 11/11 | ✅ 11/11 |
| `pkcs11.sh` | R3 with SoftHSM | — | ✅ 14/14 + 2 GAP | — | — |
| `memcheck.sh` | valgrind over init / ops / denials / TLS | — | ✅ 11/11 | — | — |
| `apply.sh` | Phase 1 on the real `/etc` (root) | — | ✅ 27/27 | — | — |
| unit | bawwab-format 16, provider 4, bawwabctl 10, auditd 1 | ✅ | | | |

SKIPs: Red Hat's patch refuses SHA-1 signatures before bawwab is asked (the SHA-1 digest rule is
exercised on Wolfi); Wolfi 4.0 no longer serves CAMELLIA from `default`. GAPs in `pkcs11.sh` are
by design: operations *on HSM keys* run inside the token (ADR-0027).

Overhead (`tools/perf.sh`, release build, `openssl speed`): pass-through digests/ciphers and
wrapped RSA/ECDSA/ECDH are within measurement noise (±8 % on this laptop); an operation that
*violates an audit-mode rule* on every call (e.g. RSA PKCS#1 encryption under CBE) pays for the
event dedup (~10 %).

### Phase 0 / 1 checklist

- ✅ Rules come only from YAML (ADR-0023); full OpenSSL coverage, 440-entry registry, drift check (ADR-0024)
- ✅ Draft profiles `nca-ncs-moderate`, `sama-csf-moderate`, `cbe-eg-fincsf` — **UNVERIFIED** against official texts
- ✅ T1 signature / asym checks, EC curves, PBKDF2, HMAC at the operation (ADR-0026); TLS group/provider-sigalg filtering
- ✅ Signed policies, anchors compiled in, verified by the backend (ADR-0025); release-artifact check `tools/check-release-so.sh`
- ✅ R17: `bawwab-inner` polices PBKDF2 the backend uses internally (PKCS#8 encoder/decoder) (ADR-0027)
- 🟡 R15: fips backend on OpenSSL ≥ 3.6 — `fips=yes` default properties hide base MD5/SHA-1; explicit non-FIPS queries remain (ADR-0027)
- ✅ R2 key paths, R3 pkcs11 (+ `pkcs11-module-block-operations = digest`), R18 classic sigalgs via crypto-policies / libssl config
- ✅ `bawwabctl gen` / `apply` / `rollback` / `status` (ADR-0028), tested on a real EL10 `/etc`
- ✅ `bawwab-auditd` + `loaded` heartbeat + systemd unit; valgrind memcheck; `openssl speed` overhead
- ⬜ Regulatory verification of the three profiles (compliance owner) and `controls/*.yaml`
- ⬜ R15 full fix (`bawwab-codec` provider identity) once a FIPS ≥ 3.6 module is available to test
- ⬜ Application matrix (nginx, sshd, python, curl, libpq, haproxy), fuzzing (loader, parser, auditd), RPM packaging, break-glass
- ⬜ Business check: inventory of OpenSSL-3-dynamic workloads (R10)
- ⬜ Java 8 → latest: `bawwabctl gen java` / `check java` + `bawwab-agent.jar` — plan in [java/plan.md](java/plan.md), ADR-0030 (Proposed)
- ⬜ Kryoptic variant of `pkcs11.sh` (EPEL `kryoptic`; no SoftHSM re-entry loop). Upstream pkcs11-provider#845 was closed won't-fix, so the digest block stays mandatory (ADR-0027 addendum)

## 2. Full project tree (current ✅/🟡 + planned ⬜)

```text
pes/                                          (repo root = crypto-policy-engine)
├── Cargo.toml                       ✅ workspace, lints (unsafe deny, SAFETY comments), release profile
├── Cargo.lock                       ✅
├── .gitignore                       ✅
├── rust-toolchain.toml              ⬜ pin toolchain
├── deny.toml                        ⬜ cargo-deny: licenses, advisories, provider dep allow-list
│
├── crates/
│   ├── bawwab-format/                 ✅ no_std, shared by compiler + provider (ADR-0002/0008)
│   │   └── src/
│   │       ├── layout.rs            ✅ policy.bin v1 structs (zerocopy, size asserts)
│   │       ├── registry.rs          ✅ stable algorithm IDs (~150 algs incl. PQC)
│   │       ├── model.rs             ✅ AlgMode / RuleMode / Backend / SigAlg / RsaOp
│   │       ├── parse.rs             ✅ framing → signature → semantics, expiry, backend check
│   │       ├── eval.rs              ✅ RSA rule evaluation        ⬜ EC / PBKDF2 / HMAC rules
│   │       ├── builder.rs           ✅ build + encode policies
│   │       └── tests.rs             ✅ 12 unit + golden-byte tests
│   │
│   ├── bawwab-ossl-sys/               ✅ FFI (ADR-0017)
│   │   ├── build.rs                 ✅ constants + struct layouts generated from system headers by cc
│   │   └── src/lib.rs               ✅ hand-written declarations (~25 fns)
│   │
│   ├── bawwab-provider/               ✅ cdylib → libbawwab_provider.so (exports only OSSL_provider_init)
│   │   └── src/
│   │       ├── lib.rs               ✅ init, provider dispatch, ffi_guard (ADR-0013)
│   │       ├── state.rs             ✅ inner libctx, backend load, provctx registry (ADR-0004/0016)
│   │       ├── loader.rs            ✅ O_NOFOLLOW + fstat + bounded read (ADR-0003)
│   │       ├── tables.rs            ✅ filtered OSSL_ALGORITHM tables, property rewrite, encoders (ADR-0022)
│   │       ├── keymgmt.rs           ✅ RSA/RSA-PSS key size + EC curve gate at keygen, const-generic slots
│   │       ├── ops.rs               ✅ operation checks via ctx side table (ADR-0026): T1 sign/verify (RSA +
│   │       │                           composite sigalgs, ECDSA curves), RSA enc padding, ECDH curves,
│   │       │                           PBKDF2, HMAC, audit-use newctx trampolines (R14)
│   │       ├── errors.rs            ✅ ERR_* with rule/observed/required (ADR-0019)
│   │       ├── audit.rs             ✅ JSON datagram events, dedup + rate limit (ADR-0010)
│   │       ├── (lib.rs)             ✅ TLS-GROUP / TLS-SIGALG capability filtering
│   │       ├── (state.rs)           ✅ ECDSA P-384 policy verify via inner backend (ADR-0025)
│   │       ├── inner.rs             ✅ `bawwab-inner`: wrapped PBKDF2 inside the inner libctx (R17, ADR-0027)
│   │       ├── (state.rs)           ✅ `policy = …` config param (staging, below /etc/bawwab/ only)
│   │       └── build.rs             ✅ trust anchors from BAWWAB_TRUST_ANCHORS
│   │       (⬜ bawwab-codec provider identity for the fips backend on ≥ 3.6 — R15 full fix)
│   │
│   ├── bawwabctl/                       ✅ CLI
│   │   └── src/
│   │       ├── main.rs              ✅ validate, build, verify, anchor, inspect, registry, gen, apply, rollback, status
│   │       ├── schema.rs            ✅ YAML schema v1 (deny_unknown_fields)
│   │       ├── compile.rs           ✅ YAML → policy.bin, patterns, cross-layer "don't brick" checks
│   │       ├── sign.rs              ✅ ECDSA P-384 via `openssl` CLI (file key now, pkcs11: URI ready)
│   │       ├── apply.rs             ✅ apply (match, epoch, staging + smoke, *.prev, atomic install, post-check, auto-rollback), rollback, status
│   │       └── native.rs            ✅ gen openssl-cnf | el-dropin | pmod (ADR-0028)   ⬜ java.security, sshd, break-glass
│   │
│   ├── bawwab-auditd/                 ✅ collector: SO_PASSCRED peer pid/uid, JSON → stdout/journald, SHA-384 hash chain + verify, Prometheus textfile
│   └── bawwab-testkit/                ⬜ shared test helpers
│
├── profiles/                        🟡 dev-poc.yaml ✅; nca / sama / cbe *.draft.yaml (UNVERIFIED vs official texts)
├── controls/                        ⬜ regulator control catalogues (need verified sources — compliance-mapping.md)
├── keys/                            ⬜ policy-verify.pub.der (public only)
│
├── tests/
│   ├── poc/
│   │   ├── gate0.sh                 🧪✅ 37 Gate-0 checks (signed-only build, R2 key paths), `default` | `fips`
│   │   ├── auditd.sh                🧪✅ collector end to end (11)
│   │   ├── pkcs11.sh                🧪✅ R3 with SoftHSM (EL10 container)
│   │   ├── memcheck.sh              🧪✅ valgrind (EL10 container)
│   │   ├── apply.sh                 🧪✅ Phase 1 on a real /etc, root (EL10 container only)
│   │   └── openssl.cnf              🧪✅ hand-written config used by Gate 0
│   ├── profiles/run.sh              🧪✅ ~50 real operations per profile with the generated openssl.cnf
│   ├── keys/                        🧪 TEST-ONLY signing keys + anchors (never ship)
│   ├── all.sh                       🧪✅ Gate 0 + every profile + auditd (Wolfi entrypoint)
│   ├── containers/
│   │   ├── run.sh                   🧪✅ Wolfi 3.6, 4.0 and EL10 (ADR-0021)
│   │   ├── wolfi/Containerfile      🧪✅ wolfi-base + openssl-3.6|4.0 + rust
│   │   └── el10/                    🧪✅ AlmaLinux 10: fips.so, SoftHSM, pkcs11-provider, crypto-policies, valgrind
│   ├── integration/                 ⬜ curl, nginx, sshd, python ssl/hashlib, libpq, haproxy
│   ├── golden/                      ⬜ pinned policy.bin per profile
│   └── fuzz/                        ⬜ cargo-fuzz: loader, parser, auditd input
│
├── docs/
│   ├── README.md                    ✅ index
│   ├── PROGRESS.md                  ✅ this file
│   ├── architecture/                ✅ 10 documents (overview → risks)
│   ├── adr/                         ✅ 0001–0028 (+ template, index)
│   └── diagrams/                    ✅ system-overview, provider-runtime, control-plane (.excalidraw + .png)
│
├── .claude/skills/excalidraw-diagram/  ✅ diagram skill (offline renderer added)
├── tools/                           ✅ inventory, registry-sync, check-release-so.sh, perf.sh
├── packaging/                       🟡 bawwab-auditd.service ✅ · ⬜ RPM spec, DEB, Ansible role
└── .github/workflows/ci.yml         🟡 fmt, clippy, unit, release-artifact check, container matrix · ⬜ cargo-deny, fuzz smoke
```

## 3. How to run what exists

```bash
cargo test --workspace --features bawwab-provider/dev     # unit tests
tests/poc/gate0.sh default                              # Gate 0 on the host, default backend
tests/poc/gate0.sh fips                                 # Gate 0 on the host, fips backend
tests/all.sh                                            # Gate 0 + all standard profiles on the host
tests/profiles/run.sh profiles/nca-ncs-moderate.draft.yaml   # one profile, real openssl operations
tests/containers/run.sh                                 # everything in Wolfi: OpenSSL 3.6 + 4.0
bawwabctl validate profiles/cbe-eg-fincsf.draft.yaml        # schema + registry + cross-layer checks
bawwabctl build profiles/dev-poc.yaml --out /tmp/p.bin --unsigned && bawwabctl inspect /tmp/p.bin
bawwabctl anchor tests/keys/TEST-ONLY-policy-signing.pem > anchors.hex   # trust anchor for the build
BAWWAB_TRUST_ANCHORS=$PWD/anchors.hex cargo build -p bawwab-provider     # embed anchors
bawwabctl build profiles/nca-ncs-moderate.draft.yaml --out p.bin --sign-key tests/keys/TEST-ONLY-policy-signing.pem
bawwabctl verify p.bin --key tests/keys/TEST-ONLY-policy-signing.pem
bawwabctl registry list cipher                              # every name usable in YAML
tools/openssl-inventory.sh > inv.tsv && bawwabctl registry check inv.tsv
tools/registry-sync.py crates/bawwab-format/registry/algorithms.tsv inv.tsv   # new OpenSSL → registry
bawwabctl gen pmod profiles/nca-ncs-moderate.draft.yaml      # also: openssl-cnf, el-dropin
sudo bawwabctl apply profiles/nca-ncs-moderate.draft.yaml --policy p.bin   # staging, smoke, install
sudo bawwabctl rollback ; bawwabctl status
bawwab-auditd run --socket /run/bawwab/audit.sock --log audit.log --metrics bawwab.prom
bawwab-auditd verify audit.log
tests/containers/run.sh el10       # default+fips, pkcs11, valgrind, apply on a real /etc
tools/perf.sh                      # openssl speed: plain vs bawwab
tools/check-release-so.sh target/release/libbawwab_provider.so
```

## 4. Decisions made during implementation (beyond the original plan)

| ADR | What changed and why |
|---|---|
| 0016 | Provctx aliasing — removed the need to wrap most algorithms |
| 0017 | No bindgen (libclang missing) — constants generated from headers by `cc` |
| 0018 | Dev-only features for unsigned policies / test path |
| 0019 | Errors via `ERR_*` (va_list not available in stable Rust) |
| 0020 | `backend = default` collides with the `[default]` config section → prefixed values |
| 0009 amendment | `config_diagnostics` doesn't abort on provider init failure → fail-closed via a guard provider |
| 0021 | Test matrix in Chainguard Wolfi (3.6, 4.0); OpenSSL 4.x experimental |
| 0022 | OpenSSL 3.6 `base` exports MD5/SHA-1 → `null` guard; bawwab exports encoders itself |
| 0023 | YAML profiles are the only rule source; `serde-saphyr` in `bawwabctl` only |
| 0024 | Full OpenSSL coverage: per-class registry from real inventories, format v2, packed `min_openssl` (a "≥ 3.5" policy no longer rejects 4.0) |
| 0025 | Policy signing: ECDSA P-384 via the `openssl` CLI (HSM-ready), anchors compiled in, verified by the backend |
| 0026 | Operation-time rule checks with a ctx side table; `*_SKEY` paths removed; TLS capability filtering |
| 0027 | `bawwab-inner` (backend-internal PBKDF2), `fips=yes` props (R15), pkcs11 digest block (R3) |
| 0028 | Phase 1: `bawwabctl gen`/`apply`/`rollback`, staging via `policy =` param, `bawwab-auditd` |
