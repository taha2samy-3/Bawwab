# ADR-0030: Java — `bawwabctl gen java` + `bawwab-agent.jar`, not a JCA provider

- **Status:** Proposed
- **Date:** 2026-12-03
- **Deciders:** project owner

## Context
Java crypto doesn't go through OpenSSL, so the provider can't see it (R10). The target is
every JVM from Java 8 to the latest release. Facts F1–F4 and the full plan are in
[docs/java/plan.md](../java/plan.md). The key fact is F1: a JCA provider placed first can't
deny an algorithm. JCA falls through to the next provider, and explicit provider names
bypass it.

## Decision
1. **Layer 1 (configuration), in the CLI.** `bawwabctl gen java` produces a
   `java.security` override and JVM options (`jdk.tls.*`, `jdk.certpath.*`,
   `keystore.pkcs12.*`). The output is version-aware for Java 8–25+. It's delivered through
   `JAVA_TOOL_OPTIONS` (systemd `DefaultEnvironment`, or an image `ENV`) and installed by
   `bawwabctl apply`. `bawwabctl check java` produces audit evidence.
2. **Layer 2 (runtime), a Java agent.** `bawwab-agent.jar` is compiled with `--release 8`
   and shades Byte Buddy. It reads and verifies the same signed `policy.bin`, applies the
   Layer 1 properties, and hooks the JCA API boundary: `MessageDigest`, `Cipher`,
   `Signature`, `KeyPairGenerator`, `KeyAgreement`, `Mac`, `SecretKeyFactory` and
   `SSLParameters`. It denies with the exception types each API already declares, and
   supports `audit`/`enforce` like the provider.
3. **No JCA policy provider, and no crypto implementation of our own** (consistent with
   ADR-0001).
4. **Code location.** The generator lives in `crates/bawwabctl`. The agent lives in the
   core monorepo under `java/bawwab-agent/` and shares golden `policy.bin` vectors with
   `bawwab-format`.

## Consequences
- One YAML profile governs OpenSSL processes and JVMs alike.
- New work items:
  - a Java `policy.bin` parser with parity tests;
  - an auditd stream endpoint, because Java has no datagram Unix sockets;
  - a Java test matrix: EL10 plus Temurin 8, 11, 17, 21 and 25.
- Residual risks: the Bouncy Castle lightweight API, JVMs launched without the agent, and
  GraalVM native-image. See plan §4.

## Alternatives considered
- **JCA filter provider:** it can't deny (F1). Making it the sole provider breaks JSSE,
  SunPKCS11 and apps that name a provider.
- **`java.security` only:** it doesn't cover `Cipher`, `MessageDigest` or keygen in
  application code, and apps can override it at runtime. It stays as Layer 1.
- **A separate repo for the agent:** it would bring back format version skew between the
  agent and `policy.bin`.
