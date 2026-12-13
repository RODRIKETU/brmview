#!/usr/bin/env bash
# Archive and export an App Store IPA with manual signing only.
#
# Flutter 3.24's `flutter build ipa` always passes -allowProvisioningUpdates
# and -allowProvisioningDeviceRegistration when it exports. Those flags make
# Xcode sign automatically and conflict with signingStyle=manual plus a
# distribution profile installed on the runner. This script passes neither
# flag, and it does not set CODE_SIGN_STYLE=Automatic.

set -euo pipefail

if [[ $# -ne 6 ]]; then
  echo "usage: ios-signed-export.sh <ios-dir> <archive> <export-dir> <export-plist> <team-id> <profile-uuid>" >&2
  exit 2
fi

ios_dir=$1
archive_path=$2
export_path=$3
export_options=$4
team_id=$5
profile_uuid=$6

cd "$ios_dir"

xcodebuild \
  -workspace Runner.xcworkspace \
  -scheme Runner \
  -configuration Release \
  -sdk iphoneos \
  -destination "generic/platform=iOS" \
  -archivePath "$archive_path" \
  archive \
  CODE_SIGN_STYLE=Manual \
  "DEVELOPMENT_TEAM=${team_id}" \
  "CODE_SIGN_IDENTITY=Apple Distribution" \
  "CODE_SIGN_IDENTITY[sdk=iphoneos*]=Apple Distribution" \
  "PROVISIONING_PROFILE_SPECIFIER=${profile_uuid}" \
  CODE_SIGNING_ALLOWED=YES \
  CODE_SIGNING_REQUIRED=YES

rm -rf "$export_path"
mkdir -p "$export_path"

xcodebuild \
  -exportArchive \
  -archivePath "$archive_path" \
  -exportPath "$export_path" \
  -exportOptionsPlist "$export_options"

shopt -s nullglob
ipas=("$export_path"/*.ipa)
if [[ ${#ipas[@]} -eq 0 ]]; then
  echo "::error::Signed export produced no IPA" >&2
  exit 1
fi
