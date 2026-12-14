#!/usr/bin/env python3
"""The ad-hoc macOS signer must use one signature and no hardened runtime."""

import os
import stat
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "sign-macos-adhoc.sh"
DEV_ID_SCRIPT = Path(__file__).resolve().parent / "sign-macos-app.sh"


class AdhocMacOSSignTests(unittest.TestCase):
    def test_signs_inside_out_without_hardened_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "BRMView.app"
            framework = app / "Contents" / "Frameworks" / "FlutterMacOS.framework"
            framework.mkdir(parents=True)
            (framework / "FlutterMacOS").write_bytes(b"framework")
            (app / "Contents" / "Frameworks" / "libhelper.dylib").write_bytes(b"dylib")
            macos = app / "Contents" / "MacOS"
            macos.mkdir()
            (macos / "BRMView").write_bytes(b"main")
            (macos / "service").write_bytes(b"service")
            bin_dir = root / "bin"
            bin_dir.mkdir()
            log = root / "codesign.log"
            (bin_dir / "file").write_text(
                textwrap.dedent(
                    """\
                    #!/bin/sh
                    echo 'Mach-O 64-bit executable'
                    """
                )
            )
            (bin_dir / "codesign").write_text(
                textwrap.dedent(
                    f"""\
                    #!/bin/sh
                    printf '%s\\n' "$*" >> {log}
                    if [ "$1" = "-dvvv" ]; then
                      echo 'Signature=adhoc'
                      echo 'CodeDirectory v=20400 size=1 flags=0x2(adhoc) hashes=1'
                      echo 'TeamIdentifier=not set'
                    fi
                    exit 0
                    """
                )
            )
            for tool in ("file", "codesign"):
                path = bin_dir / tool
                path.chmod(path.stat().st_mode | stat.S_IEXEC)
            env = os.environ.copy()
            env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
            subprocess.run(
                ["bash", str(SCRIPT), str(app)],
                check=True,
                env=env,
                cwd=tmp,
            )
            lines = [line for line in log.read_text().splitlines() if line]
        signed = [line for line in lines if line.startswith("--force")]
        self.assertGreaterEqual(len(signed), 5)
        for line in signed:
            self.assertIn("--sign -", line)
            self.assertNotIn("--options", line)
            self.assertNotIn("runtime", line)
            self.assertIn("--preserve-metadata=entitlements", line)
        bundle_at = next(
            i for i, line in enumerate(signed) if line.endswith("FlutterMacOS.framework")
        )
        binary_at = next(
            i
            for i, line in enumerate(signed)
            if line.endswith("FlutterMacOS.framework/FlutterMacOS")
        )
        service_at = next(i for i, line in enumerate(signed) if line.endswith("/service"))
        app_at = next(i for i, line in enumerate(signed) if line.endswith("BRMView.app"))
        dylib_at = next(i for i, line in enumerate(signed) if line.endswith("libhelper.dylib"))
        self.assertLess(binary_at, bundle_at)
        self.assertLess(dylib_at, app_at)
        self.assertLess(bundle_at, service_at)
        self.assertLess(service_at, app_at)
        self.assertEqual(app_at, len(signed) - 1)
        verify = next(line for line in lines if line.startswith("--verify"))
        self.assertIn("--deep", verify)
        self.assertIn("--strict", verify)

    def test_developer_id_script_still_requests_hardened_runtime(self):
        text = DEV_ID_SCRIPT.read_text()
        self.assertIn("--options runtime", text)
        self.assertIn("--timestamp", text)


if __name__ == "__main__":
    unittest.main()
