# ADR-0028: Phase 1 — `bawwabctl gen` / `apply` / `rollback`, and `bawwab-auditd`

- **Status:** Accepted · **Date:** 2026-12-02
- **Implements:** ADR-0014 (anti-rollback), ADR-0015 (EL crypto-policies), audit-telemetry.md
- **Resolves:** R18 (classic TLS sigalgs)

## Decision

### Generators (`bawwabctl gen <target> <profile.yaml>`, crates/bawwabctl/src/native.rs)
| Target | Where | Content |
|---|---|---|
| `el-dropin` | `/etc/pki/tls/openssl.d/bawwab.conf` | activates bawwab + guard, **`[default_sect] activate = 0`**, `default_properties`, `pkcs11-module-block-operations = digest` (ADR-0027). Relies on the EL openssl.cnf including `openssl.d` *after* its provider sections (later keys win) |
| `pmod` | `/etc/crypto-policies/policies/modules/BAWWAB.pmod` | `protocol@TLS`, `group@TLS`, `sign@TLS`, `cipher@TLS`, `mac@TLS`, `key_exchange@TLS` from the YAML `tls:` section. Scoped to TLS so SSH/IKE/Kerberos keep the base policy. Unknown names are errors |
| `openssl-cnf` | non-EL hosts, staging | complete config incl. libssl `system_default` (MinProtocol, CipherString, Ciphersuites, Groups, SignatureAlgorithms) |

With these, classic TLS sigalgs (R18) are enforced by libssl itself: verified with a P-521
certificate whose `ecdsa_secp521r1_sha512` is not listed (refused; accepted when listed).

### `bawwabctl apply <profile.yaml> --policy <signed.bin>` (crates/bawwabctl/src/apply.rs)
1. the signed binary must match the YAML (profile id, epoch, backend); unsigned refused
   unless `--allow-unsigned` (dev hosts);
2. **epochs only go up** (same epoch + same bytes = no-op);
3. **staging**: `/etc/bawwab/staging/{policy.bin,openssl.cnf}`; the provider reads
   the staged file through a new config parameter `policy = …` (accepted **only below
   `/etc/bawwab/`**). `openssl dgst -sha256 -propquery provider=bawwab` and
   `openssl rand` must succeed, otherwise nothing is installed;
4. install: every managed file saved as `*.prev`, written tmp → fsync → rename; on EL
   `update-crypto-policies --set <current base>:BAWWAB`;
5. post-check with the *system* config; failure → automatic rollback.
`bawwabctl rollback` swaps every managed file with its `.prev` (works even when the installed
policy is corrupt) and is logged; `bawwabctl status` shows the installed policy.

### `bawwab-auditd` (crates/bawwab-auditd)
- Binds `/run/bawwab/audit.sock` (0666) with `SO_PASSCRED`: each event gets the
  kernel-verified `peer_pid` / `peer_uid`; a differing self-reported pid is flagged.
- JSON lines to stdout (journald); optional hash-chained log (`SHA-384(prev ‖ record)`,
  `bawwab-auditd verify` detects modified / removed / reordered records); Prometheus
  textfile metrics. systemd unit in `packaging/`.
- The provider now sends a `loaded` event once per process (audit-telemetry.md §6).
- Deviation from audit-telemetry.md §5: events are small JSON objects, not a binary
  struct — simpler to evolve; the collector treats any non-v1 datagram as `malformed`.

## Consequences
- EL10 container (`tests/poc/apply.sh`, root, real `/etc`): 27 checks — system openssl
  uses bawwab after apply, `default` inactive, MD5 / RSA-2048 keygen denied, crypto-policies
  at `DEFAULT:BAWWAB`, TLS sigalg filtering, no-op re-apply, epoch 2, refused downgrade,
  mismatch refused, rollback, untrusted-key policy rejected by the smoke test with the
  system untouched, corrupted installed policy ⇒ no crypto, rollback restores.
- Profile tests now run with the *generated* openssl.cnf on every platform.
- Not done: break-glass (ADR-0014 open), signing the log head with a host key, sshd /
  java.security generators for non-EL hosts.

## Alternatives considered
- Editing `/etc/pki/tls/openssl.cnf` directly — overwritten by package updates, fights
  crypto-policies (ADR-0015).
- `BAWWAB_POLICY_PATH` environment variable for staging — any process environment could
  redirect the policy; a root-owned config value restricted to one directory cannot.
