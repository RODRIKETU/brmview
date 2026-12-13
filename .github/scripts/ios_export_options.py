#!/usr/bin/env python3
"""Write a manual App Store exportOptions.plist from a decoded profile.

The profile's display name is ignored. provisioningProfiles maps
com.digmidia.brmview to the profile UUID, so export does not depend on the
name shown in the Apple Developer portal.
"""

import argparse
import plistlib
import re
import sys
from pathlib import Path

TEAM_ID = "2U7T8MDLFJ"
BUNDLE_ID = "com.digmidia.brmview"
_UUID = re.compile(
    r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$"
)
_ENV_VALUE = re.compile(r"^[A-Za-z0-9.-]+$")
_EXPORT_METHODS = ("app-store", "app-store-connect")


def export_method_for_xcode(version):
    numbers = []
    for part in version.strip().split("."):
        if not part.isdigit():
            break
        numbers.append(int(part))
    major = numbers[0] if numbers else 0
    minor = numbers[1] if len(numbers) > 1 else 0
    if (major, minor) >= (15, 4):
        return "app-store-connect"
    return "app-store"


def profile_signing(profile):
    teams = profile.get("TeamIdentifier") or []
    if len(teams) != 1 or not isinstance(teams[0], str):
        raise ValueError("provisioning profile must contain one TeamIdentifier")
    team = teams[0]
    uuid = profile.get("UUID")
    if not isinstance(uuid, str) or _UUID.fullmatch(uuid) is None:
        raise ValueError("provisioning profile UUID is missing")
    entitlements = profile.get("Entitlements") or {}
    app_id = entitlements.get("application-identifier")
    prefix = team + "."
    if not isinstance(app_id, str) or not app_id.startswith(prefix):
        raise ValueError(
            "provisioning profile application-identifier does not match its team"
        )
    bundle = app_id[len(prefix) :]
    if team != TEAM_ID:
        raise ValueError(f"provisioning profile team {team} is not {TEAM_ID}")
    if bundle != BUNDLE_ID:
        raise ValueError(
            f"provisioning profile bundle id {bundle} is not {BUNDLE_ID}"
        )
    for value in (team, bundle, uuid):
        if _ENV_VALUE.fullmatch(value) is None:
            raise ValueError("provisioning profile has an unexpected signing value")
    return team, bundle, uuid


def export_options(team, bundle, uuid, method):
    if method not in _EXPORT_METHODS:
        raise ValueError(f"unsupported export method {method}")
    return {
        "method": method,
        "signingStyle": "manual",
        "teamID": team,
        "uploadSymbols": False,
        "provisioningProfiles": {bundle: uuid},
    }


def signing_env(team, bundle, uuid):
    return (
        f"IOS_TEAM_ID={team}\n"
        f"IOS_BUNDLE_ID={bundle}\n"
        f"IOS_PROFILE_UUID={uuid}\n"
    )


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--xcode-version")
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--method")
    parser.add_argument("--write-env", type=Path)
    args = parser.parse_args(argv)
    if args.profile is None:
        if not args.xcode_version:
            parser.error("--profile is required")
        print(export_method_for_xcode(args.xcode_version))
        return 0
    if args.output is None or not args.method:
        parser.error("--output and --method are required")
    with args.profile.open("rb") as handle:
        profile = plistlib.load(handle)
    team, bundle, uuid = profile_signing(profile)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("wb") as handle:
        plistlib.dump(export_options(team, bundle, uuid, args.method), handle)
    if args.write_env is not None:
        args.write_env.write_text(signing_env(team, bundle, uuid), encoding="utf-8")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValueError as error:
        print(f"::error::{error}", file=sys.stderr)
        raise SystemExit(1)
