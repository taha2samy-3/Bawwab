#!/usr/bin/env bash
# Gate 0 + every compliance profile + the audit collector against the local OpenSSL.
# Used by the containers (tests/containers/run.sh) and runnable on any host.
#   tests/all.sh [default|fips]
ROOT=$(cd "$(dirname "$0")/.." && pwd)
rc=0
"$ROOT/tests/poc/gate0.sh" "${1:-default}" || rc=1
for p in "$ROOT"/profiles/*.draft.yaml; do "$ROOT/tests/profiles/run.sh" "$p" || rc=1; done
"$ROOT/tests/poc/auditd.sh" || rc=1
exit $rc
