# ADR-0010: Audit via dedup table + non-blocking unix datagram; never syslog in-process

- **Status:** Proposed · **Date:** 2026-12-02

## Context
`syslog()` from inside libcrypto breaks in chroot (no `/dev/log`), may trigger seccomp kills, takes locks, and floods logs at tens of thousands of ops/s.

## Decision
Fixed 64-slot atomic dedup table + rate cap; events are fixed-size binary records sent with `sendto(MSG_DONTWAIT|MSG_NOSIGNAL)` to `/run/bawwab/audit.sock` (compile-time path). Socket creation failure is remembered and never retried. `bawwab-auditd` enriches, renders JSON, exposes Prometheus metrics and optionally a hash-chained log. Spec: `architecture/audit-telemetry.md`.

## Consequences
- Telemetry can be lost (best-effort); counters of suppressed/dropped events make loss visible.
- One extra small daemon per host.

## Alternatives considered
- syslog/journald API in provider — see Context.
- Shared-memory ring buffer — faster, but cross-process permissions and cleanup are harder; revisit if datagram loss is significant.
