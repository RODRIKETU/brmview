#!/usr/bin/env bash
# Rodriketu Overcome
# Upload files onto a GitHub release, replacing an asset of the same name.
# softprops/action-gh-release (the pin in flutter-build.yml) has no overwrite
# option. Reusing a prerelease tag then returns 422 already_exists.
set -euo pipefail

tag="${1:?release tag}"
shift
if [[ $# -lt 1 ]]; then
  echo "::error::release-upload.sh needs at least one file" >&2
  exit 1
fi
for file in "$@"; do
  if [[ ! -f "$file" ]]; then
    echo "::error::release asset not found: $file" >&2
    exit 1
  fi
done

repo="${GITHUB_REPOSITORY:?}"
if ! gh release view "$tag" --repo "$repo" >/dev/null 2>&1; then
  # Several jobs can pass the lookup together. The one that loses create
  # continues once the winner's release is visible.
  if ! gh release create "$tag" --repo "$repo" --prerelease --title "$tag" --notes "BRM View"; then
    gh release view "$tag" --repo "$repo" >/dev/null
  fi
fi
gh release upload "$tag" "$@" --repo "$repo" --clobber
