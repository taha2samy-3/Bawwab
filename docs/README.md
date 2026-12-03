# Crypto Policy Engine — Documentation

Seed documentation for the `crypto-policy-engine` Rust monorepo: a system that compiles
regulator-mapped crypto policies (NCA NCS / SAMA, CBE EG-FinCSF) written in YAML into
(a) native configuration for OpenSSL, Java, OpenSSH and (b) a signed binary `policy.bin`
that an OpenSSL 3 *policy provider* enforces inside every process at runtime.

> Status: **Phase 0 (PoC) in progress** — see [PROGRESS.md](PROGRESS.md). Every decision is
> recorded as an ADR so it can be revisited once the PoC (Phase 0) produces evidence.

## Reading order

| # | Document | What it answers |
|---|---|---|
| 1 | [architecture/overview.md](architecture/overview.md) | What we build, for whom, what it does *not* do |
| 2 | [architecture/threat-model.md](architecture/threat-model.md) | What the provider protects against, and what it explicitly cannot |
| 3 | [architecture/control-plane.md](architecture/control-plane.md) | YAML schema, `bawwabctl` compiler pipeline, generators, atomic deploy |
| 4 | [architecture/policy-format.md](architecture/policy-format.md) | Byte-level spec of `policy.bin` v1 |
| 5 | [architecture/provider.md](architecture/provider.md) | Runtime provider: init, inner libctx, dispatch wrapping, enforcement points |
| 6 | [architecture/audit-telemetry.md](architecture/audit-telemetry.md) | Violation events, dedup, socket, collector |
| 7 | [architecture/repo-layout.md](architecture/repo-layout.md) | Cargo workspace, crates, build/test/CI rules |
| 8 | [architecture/compliance-mapping.md](architecture/compliance-mapping.md) | How rules map to regulator controls (and what is still unverified) |
| 9 | [architecture/roadmap.md](architecture/roadmap.md) | Phases, exit gates, Go/No-Go |
| 10 | [architecture/risks-and-open-questions.md](architecture/risks-and-open-questions.md) | Things the PoC must prove or disprove |
| — | [java/plan.md](java/plan.md) | Java (8 → latest): `bawwabctl gen java` + `bawwab-agent.jar` (proposed) |
| — | [brand/README.md](brand/README.md) | Logo, colours, type, usage rules (`assets/brand/`) |
| — | [PROGRESS.md](PROGRESS.md) | **Where we are**: full project tree with status, Gate 0 results |

## Architecture Decision Records

See [adr/README.md](adr/README.md). ADRs are immutable once *Accepted*; to change a
decision, write a new ADR that supersedes the old one.

## Diagrams

Source `.excalidraw` files and rendered `.png` live in [diagrams/](diagrams/).

- [control-plane.png](diagrams/control-plane.png) — YAML → signed policy.bin → `bawwabctl apply` (staging, smoke test, rollback) → EL drop-in / BAWWAB.pmod → bawwab-auditd

## Inputs these docs were derived from

- `../openssl-policy-provider-evaluation.md` — feasibility & gap review (Arabic)
- `../implementation-plan.md` — detailed plan (Arabic)

Where these docs disagree with those two inputs, these docs win, and the ADR that
changed the decision says why.
