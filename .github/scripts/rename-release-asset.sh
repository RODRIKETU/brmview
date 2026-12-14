#!/usr/bin/env bash
# Rodriketu Overcome
# Rename a built installer to
# BRMView-<version>-<build>-<platform>[-<arch>][-<variant>].<ext>
# Version and build come from flutter/pubspec.yaml. An arch of "-" omits
# that segment. --copy leaves the source in place: AppImage and Flatpak
# jobs still download the deb by its original filename.
set -euo pipefail

copy=0
args=()
for arg in "$@"; do
  if [[ "$arg" == "--copy" ]]; then
    copy=1
  else
    args+=("$arg")
  fi
done
if [[ ${#args[@]} -lt 4 || ${#args[@]} -gt 5 ]]; then
  echo "::error::usage: rename-release-asset.sh SRC PLATFORM ARCH EXT [VARIANT] [--copy]" >&2
  exit 1
fi
src="${args[0]}"
platform="${args[1]}"
arch="${args[2]}"
ext="${args[3]}"
variant="${args[4]:-}"

if [[ ! -f "$src" ]]; then
  echo "::error::installer not found: $src" >&2
  exit 1
fi
if [[ -z "$platform" || -z "$ext" ]]; then
  echo "::error::platform and extension are required" >&2
  exit 1
fi

root="$(cd "$(dirname "$0")/../.." && pwd)"
version_line="$(awk '/^version:/ { print $2; exit }' "$root/flutter/pubspec.yaml")"
name="${version_line%%+*}"
build="${version_line#*+}"
if [[ -z "$name" || "$name" == "$version_line" || -z "$build" ]]; then
  echo "::error::flutter/pubspec.yaml version must be name+build (got '${version_line}')" >&2
  exit 1
fi

base="BRMView-${name}-${build}-${platform}"
if [[ "$arch" != "-" ]]; then
  base="${base}-${arch}"
fi
if [[ -n "$variant" ]]; then
  base="${base}-${variant}"
fi
dest="$(dirname "$src")/${base}.${ext}"
if [[ "$src" != "$dest" ]]; then
  if [[ "$copy" -eq 1 ]]; then
    cp -f "$src" "$dest"
  else
    mv "$src" "$dest"
  fi
fi
printf '%s\n' "$dest"
