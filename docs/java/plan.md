# Bawwab for Java — plan

> Status: **Proposed** (see [ADR-0030](../adr/0030-java-generator-and-agent.md)). Scope: every JVM
> from **Java 8 to the latest release**, driven by the same YAML profiles and the same signed
> `policy.bin` as the OpenSSL provider.

## 1. Why Java needs its own path

Java doesn't use OpenSSL. JCA/JSSE carry their own providers: `SUN`, `SunRsaSign`, `SunEC`,
`SunJCE` and `SunJSSE`. Apps often add Bouncy Castle at runtime, and RHEL in FIPS mode
switches to `SunPKCS11`/NSS. So the OpenSSL provider never sees Java crypto. Java is one of
the largest blocks of R10 ("crypto outside OpenSSL"), and bank estates run a lot of it.

## 2. Facts this plan rests on (verified 2026-12-03)

| # | Fact | How it was checked |
|---|---|---|
| F1 | **A JCA "policy provider" can't deny.** Provider #1 offered `MessageDigest.SHA-256` but refused to instantiate it, so `getInstance("SHA-256")` silently fell through to `SUN`. `getInstance("SHA-256", "SUN")` bypassed provider #1 outright. | Test program on OpenJDK 21 (EL10) |
| F2 | On EL10 `java.security` sets `security.useSystemPropertiesFile=true`, so the JDK reads `/etc/crypto-policies/back-ends/java.config`. That file sets `jdk.tls.disabledAlgorithms`, `jdk.certpath.disabledAlgorithms`, `jdk.disabled.namedCurves` and `jdk.tls.legacyAlgorithms`. `security.overridePropertiesFile=true`. | `java-21-openjdk` in `almalinux:10` |
| F3 | These JSSE **system properties** exist in **8u514, 11, 17, 21 and 25** (Temurin): `jdk.tls.namedGroups`, `jdk.tls.{client,server}.SignatureSchemes`, `jdk.tls.{client,server}.cipherSuites`, `jdk.tls.{client,server}.protocols`, `jdk.tls.ephemeralDHKeySize`. These **security properties** exist in all five: `jdk.tls.disabledAlgorithms`, `jdk.certpath.disabledAlgorithms`, `jdk.disabled.namedCurves`, `keystore.pkcs12.keyProtectionAlgorithm`, `keystore.pkcs12.macAlgorithm`, `security.overridePropertiesFile`. | Strings in `java.base` (9+) or `rt.jar`/`jsse.jar` (8), plus `java.security` |
| F4 | Older Java 8 updates lack some of these (they arrived as backports). | **Not yet checked.** J0 sets the minimum supported 8u |

## 3. Design: two layers, one policy

```
 YAML profile ──bawwabctl──► policy.bin (signed) ───────────────┐
        │                                                      ▼
        └──► bawwabctl gen java ──► java.security override   bawwab-agent.jar
                                    + JVM options             (reads policy.bin,
                                    (Layer 1: config)          Layer 2: runtime)
```

### Layer 1 — `bawwabctl gen java` (in the CLI, Rust)
It's a generator like `gen pmod` and `gen el-dropin` (ADR-0015, ADR-0028), and every JVM can
use its output.

- **`bawwab-java.security`**, a security-properties override:
  - `jdk.tls.disabledAlgorithms`: protocols below `min_protocol`, denied suites, and
    `RSA keySize < N`, `EC keySize < N`, `DH keySize < N`.
  - `jdk.certpath.disabledAlgorithms`: denied hashes and signatures, and minimum key sizes.
  - `jdk.disabled.namedCurves`: curves the profile doesn't allow.
  - `keystore.pkcs12.*`: PBES2/AES and the PBKDF2 iteration floor, the Java counterpart of
    R17.
- **JVM options:**
  - `-Djava.security.properties=/etc/bawwab/java.security` (append mode, not `==`, so
    distro settings stay unless we override them).
  - `-Djdk.tls.namedGroups=…`
  - `-Djdk.tls.{client,server}.SignatureSchemes=…`
  - `-Djdk.tls.{client,server}.cipherSuites=…`
  - `-Djdk.tls.{client,server}.protocols=…`
- **Delivery:**
  - systemd: `/etc/systemd/system.conf.d/bawwab-java.conf` with
    `DefaultEnvironment=JAVA_TOOL_OPTIONS=…`. This reaches every service on the host.
  - containers: an image `ENV` snippet.
  - `bawwabctl apply`: staging, then a smoke test (a TLS handshake through `jshell` or a
    tiny jar), then rollback on failure.
- **Version awareness:** `--java 8|11|17|21|25|auto`. `auto` reads `$JAVA_HOME/release`.
  Names and properties that a version doesn't know are dropped, and each drop is reported.
- **EL:** F2 means that on EL hosts the crypto-policies `BAWWAB.pmod` already reaches
  `java.config`. J0 checks how much of it applies, since the pmod is `@TLS`-scoped. The
  generator only fills what `java.config` can't express.
- **`bawwabctl check java <java.security> [--opts "<JAVA_TOOL_OPTIONS>"]`** checks an
  existing configuration against a profile and produces evidence for auditors.

**Limits:** it covers TLS, cert paths and PKCS#12 only. It doesn't stop
`Cipher.getInstance("DES")`, `MessageDigest.getInstance("MD5")` or
`KeyPairGenerator.initialize(1024)`. An app can also override it at runtime with
`System.setProperty` or `Security.setProperty`. So this layer is **compliance by
configuration**, not enforcement.

### Layer 2 — `bawwab-agent.jar` (Java agent, runtime enforcement)
It's a `-javaagent` loaded through the same `JAVA_TOOL_OPTIONS`. It enforces the policy at
the **JCA API boundary**, so the provider behind the call doesn't matter: SUN, SunJCE, Bouncy
Castle through JCA, and SunPKCS11/NSS are all covered.

- **premain:**
  1. Read `/etc/bawwab/policy.bin`.
  2. Verify the ECDSA P-384 signature with `SHA384withECDSA`, which Java has had since 7.
  3. Check the epoch and expiry (ADR-0014).
  4. Apply the Layer 1 properties from the policy itself. That makes the policy the single
     source, even when the override file is missing.
  5. Install hooks.
- **Hooks** (instrumented `java.base` / `jce` classes):

  | API | Rule from the YAML |
  |---|---|
  | `MessageDigest.getInstance` | hashes |
  | `Cipher.getInstance` / `init` | ciphers, modes and padding (e.g. PKCS#1 v1.5 encryption), key size |
  | `Signature.getInstance` / `initSign` / `initVerify` | sig algs; separate sign/verify minimums, as in `rsa.sign.min_bits` |
  | `KeyPairGenerator.initialize` / `generateKeyPair` | keygen sizes and curves |
  | `KeyAgreement` | ECDH, X25519, DH sizes |
  | `Mac.init` | HMAC key length |
  | `SecretKeyFactory.generateSecret(PBEKeySpec)` | PBKDF2 iterations and salt |
  | `SSLParameters.setCipherSuites` / `setProtocols`, `SSLEngine` / `SSLSocket` | denied suites set by the app |
- **Deny semantics:** throw the exception type the API already declares, such as
  `NoSuchAlgorithmException`, `InvalidKeyException` or
  `InvalidAlgorithmParameterException`. Apps then treat a deny as an ordinary failure, not a
  crash. `mode: audit` logs the event and lets the call through.
- **Fail-closed (mirrors ADR-0009):** if the agent is configured but the policy is missing,
  unsigned, expired or rolled back, premain throws and the **JVM refuses to start**. This
  gets a decision in ADR-0030.
- **Audit:**
  - On load the agent sends a `loaded` event (the same schema as the provider), which gives
    a coverage count: JVMs running vs JVMs with the agent.
  - **Transport:** Java 8–15 has no Unix sockets, and 16+ supports only `SOCK_STREAM`.
    `bawwab-auditd` gains a stream endpoint with `SO_PEERCRED`. Java 8–15 uses that endpoint
    through a tiny JNI-free fallback: localhost TCP bound to `127.0.0.1` with a per-boot
    token file readable only by root and the service group. This design is still open (J2).
- **Build:**
  - Plain Java, compiled with `--release 8`, running unchanged on 8 through the latest.
  - The only dependency is Byte Buddy, shaded. It's Apache-2.0 and supports Java 8 up to
    the newest class files.
  - Helper classes go on the bootstrap class path, so `java.base` call sites can reach them.
- **Format parity:** a Java parser for `policy.bin`. Golden `policy.bin` files built by the
  Rust `bawwab-format` act as shared test vectors. Both parsers must accept, reject and
  decide identically.

### Why not a JCA "Bawwab provider"
F1 rules it out. Denies fall through to the next provider, explicit provider names bypass
it, and apps add Bouncy Castle at runtime. The only way to make it hold would be to make it
the *sole* registered provider and wrap the JDK ones inside it, which is the inner-libctx
idea from the OpenSSL side. But JSSE, SunPKCS11 and every app that names a provider would
break. The agent enforces at the API boundary, which is the one place every provider has to
pass. **We don't ship crypto of our own:** the implementations stay the JDK's (or BC's), the
same rule as ADR-0001.

## 4. Residual risk (to be stated to customers)

- **Bouncy Castle lightweight API.** Calls like `org.bouncycastle.crypto.engines.*` bypass
  JCA. Optional later work is to hook BC classes too.
- **JVMs started without the agent:** a custom environment, a service that sets its own
  `JAVA_TOOL_OPTIONS` (`Environment=` replaces `DefaultEnvironment=`), or a container image
  without the `ENV`. The `loaded` coverage metric and `bawwabctl scan` find these.
- **GraalVM native-image** has no agent support, so it's out of scope. It goes on the
  inventory.
- **Dynamic agent loading.** JDK 21+ warns about it (JEP 451). We only use `-javaagent` at
  startup.
- **The app itself.** An app can strip `JAVA_TOOL_OPTIONS` from its own child processes.
  The agent can't defend against an app that controls its own launch. Same trust boundary as
  the provider: we protect against accidental weak crypto, not a hostile app owner.
- **`Picked up JAVA_TOOL_OPTIONS`** goes to stderr on every JVM start. Rare tools parse
  stderr; the app matrix will show any breakage.

## 5. Where the code lives

- **Layer 1** goes in **`bawwabctl`**: `crates/bawwabctl/src/native.rs`, next to the other
  generators.
- **Layer 2** goes in the **same monorepo** under `java/bawwab-agent/`, built with Maven and
  versioned with the core. It has to track the `policy.bin` format release for release, and
  the golden vectors live in the core. A separate repo would bring back the version-skew
  problem that made us keep the crates together. The profile repos stay separate, as
  planned.

## 6. Phases and exit criteria

| Phase | Work | Exit criteria |
|---|---|---|
| **J0 — verify** (≈1 wk) | Minimum Java 8 update (F4). What `BAWWAB.pmod` already does to Java on EL10 (F2 + `@TLS` scope). A spike: hook `Cipher.getInstance` on 8, 11, 17, 21 and 25 with Byte Buddy. RHEL FIPS-mode Java (SunPKCS11/NSS) with the hook. | Written results, and ADR-0030 Accepted or revised |
| **J1 — `gen java` + `check java`** | Generator with version awareness. `apply` integration with a smoke test. Container tests on EL10 (`java-21-openjdk`) and Temurin 8, 11, 17, 21 and 25. | For each profile, denied TLS versions, suites, groups and sigalgs are refused on all five versions, and PKCS#12 export uses PBES2 with ≥ the floor |
| **J2 — agent, audit mode** | Java `policy.bin` parser and verifier with golden-vector parity. Hooks. `loaded` events. Auditd stream endpoint. | Every Gate-0-style rule produces the right audit event on all five versions; no app behavior changes |
| **J3 — agent, enforce mode** | Deny semantics. Fail-closed startup. | A Java version of Gate 0 passes on all five versions, including BC through JCA, explicit provider names and runtime `addProvider` |
| **J4 — hardening** | App matrix (Tomcat/Spring Boot, Kafka client, PostgreSQL JDBC over TLS, Keycloak). JMH overhead. Fuzzing the Java parser with Jazzer. RPM (noarch jar + drop-in). | Overhead within noise on hooked calls; no app breakage that isn't a real policy deny |

## 7. Open questions

1. Should fail-closed be "JVM refuses to start", or should there be a softer mode for the
   first rollout? Proposed: follow the profile's `mode`. Startup refusal applies only in
   `enforce`.
2. Audit transport on Java 8–15: localhost TCP with a token, or log to stderr/journald and
   let journald forward?
3. Do we hook the BC lightweight API in v1, or list it as residual?
4. Which minimum 8u do we commit to? Answered in J0.
