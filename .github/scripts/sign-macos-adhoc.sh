#!/usr/bin/env bash
# Re-sign a Flutter macOS bundle with one ad-hoc signature before the dmg.
# The Xcode build signs the main executable ad-hoc with the hardened runtime
# and leaves FlutterMacOS.framework on another Team ID, so dyld refuses to
# map it. Developer ID signing stays in sign-macos-app.sh.
set -euo pipefail

app_path=${1:?app path required}
if [[ ! -d "$app_path" ]]; then
  echo "app not found: $app_path" >&2
  exit 1
fi

sign_one() {
  # Entitlements already embedded by the build stay. Flags do not: preserving
  # them would keep the hardened runtime on an ad-hoc signature.
  codesign --force --sign - --preserve-metadata=entitlements "$1"
}

is_macho() {
  file -b "$1" | grep -q 'Mach-O'
}

main_exe="$app_path/Contents/MacOS/$(basename "$app_path" .app)"
service_path="$app_path/Contents/MacOS/service"
frameworks_path="$app_path/Contents/Frameworks"

if [[ -d "$frameworks_path" ]]; then
  while IFS= read -r -d '' code; do
    if is_macho "$code"; then
      sign_one "$code"
    fi
  done < <(find "$frameworks_path" -type f -print0)

  while IFS= read -r -d '' framework; do
    sign_one "$framework"
  done < <(find "$frameworks_path" -depth -type d -name '*.framework' -print0)
fi

if [[ -d "$app_path/Contents" ]]; then
  while IFS= read -r -d '' code; do
    if [[ "$code" == "$main_exe" || "$code" == "$service_path" ]]; then
      continue
    fi
    if [[ "$code" == "$frameworks_path"/* ]]; then
      continue
    fi
    if is_macho "$code"; then
      sign_one "$code"
    fi
  done < <(find "$app_path/Contents" -type f -print0)
fi

if [[ -f "$service_path" ]]; then
  sign_one "$service_path"
fi

sign_one "$app_path"
codesign --verify --deep --strict --verbose=2 "$app_path"

reject_mixed_signature() {
  local path=$1
  local info flags team
  info=$(codesign -dvvv "$path" 2>&1 || true)
  if ! grep -q '^Signature=adhoc$' <<<"$info"; then
    echo "not an ad-hoc signature: $path" >&2
    return 1
  fi
  flags=$(sed -n 's/.*flags=0x[0-9a-fA-F]*(\([^)]*\)).*/\1/p' <<<"$info" | head -1)
  if [[ "$flags" == *runtime* ]]; then
    echo "hardened runtime on ad-hoc signature: $path" >&2
    return 1
  fi
  team=$(sed -n 's/^TeamIdentifier=//p' <<<"$info" | head -1)
  if [[ -n "$team" && "$team" != "not set" ]]; then
    echo "Team ID $team on $path" >&2
    return 1
  fi
}

failed=0
reject_mixed_signature "$app_path" || failed=1
if [[ -d "$frameworks_path" ]]; then
  while IFS= read -r -d '' framework; do
    reject_mixed_signature "$framework" || failed=1
  done < <(find "$frameworks_path" -depth -type d -name '*.framework' -print0)
fi
while IFS= read -r -d '' code; do
  if is_macho "$code"; then
    reject_mixed_signature "$code" || failed=1
  fi
done < <(find "$app_path" -type f -print0)
if [[ "$failed" -ne 0 ]]; then
  exit 1
fi
