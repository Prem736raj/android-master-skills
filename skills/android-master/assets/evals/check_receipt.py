"""Smoke ONLY this fixture's installed APK through Android CLI layout and ADB input."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

PACKAGE = "dev.androidmaster.eval"
STATES = {"seed": "Receipt unavailable", "fixed": "Receipt: USD 12.50"}


def read_layout(command, android: str, serial: str) -> list:
    """Separate diagnostic output from UI data and never reuse a previous observation."""
    with tempfile.TemporaryDirectory(prefix="receipt-layout-") as folder:
        path = Path(folder) / "layout.json"
        command([android, "layout", "--device=" + serial, "--output=" + str(path)])
        with path.open("rb") as stream:
            data = stream.read(1_000_001)
    if len(data) > 1_000_000:
        raise RuntimeError("Unexpectedly large fixture UI hierarchy")
    windows = json.loads(data)
    if not isinstance(windows, list):
        raise RuntimeError("Unsupported Android CLI layout output; inspect current help")
    return windows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--android", default="android", help="Installed Android CLI executable")
    parser.add_argument("--serial", required=True, help="Dedicated test emulator/device")
    parser.add_argument("--apk", required=True, type=Path, help="Trusted APK built from this receipt fixture only")
    parser.add_argument("--expect", required=True, choices=STATES)
    args = parser.parse_args()
    def command(items: list[str]) -> bytes:
        result = subprocess.run(items, capture_output=True, timeout=30)
        if result.returncode:
            detail = (result.stderr + result.stdout).decode("utf-8", errors="replace")[:1000]
            raise RuntimeError(f"Command failed ({result.returncode}): {items[0]}: {detail}")
        return result.stdout

    def adb(*items: str) -> bytes:
        return command([args.adb, "-s", args.serial, *items])

    def tree():
        windows = read_layout(command, args.android, args.serial)

        def flatten(node):
            yield node
            for child in node.get("children", []):
                yield from flatten(child)

        return [node for window in windows
                if window.get("type") == "APPLICATION" and window.get("window-title") == "Android Master Eval" and window.get("active")
                for top in window.get("content", []) for node in flatten(top)]

    def wait_for(text):
        deadline = time.monotonic() + 45
        while True:
            current = tree()
            for node in current:
                if text in (node.get("text"), node.get("content-desc")):
                    return node, current
            if text in STATES.values():
                opposite = [node.get("text") for node in current
                            if node.get("text") in STATES.values() and node.get("text") != text]
                if opposite:
                    raise AssertionError(f"Expected {text!r}; observed {opposite!r}")
            if time.monotonic() >= deadline:
                seen = sorted({node.get("text", "") for node in current if node.get("text")})
                raise AssertionError(f"Expected {text!r}; observed {seen!r}")
            time.sleep(0.25)

    try:
        apk_hash = hashlib.sha256(args.apk.read_bytes()).hexdigest()
        installed = adb("install", "-r", "-t", str(args.apk))
        if b"Success" not in installed:
            raise RuntimeError("APK installation did not report success")
        adb("shell", "am", "force-stop", PACKAGE)
        adb("shell", "am", "start", "-W", "-n", PACKAGE + "/.MainActivity")
        button, initial = wait_for("Format receipt")
        if any(node.get("text") in STATES.values() for node in initial):
            raise AssertionError("Receipt was already displayed before Format receipt was activated")
        bounds = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", button.get("bounds", ""))
        if not bounds:
            raise RuntimeError("Receipt button has invalid bounds")
        left, top, right, bottom = map(int, bounds.groups())
        if right <= left or bottom <= top:
            raise RuntimeError("Receipt button is not reachable")
        adb("shell", "input", "tap", str((left + right) // 2), str((top + bottom) // 2))
        observed, _ = wait_for(STATES[args.expect])
        print(json.dumps({"package": PACKAGE, "serial": args.serial, "apkSha256": apk_hash,
                          "expectedStateObserved": True, "observed": observed.get("text") or observed.get("content-desc"),
                          "receiptAcceptancePassed": args.expect == "fixed",
                          "scope": "Installed APK receipt behavior only; no visual-quality or accessibility grade"}))
        return 0
    except AssertionError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError, TypeError, AttributeError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
