#!/usr/bin/env bash
# Archive and export an App Store IPA with manual signing only.
#
# Flutter 3.24's `flutter build ipa` always passes -allowProvisioningUpdates
# and -allowProvisioningDeviceRegistration when it exports. Those flags make
# Xcode sign automatically and conflict with signingStyle=manual plus a
# distribution profile installed on the runner. This script passes neither
# flag, and it does not set CODE_SIGN_STYLE=Automatic.
#
# Manual signing is written to Flutter/Signing.xcconfig, included only by the
# Runner Release configuration. Command-line build settings apply to every
# target in the workspace, so PROVISIONING_PROFILE / PROVISIONING_PROFILE_SPECIFIER
# on the xcodebuild archive line are rejected by Pods targets. The
# sdk-conditional identity cannot be passed on that line either: xcodebuild
# splits on the first '=' and the identity becomes 'iphoneos*]=Apple Distribution'.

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

if ! grep -q 'Signing\.xcconfig' Flutter/Release.xcconfig; then
  echo "::error::Flutter/Release.xcconfig must include Signing.xcconfig" >&2
  exit 1
fi

# Release.xcconfig is also the Profile base config. Drop the file on exit so a
# failed archive does not leave distribution signing on the next device build.
signing_xcconfig="${ios_dir}/Flutter/Signing.xcconfig"
trap 'rm -f "$signing_xcconfig"' EXIT

cat > "$signing_xcconfig" <<EOF
CODE_SIGN_STYLE=Manual
DEVELOPMENT_TEAM=${team_id}
CODE_SIGN_IDENTITY=Apple Distribution
CODE_SIGN_IDENTITY[sdk=iphoneos*]=Apple Distribution
PROVISIONING_PROFILE_SPECIFIER=${profile_uuid}
CODE_SIGNING_ALLOWED=YES
CODE_SIGNING_REQUIRED=YES
EOF

xcodebuild \
  -workspace Runner.xcworkspace \
  -scheme Runner \
  -configuration Release \
  -sdk iphoneos \
  -destination "generic/platform=iOS" \
  -archivePath "$archive_path" \
  archive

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
