# ADR-0008: Fixed little-endian layout via `zerocopy`, no `#[repr(packed)]`

- **Status:** Proposed · **Date:** 2026-12-02

## Context
The plan's C struct used `__attribute__((packed))` with `u64` fields; in Rust, references to packed fields are unaligned → UB-prone. Per-class `u64` bitmasks also cap each class at 64 algorithms and need paired allow/audit masks.

## Decision
- All multi-byte fields are `zerocopy::little_endian` types (alignment 1) → structs are naturally unaligned-safe without `packed`.
- One 256-entry `AlgModeTable` (`u8` mode per stable algorithm ID) replaces the per-class allow/audit masks; per-operation sets use 256-bit `AlgSet`s.
- Size assertions at compile time; reserved bytes must be zero; golden-file tests pin layout.
Spec: `architecture/policy-format.md`.

## Consequences
- Same code reads the file in compiler, provider and `bawwabctl inspect`; `miri`-testable.
- Algorithm IDs are a forever-stable registry; never reuse an ID.

## Alternatives considered
- `packed` C-style struct — UB risk in Rust.
- Protobuf/CBOR/flatbuffers — needs a parser in the provider (contradicts ADR-0003).
