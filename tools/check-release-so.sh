#!/usr/bin/env bash
# ADR-0018 / ADR-0025: a shipped libbawwab_provider.so must have no dev/test hooks and must
# not trust the TEST-ONLY policy-signing key.
#   tools/check-release-so.sh <libbawwab_provider.so>
set -u
SO=${1:?usage: check-release-so.sh <libbawwab_provider.so>}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
rc=0
for s in BAWWAB_TEST_POLICY_PATH BAWWAB_TEST_AUDIT_SOCKET bawwab-audit:; do
  if strings -a "$SO" | grep -qF "$s"; then echo "FAIL  $SO contains dev/test hook marker '$s'"; rc=1; fi
done
# The TEST-ONLY anchor is a 97-byte uncompressed P-384 point.
if python3 - "$SO" "$ROOT/tests/keys/TEST-ONLY-anchors.hex" <<'PY'
import sys
so = open(sys.argv[1], 'rb').read()
for line in open(sys.argv[2]):
    line = line.strip()
    if line and not line.startswith('#') and bytes.fromhex(line) in so:
        sys.exit(0)
sys.exit(1)
PY
then echo "FAIL  $SO trusts the TEST-ONLY policy-signing key"; rc=1; fi
[ $rc = 0 ] && echo "OK    $SO: no test hooks, no TEST-ONLY anchor"
exit $rc
