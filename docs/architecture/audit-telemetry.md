# Audit Telemetry

## 1. Constraints (why not syslog)

The provider runs inside `sshd` privsep children (chroot, no `/dev/log`), seccomp-confined
containers (opening a new socket type may be `SIGSYS`), and processes doing 50k+ crypto
ops/s. So, from inside the provider:

- **Never block.** Never call `syslog()`, never `connect()`, never take a lock that a
  signal handler or `fork()` could leave held.
- **Never fail an operation because telemetry failed.** Telemetry is best-effort.
- **Bounded cost.** Fixed memory, fixed work per event.

## 2. Pipeline

```
provider (in host process)                       bawwab-auditd (systemd service)
┌───────────────────────────┐   AF_UNIX/DGRAM   ┌──────────────────────────────┐
│ violation → dedup table ──┼──────────────────►│ /run/bawwab/audit.sock          │
│   (64 atomic slots)       │  MSG_DONTWAIT |   │ enrich: control IDs from      │
│ sendto(), drop on error   │  MSG_NOSIGNAL     │   policy.controls.json        │
└───────────────────────────┘                   │ outputs: journald (JSON),     │
                                                │   Prometheus /metrics,        │
                                                │   optional hash-chained file  │
                                                └──────────────────────────────┘
```

## 3. Dedup table

- 64 slots, each `AtomicU64 key_hash` + `AtomicU64 last_sent_unix` + `AtomicU32 pid` + `AtomicU32 suppressed`.
- `key = hash(op, alg_id, rule_index, decision, bits_bucket)`.
- On event: slot = `key % 64`; if same key, same pid, and `now - last_sent < dedup_window_sec`
  → increment `suppressed`, return. Otherwise CAS-claim the slot and send (including the
  previous `suppressed` count).
- Collisions just cause an extra send — acceptable.
- Global rate cap `max_events_per_min` from policy as a last resort.

## 4. Socket

- Created lazily at first event with `socket(AF_UNIX, SOCK_DGRAM|SOCK_CLOEXEC|SOCK_NONBLOCK)`.
  If creation fails once, remember the failure and **never retry** in this process
  (avoids repeated seccomp hits).
- Path is a compile-time constant `/run/bawwab/audit.sock` (not policy-configurable).
- `sendto(..., MSG_DONTWAIT | MSG_NOSIGNAL)`; any error → drop silently, increment a
  process-local `dropped` counter (reported in the next successful event).

## 5. Event record (v1, binary, ≤ 256 bytes)

Fixed little-endian struct (defined in `bawwab-format`, same zerocopy rules as `policy.bin`):

| Field | Notes |
|---|---|
| `version`, `kind` | kind: `violation`, `loaded`, `init_failed`, `unknown_algorithm` |
| `ts_unix_ms`, `pid`, `uid`, `comm[16]` | `comm` from `/proc/self/comm`, read once at init |
| `profile_id[32]`, `epoch` | from policy header |
| `op`, `alg_id`, `rule_index` | |
| `decision` | `audit_pass` / `enforce_deny` |
| `observed` | e.g. bits=2048, padding=pkcs1, iterations=10000 |
| `required` | e.g. min_bits=3072 |
| `suppressed`, `dropped` | counters since last send |

Binary instead of JSON: no formatting code in the provider, fixed size, trivially fuzzable.
`bawwab-auditd` renders JSON.

## 6. `loaded` heartbeat

One `loaded` event per process (deduped by pid) after successful init. Lets the collector
answer "which processes on this host actually run under the policy?" and spot services
that bypass it (threat-model §3).

## 7. Tamper resistance (CBE EG-FinCSF)

The provider can't make logs tamper-resistant; the collector can:
- Hash-chained append-only file (each record includes `sha384(prev_record)`),
  periodically anchored by signing the head with a host key, and/or
- Forward to SIEM immediately (the SIEM is the system of record).
