# ADR-0019: Error reporting via libcrypto `ERR_*` with `ERR_LIB_PROV`

- **Status:** Accepted · **Date:** 2026-12-02

## Context
Providers normally raise errors through core upcalls; `core_vset_error` takes a `va_list`, which stable Rust cannot construct.

## Decision
Call `ERR_new` / `ERR_set_debug` / `ERR_set_error(ERR_LIB_PROV, ERR_R_OPERATION_FAIL | ERR_R_INIT_FAIL, "%s", msg)` directly. The message carries the rule, observed/required values and profile, e.g.
`bawwab: RSA keygen denied: KeyTooSmall (observed 2048, required 3072) [rule rsa.keygen, profile dev-poc]`.

## Consequences
- Works because the provider links libcrypto (it is not a FIPS module). Messages appear in `ERR_print_errors` output as shown in Gate 0.
- Reason codes are generic; the specific reason is in the text. Our own reason-string table (`get_reason_strings`) is deferred.

## Alternatives considered
- `core_new_error` + `core_vset_error` — needs `c_variadic` (unstable) or a C shim (extra build complexity).
