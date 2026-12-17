#!/usr/bin/env bash
# Rodriketu Overcome
# Fail unless the app executable and Flutter.framework were linked with the
# iOS 26 SDK or later. App Store Connect rejects an IPA linked with the iOS
# 18.5 SDK from Xcode 16.4.
#
# App.framework is not checked. In release builds gen_snapshot writes the
# deployment target into the Mach-O sdk field, and that stamp is not the
# check that rejected the Xcode 16.4 upload.
set -euo pipefail

min_major=26

if [[ $# -ne 1 ]]; then
  echo "usage: require_ios26_sdk.sh <Runner.app|ipa>" >&2
  exit 2
fi

sdk_of() {
  local bin="$1"
  otool -l "$bin" 2>/dev/null | awk '
    $1 == "cmd" && $2 == "LC_BUILD_VERSION" { in_cmd = 1; next }
    in_cmd && $1 == "sdk" { print $2; exit }
    in_cmd && $1 == "cmd" { exit }
  '
}

require_sdk() {
  local bin="$1"
  local sdk major
  if [[ ! -f "$bin" ]]; then
    echo "::error::${bin} is missing"
    return 1
  fi
  sdk="$(sdk_of "$bin")"
  if [[ -z "$sdk" ]]; then
    echo "::error::${bin} has no LC_BUILD_VERSION sdk"
    return 1
  fi
  major="${sdk%%.*}"
  if [[ ! "$major" =~ ^[0-9]+$ ]] || [[ "$major" -lt "$min_major" ]]; then
    echo "::error::${bin} was built with iOS SDK ${sdk}. App Store Connect requires iOS ${min_major} or later."
    return 1
  fi
  echo "${bin} linked with iOS SDK ${sdk}"
}

require_app() {
  local app="$1"
  require_sdk "${app}/Runner"
  require_sdk "${app}/Frameworks/Flutter.framework/Flutter"
}

target="$1"
cleanup_dir=""
trap '[[ -z "$cleanup_dir" ]] || rm -rf "$cleanup_dir"' EXIT
if [[ "$target" == *.ipa ]]; then
  cleanup_dir="$(mktemp -d)"
  unzip -q "$target" -d "$cleanup_dir"
  app=""
  while IFS= read -r -d '' candidate; do
    if [[ -f "${candidate}/Runner" ]]; then
      app="$candidate"
      break
    fi
  done < <(find "$cleanup_dir" -type d -name '*.app' -print0)
  if [[ -z "$app" ]]; then
    echo "::error::${target} has no Payload app with a Runner executable"
    exit 1
  fi
  target="$app"
elif [[ ! -d "$target" ]]; then
  echo "::error::${target} is not a Runner.app directory or an IPA"
  exit 1
fi

require_app "$target"
