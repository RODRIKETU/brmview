import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parents[1]
sys.path.insert(0, str(SCRIPTS))

import ios_export_options as export_options  # noqa: E402


def profile(name="Some Other Display Name", team="2U7T8MDLFJ", bundle="com.digmidia.brmview"):
    return {
        "Name": name,
        "UUID": "AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE",
        "TeamIdentifier": [team],
        "Entitlements": {"application-identifier": f"{team}.{bundle}"},
    }


class IosExportOptionsTests(unittest.TestCase):
    def test_profile_uuid_is_used_instead_of_display_name(self):
        team, bundle, uuid = export_options.profile_signing(
            profile(name='Store Profile "prod"')
        )
        options = export_options.export_options(team, bundle, uuid, "app-store-connect")
        self.assertEqual(options["signingStyle"], "manual")
        self.assertEqual(options["teamID"], "2U7T8MDLFJ")
        self.assertEqual(options["provisioningProfiles"], {bundle: uuid})
        self.assertNotIn("Store Profile", str(options))
        self.assertNotIn("brmview-ios-app-store", str(options))

    def test_rejects_other_team_or_bundle(self):
        with self.assertRaises(ValueError):
            export_options.profile_signing(profile(team="HZF9JMC8YN"))
        with self.assertRaises(ValueError):
            export_options.profile_signing(profile(bundle="com.example.app"))

    def test_export_method_follows_xcode_version(self):
        self.assertEqual(export_options.export_method_for_xcode("15.3"), "app-store")
        self.assertEqual(
            export_options.export_method_for_xcode("15.4"), "app-store-connect"
        )
        self.assertEqual(
            export_options.export_method_for_xcode("16.2"), "app-store-connect"
        )

    def test_cli_writes_plist_and_env_without_the_profile_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            decoded = root / "profile.plist"
            out = root / "exportOptions.plist"
            env = root / "signing.env"
            with decoded.open("wb") as handle:
                plistlib.dump(profile(name="Not Used"), handle)
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "ios_export_options.py"),
                    "--profile",
                    str(decoded),
                    "--output",
                    str(out),
                    "--method",
                    "app-store",
                    "--write-env",
                    str(env),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.stdout, "")
            written = plistlib.loads(out.read_bytes())
            self.assertEqual(
                written["provisioningProfiles"]["com.digmidia.brmview"],
                "AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE",
            )
            self.assertEqual(written["teamID"], "2U7T8MDLFJ")
            self.assertEqual(written["signingStyle"], "manual")
            self.assertNotIn("Not Used", out.read_text(encoding="utf-8"))
            self.assertEqual(
                env.read_text(encoding="utf-8"),
                "IOS_TEAM_ID=2U7T8MDLFJ\n"
                "IOS_BUNDLE_ID=com.digmidia.brmview\n"
                "IOS_PROFILE_UUID=AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE\n",
            )

    def test_projects_and_workflow_use_manual_distribution_signing(self):
        ios = (ROOT / "flutter/ios/Runner.xcodeproj/project.pbxproj").read_text(
            encoding="utf-8"
        )
        macos = (ROOT / "flutter/macos/Runner.xcodeproj/project.pbxproj").read_text(
            encoding="utf-8"
        )
        workflow = (ROOT / ".github/workflows/flutter-build.yml").read_text(
            encoding="utf-8"
        )
        signed_export = "\n".join(
            line
            for line in (SCRIPTS / "ios-signed-export.sh")
            .read_text(encoding="utf-8")
            .splitlines()
            if not line.lstrip().startswith("#")
        )
        plist = plistlib.loads(
            (ROOT / "flutter/ios/exportOptions.plist").read_bytes()
        )
        for project in (ios, macos):
            self.assertNotIn("HZF9JMC8YN", project)
            self.assertIn("DEVELOPMENT_TEAM = 2U7T8MDLFJ;", project)
        self.assertIn("PRODUCT_BUNDLE_IDENTIFIER = com.digmidia.brmview;", ios)
        self.assertEqual(plist["teamID"], "2U7T8MDLFJ")
        self.assertEqual(plist["signingStyle"], "manual")
        self.assertIn("com.digmidia.brmview", plist["provisioningProfiles"])
        self.assertNotIn("brmview-ios-app-store", plist["provisioningProfiles"].values())
        self.assertNotIn("HZF9JMC8YN", workflow)
        self.assertNotIn("flutter build ipa", workflow)
        self.assertIn("flutter build ios --release --no-codesign", workflow)
        self.assertIn("ios-signed-export.sh", workflow)
        self.assertNotIn("-allowProvisioningUpdates", signed_export)
        self.assertNotIn("-allowProvisioningDeviceRegistration", signed_export)
        self.assertNotIn("CODE_SIGN_STYLE=Automatic", signed_export)
        self.assertIn("CODE_SIGN_STYLE=Manual", signed_export)
        commands = signed_export.split("xcodebuild")
        self.assertEqual(len(commands), 3)
        runner_signing, archive_invocation = commands[0], commands[1]
        self.assertIn("archive", archive_invocation)
        self.assertNotIn("PROVISIONING_PROFILE", archive_invocation)
        self.assertNotIn("CODE_SIGN_STYLE", archive_invocation)
        self.assertNotIn("CODE_SIGN_IDENTITY", archive_invocation)
        self.assertNotIn("CODE_SIGNING_ALLOWED", archive_invocation)
        self.assertIn("Flutter/Signing.xcconfig", runner_signing)
        cd_at = runner_signing.index('cd "$ios_dir"')
        path_at = runner_signing.index(
            'signing_xcconfig="${PWD}/Flutter/Signing.xcconfig"'
        )
        self.assertLess(cd_at, path_at)
        self.assertNotIn('signing_xcconfig="${ios_dir}/Flutter/Signing.xcconfig"', runner_signing)
        trap_at = runner_signing.index("trap 'rm -f \"$signing_xcconfig\"' EXIT")
        write_at = runner_signing.index('cat > "$signing_xcconfig"')
        self.assertLess(trap_at, write_at)
        self.assertIn("CODE_SIGN_STYLE=Manual", runner_signing)
        self.assertIn("CODE_SIGN_IDENTITY=Apple Distribution", runner_signing)
        self.assertIn(
            "CODE_SIGN_IDENTITY[sdk=iphoneos*]=Apple Distribution",
            runner_signing,
        )
        self.assertIn("PROVISIONING_PROFILE_SPECIFIER=${profile_uuid}", runner_signing)
        release_xcconfig = (
            ROOT / "flutter/ios/Flutter/Release.xcconfig"
        ).read_text(encoding="utf-8")
        self.assertIn('#include? "Signing.xcconfig"', release_xcconfig)
        podfile = (ROOT / "flutter/ios/Podfile").read_text(encoding="utf-8")
        self.assertIn("config.build_settings['PROVISIONING_PROFILE_SPECIFIER'] = ''", podfile)
        self.assertIn("config.build_settings['PROVISIONING_PROFILE'] = ''", podfile)
        self.assertIn("config.build_settings['CODE_SIGNING_ALLOWED'] = 'NO'", podfile)
        entitlements = (ROOT / "flutter/ios/Runner/Runner.entitlements").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("aps-environment", entitlements)
        self.assertNotIn("com.apple.developer.networking.wifi-info", entitlements)


if __name__ == "__main__":
    unittest.main()
