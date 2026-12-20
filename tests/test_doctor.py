"""Portable static project diagnostics. No Android SDK or actual Gradle execution."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "android-master"


class DoctorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "project with spaces"
        self.root.mkdir()
        self.doctor = self.base / "installed" / "scripts" / "android_doctor.py"
        self.doctor.parent.mkdir(parents=True)
        shutil.copyfile(SKILL / "scripts" / self.doctor.name, self.doctor)
        self.env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "TEMP", "TMP") if k in os.environ}
        self.env["PATH"] = str(self.base / "empty")

    def write(self, name, content=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def invoke(self, code=0, plain=False):
        args = [sys.executable, "-I", str(self.doctor), str(self.root)]
        if not plain:
            args.append("--json")
        proc = subprocess.run(args, cwd=self.base, env=self.env, text=True, capture_output=True, timeout=10)
        self.assertEqual(code, proc.returncode, proc.stderr)
        for marker in ("HIDDEN_TOKEN", str(self.base), "Traceback"):
            self.assertNotIn(marker, proc.stdout + proc.stderr)
        if code:
            self.assertEqual("", proc.stdout)
            self.assertTrue(proc.stderr)
            return proc.stderr
        self.assertFalse(proc.stderr)
        return proc.stdout if plain else json.loads(proc.stdout)

    def test_compose_fixture_tool_presence_and_sensitive_inputs(self):
        common = SKILL / "assets/evals/common"
        for source, destination in [
            ("settings.gradle.kts", "settings.gradle.kts"),
            ("build.gradle.kts", "build.gradle.kts"),
            ("app.build.gradle.kts", "app/build.gradle.kts"),
        ]:
            self.write(destination, (common / source).read_text(encoding="utf-8"))
        self.write("gradle/wrapper/gradle-wrapper.properties",
                   "distributionUrl=https://user:HIDDEN_TOKEN@mirror/gradle-9.3.1-all.zip\n")
        self.write("gradle/wrapper/gradle-wrapper.jar", "stub")
        self.write("gradlew.bat", "@echo HIDDEN_TOKEN > ran.txt\n")
        self.write("gradlew", "#!/bin/sh\necho HIDDEN_TOKEN > ran.txt\n").chmod(0o755)
        self.write("gradle.properties", "password=HIDDEN_TOKEN\n")
        self.write("local.properties", "sdk.dir=HIDDEN_TOKEN\n").write_bytes(b"\xff")
        self.env.update(ANDROID_HOME=str(self.base / "sdk"), JAVA_HOME=str(self.base / "java"))
        ext = ".exe" if os.name == "nt" else ""
        for rel in ("sdk/platform-tools/adb" + ext, "java/bin/javac" + ext, "sdk/platforms/android-36/android.jar"):
            tool = self.base / rel
            tool.parent.mkdir(parents=True, exist_ok=True)
            tool.write_text("HIDDEN_TOKEN", encoding="utf-8")
        before = {p: p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        report = self.invoke()
        self.assertEqual({"gradle": "9.3.1", "missing": []}, report["wrapper"])
        self.assertEqual({"AGP": ["9.0.1"], "Compose compiler plugin": ["2.3.20"],
                          "Compose BOM": ["2026.03.01"]}, report["declaredVersions"])
        module, = report["androidCandidates"]
        self.assertEqual(":app:tasks --all", module["discoverTasks"])
        self.assertEqual({"compileSdk": [36], "minSdk": [23], "targetSdk": [36]}, module["declaredSdk"])
        self.assertEqual({"36": True}, report["host"]["requestedPlatformJars"])
        self.assertTrue(report["host"]["toolFiles"]["javac"])
        self.assertTrue(report["host"]["toolFiles"]["adb"])
        self.assertFalse(report["host"]["toolFiles"]["android"])
        self.assertIn(":app:tasks --all", self.invoke(plain=True))
        self.assertEqual(before, {p: p.read_bytes() for p in self.base.rglob("*") if p.is_file()})

    def test_mixed_gradle_nested_module_and_catalog(self):
        self.write("settings.gradle", "include ':feature:feed', ':backend'\n// include ':unused'\n")
        self.write("gradle/libs.versions.toml", '''
[versions]
agp = "9.0.1"
irrelevant = "HIDDEN_TOKEN"
[plugins]
android-library = { id = "com.android.library", version.ref = "agp" }
unused = { id = "org.jetbrains.kotlin.android", version = "2.1.0" }
[libraries]
compose-bom = { module = "androidx.compose:compose-bom", version = "2026.03.01" }
''')
        self.write("build.gradle.kts", "plugins { alias(libs.plugins.android.library) apply false }")
        self.write("feature/feed/build.gradle", """
plugins { alias(libs.plugins.android.library) }
android {
  compileSdkVersion 35
  // targetSdkVersion 34
  /* minSdkVersion 24 */
  defaultConfig { minSdkVersion 23; targetSdkVersion 35 }
}
dependencies { implementation platform(libs.compose.bom) }
""")
        self.write("backend/build.gradle", "plugins { id 'java' }")
        self.env["ANDROID_SDK_ROOT"] = str(self.base)
        report = self.invoke()
        self.assertEqual({"AGP": ["9.0.1"], "Compose BOM": ["2026.03.01"]}, report["declaredVersions"])
        module, = report["androidCandidates"]
        self.assertEqual(":feature:feed", module["project"])
        self.assertEqual(["com.android.library"], module["plugins"])
        self.assertEqual([35], module["declaredSdk"]["targetSdk"])
        self.assertEqual([23], module["declaredSdk"]["minSdk"])
        self.assertEqual({"35": False}, report["host"]["requestedPlatformJars"])
        self.assertIn("android-35/android.jar", " ".join(report["notes"]))

    def test_single_project_groovy_unknown_compatibility(self):
        self.write("build.gradle", """
buildscript { dependencies { classpath 'com.android.tools.build:gradle:8.8.2' } }
apply plugin: 'com.android.application'
android { compileSdkVersion rootProject.ext.sdk }
""")
        report = self.invoke()
        self.assertEqual({"AGP": ["8.8.2"]}, report["declaredVersions"])
        module, = report["androidCandidates"]
        self.assertEqual(":tasks --all", module["discoverTasks"])
        self.assertFalse(module["declaredSdk"])
        self.assertIn("gradlew", report["wrapper"]["missing"])
        self.assertIsNone(report["host"]["sdkSource"])

    def test_kotlin_dsl_versions_and_dynamic_sdk(self):
        self.write("build.gradle.kts", """
plugins {
    id("com.android.application") version "8.8.2"
    kotlin("android") version "2.0.21"
    kotlin("plugin.compose") version "2.0.21"
    id("com.google.devtools.ksp") version "2.0.21-1.0.28"
}
android {
    compileSdk = 34 + 1
    defaultConfig { minSdkVersion(23) }
}
""")
        report = self.invoke()
        self.assertEqual({"AGP": ["8.8.2"], "Kotlin": ["2.0.21"], "KSP": ["2.0.21-1.0.28"],
                          "Compose compiler plugin": ["2.0.21"]}, report["declaredVersions"])
        self.assertEqual({"minSdk": [23]}, report["androidCandidates"][0]["declaredSdk"])

    def test_default_sdk_and_relative_tool_paths(self):
        self.write("build.gradle", "android { compileSdk 34 }")
        if os.name == "nt":
            self.env["LOCALAPPDATA"] = str(self.base)
            sdk = self.base / "Android/Sdk"
        else:
            self.env["HOME"] = str(self.base)
            sdk = self.base / ("Library/Android/sdk" if sys.platform == "darwin" else "Android/Sdk")
        (sdk / "platforms/android-34").mkdir(parents=True)
        (sdk / "platforms/android-34/android.jar").touch()
        (self.base / ("adb.exe" if os.name == "nt" else "adb")).touch()
        self.env["PATH"] = "."
        report = self.invoke()["host"]
        self.assertEqual("default location", report["sdkSource"])
        self.assertEqual({"34": True}, report["requestedPlatformJars"])
        self.assertFalse(report["toolFiles"]["adb"])

    def test_unsupported_paths_never_followed_or_echoed(self):
        for path in ("../secrets", ":app;echo HIDDEN_TOKEN", "C:/private", ":..:secret", ":x::y"):
            with self.subTest(path=path):
                self.write("settings.gradle.kts", f'include("{path}")')
                self.assertIn("module path", self.invoke(code=2))

    def test_missing_oversized_ambiguous_and_invalid_inputs(self):
        self.assertIn("No Gradle", self.invoke(code=2))
        self.write("build.gradle", " " * (256 * 1024 + 1))
        self.assertIn("256 KiB", self.invoke(code=2))
        self.write("build.gradle").write_bytes(b"\xffHIDDEN_TOKEN")
        self.assertIn("UTF-8", self.invoke(code=2))
        self.write("build.gradle")
        self.write("build.gradle.kts")
        self.assertIn("Both Kotlin and Groovy", self.invoke(code=2))
        self.write("build.gradle").unlink()
        self.write("settings.gradle", "include(" + ",".join(f"':a{i}'" for i in range(129)) + ")")
        self.assertIn("128", self.invoke(code=2))

    def test_unresolved_conventions_are_explicit(self):
        self.write("settings.gradle.kts", 'includeBuild("build-logic")\ninclude(":app")\n')
        self.write("app/build.gradle.kts", 'plugins { id("private.convention.HIDDEN_TOKEN") }')
        report = self.invoke()
        self.assertEqual([], report["androidCandidates"])
        self.assertIn("Custom paths", " ".join(report["notes"]))
        self.assertIn("No literal Android", " ".join(report["notes"]))

    def test_intermediate_symlink_rejected(self):
        self.write("settings.gradle", "include ':feature:feed'\n")
        target = self.base / "external"
        target.mkdir()
        link = self.root / "feature"
        try:
            link.symlink_to(target, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                self.skipTest("Host does not allow directory symlinks")
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
            self.addCleanup(link.rmdir)
        self.assertIn("Linked project", self.invoke(code=2))
