# Compliance Mapping

## 1. Rule: every number needs a source

Each value in a profile must trace to a control in a regulator document we actually hold.
The mapping lives in `controls/*.yaml`:

```yaml
# controls/nca-ncs-1.yaml
document: "NCA National Cryptographic Standards (NCS-1:2020)"
source_file: "evidence/nca-ncs-1-2020.pdf"     # the copy we verified against
verified_by: "<compliance owner>"
verified_on: "YYYY-MM-DD"
controls:
  - id: "NCS-1 <section>"
    text: "<quoted requirement>"
    rules: ["crypto.rsa.keygen.min_bits", "tls.tls13_ciphersuites"]
```

`bawwabctl validate --strict` fails if a profile rule has no `control:` reference or the
referenced control file has no `verified_by`. Audit events are joined to control IDs by
`bawwab-auditd`, which is what makes the telemetry usable as audit evidence.

## 2. Status of the regulatory claims in the input documents

The two input documents contain specific regulatory claims. **None of them has been
verified against the primary sources yet.** Treat the table below as hypotheses for the
compliance owner, not as requirements.

| Claim (from inputs) | Status | Action |
|---|---|---|
| "Moderate"/"Advanced" levels originate in NCA NCS-1:2020; SAMA requires NCA alignment | UNVERIFIED | Obtain NCS-1 text + SAMA CSF / circulars in force |
| NCS Moderate: TLS 1.3 only `TLS_AES_256_GCM_SHA384` | UNVERIFIED | Check NCS TLS annex |
| NCS Moderate: RSA ≥ 3072, strong primes, constraint on `e` (possibly `e > 65537`) | UNVERIFIED | Determines whether `min_e` must be 65539 |
| NCS Advanced: RSA forbidden; ECC 512/521, Curve448; SHA-3 only (SHA-2 forbidden) | UNVERIFIED | If true, Advanced profile needs `default` backend features & breaks most TLS peers — business decision |
| NCS Moderate curves: P-256, P-384, Curve25519, Brainpool 256/384 | UNVERIFIED | Brainpool not in FIPS provider — cross-check rule exists |
| CBE: EG-FinCSF v2.0 released 2026, risk-based, PQC readiness, tamper-resistant audit trails | UNVERIFIED | Obtain the official framework text from CBE |
| CBE RSA 2048 vs 3072 | UNVERIFIED / risk-based | Decide per bank with its risk function |

## 3. What the product can honestly claim

- "Enforces and audits cryptographic algorithm and parameter policy for OpenSSL 3–based
  workloads on the host, mapped to <control IDs>."
- "Generates aligned configuration for Java and OpenSSH."
- **Not**: "makes the host compliant", "covers all cryptography", "FIPS validated".
