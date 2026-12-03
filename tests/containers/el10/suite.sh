#!/usr/bin/env bash
# EL10 container suite: Gate 0 + profiles (default backend), Gate 0 (fips backend),
# pkcs11 coexistence (R3), valgrind memcheck, and `bawwabctl apply` on the system configuration (Phase 1).
ROOT=/src
rc=0
"$ROOT/tests/all.sh" default || rc=1
"$ROOT/tests/poc/gate0.sh" fips || rc=1
"$ROOT/tests/poc/pkcs11.sh" || rc=1
"$ROOT/tests/poc/memcheck.sh" || rc=1
"$ROOT/tests/poc/apply.sh" || rc=1   # last: rewrites the container's /etc
exit $rc
