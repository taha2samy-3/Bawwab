# Threat Model

The provider is a **governance and continuous-compliance control**, not an isolation
boundary. This document exists so that sales, auditors and engineers all describe it the
same way.

## 1. Assets

| Asset | Why it matters |
|---|---|
| Integrity of `policy.bin` | A loosened policy silently allows MD5 / RSA-1024 fleet-wide |
| Policy signing private key | Whoever holds it defines what is "compliant" |
| Availability of host processes (`sshd`, `nginx`, core banking) | The provider runs inside all of them; a crash or hang is an outage |
| Audit trail | Regulator evidence (CBE EG-FinCSF emphasises tamper-resistant audit trails) |
| FIPS boundary of `fips.so` | Must stay untouched for the certificate to remain valid |

## 2. Actors

| Actor | Capability | In scope? |
|---|---|---|
| Honest developer using a weak default (e.g. `RSA 2048`, `AES-128-CBC`) | Normal API calls | **Yes — primary target.** We detect (audit) and block (enforce) |
| Third-party library with legacy crypto | Normal API calls | **Yes** |
| Non-root local user trying to tamper with policy | Write to world-writable paths, set env vars for own processes | **Partly.** Cannot alter `policy.bin` (root-owned, signed). *Can* bypass for **their own** processes via `OPENSSL_CONF` / `OPENSSL_MODULES` |
| Malicious developer / insider shipping code | Can call `OSSL_PROVIDER_load(NULL,"default")`, link OpenSSL statically, use another crypto lib | **No.** Out of scope; covered by SAST / CBOM scanning in CI and code review |
| Root on the host | Everything | **No.** Root can replace the `.so`, the config, the public key |
| Attacker with write access to the policy repo but not the signing key | Can propose YAML changes | **Yes.** Mitigated by PR review + offline/HSM signing |
| Attacker replaying an older, valid, looser `policy.bin` | File copy as root | Partly — see ADR-0014 (epoch + expiry) |

## 3. Bypass paths (known, accepted, documented)

1. `OPENSSL_CONF=/dev/null` or a custom config → provider never loads; libcrypto auto-loads `default`.
2. `OPENSSL_MODULES=/tmp/x` → different provider binary.
3. `OSSL_PROVIDER_load(NULL, "default")` in code + property query `provider=default`.
4. `OPENSSL_INIT_NO_LOAD_CONFIG` in code.
5. Static linking of OpenSSL.
6. Keys/operations served by other loaded providers (e.g. `pkcs11`) — never routed through us.
7. Non-OpenSSL crypto stacks (Java, Go, BoringSSL, ring, NSS, GnuTLS).

**Mitigation posture:** these are *detectable*, not *preventable*, at our layer.
The collector can flag hosts whose processes never emit a provider heartbeat
(future: provider sends a one-time `loaded` event per process — see
[audit-telemetry.md](audit-telemetry.md)). Static/other-stack usage is found by CBOM
scanning, outside this project.

## 4. Threats we *do* defend and how

| Threat | Control | ADR |
|---|---|---|
| Tampered `policy.bin` | Signature verify with build-time-embedded public key; fail closed | 0003, 0007, 0009 |
| Symlink / TOCTOU on policy path | `open(O_RDONLY\|O_NOFOLLOW\|O_CLOEXEC)`, then `fstat` on the fd: `uid==0`, `(mode & 0o022)==0`, size cap | 0003 |
| Policy path redirection via env var | Path is a compile-time constant; no env override in release builds | 0003 |
| Replay of older looser policy | Monotonic `epoch` + `not_after`; agent refuses lower epoch | 0014 |
| Partial write during deploy | temp file + `fsync` + `rename` + dir `fsync` | control-plane.md |
| Bad policy bricks `sshd` / lockout | Compiler cross-layer validation + staging smoke test + `audit` rollout; break-glass procedure | control-plane.md |
| Provider panic crashes host process | `catch_unwind` at every FFI boundary → operation error, not abort | 0013 |
| Provider blocks on I/O | No blocking syscalls after init; audit uses `MSG_DONTWAIT` | 0010 |
| Log flooding / self-DoS | Fixed-size dedup table, per-key rate limit | 0010 |
| `fork()` hazards | Provider owns no threads, no locks held across calls; dedup table is lock-free atomics | 0013 |
| Memory corruption in provider | Rust; `unsafe` confined to `bawwab-ossl-sys` + thin shim; fuzzing of loader and param inspection | 0002, 0013 |

## 5. Break-glass

A lockout scenario (enforce policy breaks `sshd` key exchange) must be recoverable:

- Console access + a root-only `bawwabctl rollback` that restores the previous `policy.bin`
  *and* the previous `openssl.cnf` together.
- Signed **break-glass policy** (all rules `audit`, short `not_after`) pre-generated and
  stored on every host, applied by `bawwabctl apply --break-glass`. It is still signed, so it
  cannot be forged by a non-root user.
