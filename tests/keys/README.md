# TEST-ONLY keys

Used by `tests/poc/gate0.sh` to exercise policy signing (ADR-0025). They are public by
being in this repository. A provider built with `BAWWAB_TRUST_ANCHORS=tests/keys/...`
trusts anyone; packaging must build with the organisation's real anchor file, and CI
must reject a shipped `.so` that embeds this anchor.

- `TEST-ONLY-policy-signing.pem` — P-384 signing key; its anchor is `TEST-ONLY-anchors.hex`.
- `TEST-ONLY-wrong-key.pem` — a second P-384 key that is *not* trusted.
