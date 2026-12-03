//! `bawwab-format` — the single definition of `policy.bin` shared by the compiler (`bawwabctl`)
//! and the runtime provider (ADR-0002, ADR-0008). `no_std`, no allocation, one dependency.
//!
//! Spec: `docs/architecture/policy-format.md`.
#![no_std]
#![forbid(unsafe_code)]

pub mod builder;
pub mod eval;
pub mod layout;
pub mod model;
pub mod parse;
pub mod registry;

pub use eval::{HmacFacts, Pbkdf2Facts, RsaFacts, Verdict, Violation, ViolationKind};
pub use layout::Payload;
pub use model::{AlgMode, Backend, EcOp, RsaOp, RuleMode, SigAlg};

#[cfg(test)]
mod tests;
