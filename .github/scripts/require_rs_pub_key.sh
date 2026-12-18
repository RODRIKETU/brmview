#!/usr/bin/env bash
# Rodriketu Overcome
# Refuses to continue when the server public key (RS_PUB_KEY) is empty or is not
# embedded in the given native libraries / binaries.
#
# libs/hbb_common/src/config.rs reads option_env!("RS_PUB_KEY") and falls back to
# "", so a build without the key still compiles but every client shows
# "Key mismatch" ("Chaves incompatíveis") when it reaches the server.
#
# Usage:
#   require_rs_pub_key.sh                 # only checks that RS_PUB_KEY is set
#   require_rs_pub_key.sh FILE [FILE...]  # also checks the key is inside each FILE
#
# A FILE may be a native library (.so, .dylib, .dll, .a) or an executable.
# Archives (AAB, APK, IPA, DEB) must be extracted first; compressed entries do
# not expose the string. The key itself is never printed.
set -euo pipefail

if [ -z "${RS_PUB_KEY:-}" ]; then
  echo "::error::RS_PUB_KEY is empty; refusing to build or publish a client without the server key"
  exit 1
fi

status=0
for f in "$@"; do
  if [ ! -f "$f" ]; then
    echo "::error::RS_PUB_KEY check: file not found: ${f}"
    status=1
    continue
  fi
  if grep -aFq -- "$RS_PUB_KEY" "$f"; then
    echo "RS_PUB_KEY is embedded in ${f}"
  else
    echo "::error::RS_PUB_KEY is not embedded in ${f}"
    status=1
  fi
done
exit "$status"
