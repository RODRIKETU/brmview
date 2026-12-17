import plistlib
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
MACOS_SOURCE = (REPOSITORY_ROOT / "src/platform/macos.rs").read_text(
    encoding="utf-8"
)
DAEMON_SCRIPT = (
    REPOSITORY_ROOT / "src/platform/privileges_scripts/update.scpt"
).read_text(encoding="utf-8")
MANUAL_SCRIPT = MACOS_SOURCE.split(
    'const PRIVILEGED_UPDATE_BODY: &str = r#"', 1
)[1].split('"#;', 1)[0]


def write_bundle_id(app, bundle_id):
    if bundle_id is None:
        return
    info = app / "Contents/Info.plist"
    info.parent.mkdir(parents=True)
    info.write_bytes(plistlib.dumps({"CFBundleIdentifier": bundle_id}))


class MacosUpdateScriptTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "darwin", "requires macOS AppleScript")
    def test_daemon_update_rejects_stale_ipc_sockets(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            for check in ("check_service", "check_agent"):
                with self.subTest(check=check), socket.socket(
                    socket.AF_UNIX, socket.SOCK_STREAM
                ) as listener:
                    path = str(Path(directory) / check)
                    listener.bind(path)
                    listener.listen(1)
                    script = DAEMON_SCRIPT.split("  set sh to", 1)[0]
                    script += f"  return {check}\nend run\n"
                    script = script.replace("/tmp/RustDesk-service/ipc_service", path)
                    script = script.replace("/tmp/RustDesk-$uid/ipc", path)
                    command = subprocess.check_output(
                        ["osascript", "-e", script, "test", "0", "", ""],
                        text=True,
                        timeout=10,
                    )
                    command = "launchctl() { echo 'state = running'; }; " + command
                    args = ["/bin/sh", "-c", command]
                    self.assertEqual(subprocess.call(args, timeout=10), 0)
                    listener.setblocking(False)
                    with self.assertRaises(BlockingIOError):
                        connection, _ = listener.accept()
                        connection.close()
                    listener.close()
                    self.assertNotEqual(subprocess.call(args, timeout=10), 0)

    @unittest.skipUnless(sys.platform == "darwin", "requires macOS AppleScript")
    def test_manual_update_requires_matching_bundle_identity(self):
        validation = next(
            line for line in MANUAL_SCRIPT.splitlines()
            if "set validate_verified_app" in line
        )
        script = "\n".join([
            "on run {app_bundle, expected_bundle_id}",
            "set app_bundle_q to quoted form of app_bundle",
            'set installed_info_q to quoted form of (app_bundle & "/Contents/Info.plist")',
            "set expected_bundle_id_q to quoted form of expected_bundle_id",
            validation,
            "return validate_verified_app",
            "end run",
        ])
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        bundle_id = "com.carriez.rustdesk"
        cases = (
            ("new", None, bundle_id, 0),
            ("installed", bundle_id, bundle_id, 0),
            ("wrong_candidate", None, "example.other", 1),
            ("wrong_destination", "example.other", bundle_id, 1),
        )
        for name, installed_id, candidate_id, exit_code in cases:
            with self.subTest(case=name):
                installed = root / name / "installed.app"
                candidate = root / name / "candidate.app"
                write_bundle_id(installed, installed_id)
                write_bundle_id(candidate, candidate_id)
                command = subprocess.check_output(
                    ["osascript", "-e", script, str(installed), bundle_id],
                    text=True, timeout=10,
                )
                result = subprocess.run(
                    ["/bin/sh", "-c", 'set -e; verified_app="$1"; ' + command,
                     "update-test", str(candidate)],
                    text=True, capture_output=True, timeout=10,
                )
                self.assertEqual(result.returncode, exit_code, result.stderr)


def rewrite_privilege_template(text, bundle_id, app_name, full_name):
    text = text.replace("com.carriez.RustDesk", full_name)
    if bundle_id:
        text = text.replace("com.carriez.rustdesk", bundle_id)
    scheme = "\u0001scheme\u0001"
    text = text.replace("rustdesk://", scheme)
    text = text.replace("rustdesk", app_name.lower())
    text = text.replace("RustDesk", app_name)
    return text.replace(scheme, "rustdesk://")


class MacosLaunchdNameTests(unittest.TestCase):
    def test_install_scripts_use_org_name_and_keep_legacy_cleanup(self):
        scripts = REPOSITORY_ROOT / "src/platform/privileges_scripts"
        full_name = "br.com.brmbrasil.BRMView"
        bundle_id = "com.digmidia.brmview.desktop"
        for name in ("install.scpt", "uninstall.scpt", "update.scpt", "agent.plist", "daemon.plist"):
            source = (scripts / name).read_text(encoding="utf-8")
            rewritten = rewrite_privilege_template(source, bundle_id, "BRMView", full_name)
            with self.subTest(script=name):
                self.assertNotIn("com.carriez.RustDesk", rewritten)
                self.assertNotIn("com.carriez.rustdesk", rewritten)
                if name != "uninstall.scpt":
                    self.assertIn(full_name, rewritten)
        install = rewrite_privilege_template(
            (scripts / "install.scpt").read_text(encoding="utf-8"),
            bundle_id,
            "BRMView",
            full_name,
        )
        self.assertIn(
            "/Library/LaunchDaemons/br.com.brmbrasil.BRMView_service.plist",
            install,
        )
        self.assertIn(
            "/Library/LaunchAgents/br.com.brmbrasil.BRMView_server.plist",
            install,
        )
        self.assertIn(
            "/var/root/Library/Preferences/br.com.brmbrasil.BRMView/",
            install,
        )
        self.assertIn("com.carriez.BRMView_service.plist", install)
        self.assertIn("com.carriez.BRMView_server.plist", install)
        uninstall = rewrite_privilege_template(
            (scripts / "uninstall.scpt").read_text(encoding="utf-8"),
            bundle_id,
            "BRMView",
            full_name,
        )
        self.assertIn("/bin/rm -f", uninstall)
        self.assertIn("com.carriez.BRMView_service.plist", uninstall)
        update = rewrite_privilege_template(
            (scripts / "update.scpt").read_text(encoding="utf-8"),
            bundle_id,
            "BRMView",
            full_name,
        )
        self.assertIn('set daemon_label to "br.com.brmbrasil.BRMView_service"', update)
        self.assertIn("com.carriez.BRMView_server", update)
        self.assertNotIn(
            '"/Library/LaunchDaemons/com.carriez.{}_service.plist"',
            MACOS_SOURCE,
        )


if __name__ == "__main__":
    unittest.main()
