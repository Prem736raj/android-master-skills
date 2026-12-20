"""Read-only Android Gradle inventory. Never invokes tools, resolves dependencies or runs builds."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

MAX_BYTES = 256 * 1024
MAX_MODULES = 128
# KSP may use a Kotlin-prefixed version such as 2.0.21-1.0.28.
VERSION = r"[0-9]{1,4}(?:\.[0-9]{1,4}){0,3}(?:-(?:(?:alpha|beta|rc|dev|M)[0-9]{1,3}|[0-9]{1,4}(?:\.[0-9]{1,4}){2}))?"
MODULE = r":?[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}){0,9}"
ANDROID = {
    "com.android.application", "com.android.library", "com.android.dynamic-feature",
    "com.android.test", "com.android.kotlin.multiplatform.library",
}
LABELS = {
    **dict.fromkeys(ANDROID, "AGP"),
    "org.jetbrains.kotlin.android": "Kotlin",
    "org.jetbrains.kotlin.multiplatform": "Kotlin",
    "org.jetbrains.kotlin.plugin.compose": "Compose compiler plugin",
    "com.google.devtools.ksp": "KSP",
    "androidx.compose:compose-bom": "Compose BOM",
    "com.android.tools.build:gradle": "AGP",
}
WRAPPER = ("gradlew", "gradlew.bat", "gradle/wrapper/gradle-wrapper.jar",
           "gradle/wrapper/gradle-wrapper.properties")


def linked(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def project_file(root: Path, name: str) -> Path | None:
    """Only conventional relative paths in a stationary checkout. Reject intermediate links too."""
    path = root
    for part in Path(name).parts:
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        if linked(info):
            raise ValueError("Linked project input. Use a real, stationary checkout.")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Expected a regular project file.")
    return path


def read(root: Path, name: str) -> str | None:
    path = project_file(root, name)
    if path is None:
        return None
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("A project input exceeds 256 KiB.")
    return data.decode("utf-8-sig")


def script(root: Path, stem: str) -> str | None:
    candidates = [read(root, stem + suffix) for suffix in (".gradle.kts", ".gradle")]
    if all(text is not None for text in candidates):
        raise ValueError("Both Kotlin and Groovy scripts exist for the same input. Inspect manually.")
    text = next((text for text in candidates if text is not None), None)
    if text is None:
        return None
    # Preserve quoted URLs while suppressing common comments. This is not a DSL parser.
    tokens = r'''("[^"\n]*"|'[^'\n]*')|//[^\n]*|/\*.*?(?:\*/|\Z)'''
    return re.sub(tokens, lambda match: match[1] or "\n", text, flags=re.S)


def projects(settings: str) -> list[str]:
    result = {":"}
    for group in re.finditer(r"\binclude\b\s*(?:\(([^)]*)\)|([^\n;]+))", settings):
        for match in re.finditer(r"""['"]([^'"]*)['"]""", group[1] or group[2] or ""):
            name = match[1]
            if not re.fullmatch(MODULE, name) or any(p.endswith(".") for p in name.split(":")):
                raise ValueError("Unsupported module path. Inspect settings manually.")
            result.add(":" + name.lstrip(":"))
            if len(result) > MAX_MODULES + 1:
                raise ValueError("More than 128 included projects. Inspect settings manually.")
    return sorted(result)


def catalog(text: str) -> dict[str, tuple[str, str | None]]:
    """Recognize common one-line entries without a TOML dependency on Python 3.10."""
    sections = {}
    section = ""
    for line in text.splitlines():
        line = line.partition("#")[0].strip()
        if line.startswith("["):
            section = line
        elif "=" in line:
            key, value = line.split("=", 1)
            sections.setdefault(section, {})[key.strip()] = value.strip()
    aliases = {}
    for section, attr, prefix in (("[plugins]", "id", "libs.plugins."), ("[libraries]", "module", "libs.")):
        for key, value in sections.get(section, {}).items():
            target = re.search(rf"""\b{attr}\s*=\s*['"]([^'"]+)['"]""", value)
            if not target or target[1] not in LABELS:
                continue
            ref = re.search(r"""\bversion\.ref\s*=\s*['"]([^'"]+)['"]""", value)
            if ref:
                value = "version = " + sections.get("[versions]", {}).get(ref[1], "")
            version = re.search(rf"""\bversion\s*=\s*['"]({VERSION})['"]""", value)
            aliases[prefix + re.sub("[-_]", ".", key)] = target[1], version[1] if version else None
    return aliases


def declarations(text: str, aliases: dict, versions: dict) -> list[str]:
    plugins = set()

    def add(target, version, applied=True):
        if target in ANDROID and applied:
            plugins.add(target)
        if target in LABELS and version:
            versions.setdefault(LABELS[target], set()).add(version)

    for item in re.finditer(
        rf"""(?:\bid\b|\bapply\s+plugin:|(\bkotlin\b))\s*(?:\(\s*)?['"]([\w.-]+)['"](?:\s*\))?"""
        rf"""(?:\s*version\s*(?:\(\s*)?['"]({VERSION})['"](?:\s*\))?)?(\s*apply\s*(?:\(\s*)?false\b)?""", text
    ):
        target = "org.jetbrains.kotlin." + item[2] if item[1] else item[2]
        add(target, item[3], not item[4])
    for item in re.finditer(r"\b(libs\.[\w.]+)(?:\s*\))?(\s*apply\s*(?:\(\s*)?false\b)?", text):
        if item[1] in aliases:
            add(*aliases[item[1]], applied=not item[2])
    for item in re.finditer(rf"""['"]([\w.-]+:[\w.-]+):({VERSION})['"]""", text):
        add(item[1], item[2])
    return sorted(plugins)


def host(requested: set[int]) -> dict:
    # Only consult absolute, host-provided paths. Never dereference SDK paths from a project.
    def directory(key):
        folder = Path(os.environ.get(key, ""))
        return folder if folder.is_absolute() and folder.is_dir() else None

    def present(folder, name):
        if not folder:
            return False
        extensions = (".exe", ".cmd", ".bat") if os.name == "nt" else ("",)
        return any((folder / (name + ext)).is_file() for ext in extensions)

    java = directory("JAVA_HOME")
    sdk = directory("ANDROID_HOME") or directory("ANDROID_SDK_ROOT")
    sdk_source = "environment" if sdk else None
    if not sdk:
        if os.name == "nt":
            base, suffix = directory("LOCALAPPDATA"), "Android/Sdk"
        else:
            base = directory("HOME")
            suffix = "Library/Android/sdk" if sys.platform == "darwin" else "Android/Sdk"
        if base and (base / suffix).is_dir():
            sdk = base / suffix
            sdk_source = "default location"
    path = [Path(entry) for entry in os.get_exec_path() if Path(entry).is_absolute()]
    tools = {name: any(present(folder, name) for folder in path)
             for name in ("java", "javac", "android", "adb", "emulator", "sdkmanager")}
    if java:
        for name in ("java", "javac"):
            tools[name] |= present(java / "bin", name)
    if sdk:
        for name, subdir in (("adb", "platform-tools"), ("emulator", "emulator"),
                             ("sdkmanager", "cmdline-tools/latest/bin")):
            tools[name] |= present(sdk / subdir, name)
    jars = {str(level): (sdk / "platforms" / f"android-{level}" / "android.jar").is_file()
            for level in sorted(requested)} if sdk else {}
    return {"sdkSource": sdk_source, "requestedPlatformJars": jars,
            "javaHomeDirectory": bool(java), "toolFiles": tools}


def inspect(root: Path) -> dict:
    info = root.lstat()
    if linked(info) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("Provide a real Gradle project directory.")
    settings = script(root, "settings")
    root_script = script(root, "build")
    if settings is None and root_script is None:
        raise ValueError("No Gradle settings or build script at this root.")
    aliases = catalog(read(root, "gradle/libs.versions.toml") or "")
    versions = {}
    modules = []
    notes = []
    settings = settings or ""
    declarations(settings, aliases, versions)
    if re.search(r"\b(?:projectDir|includeBuild|includeFlat)\b", settings):
        notes.append("Custom paths or included builds detected. Check settings manually.")
    for name in projects(settings):
        stem = name[1:].replace(":", "/") + "/build"
        text = root_script if name == ":" else script(root, stem)
        if text is None:
            if name != ":":
                notes.append(f"{name} has no standard build script. Check settings and convention plugins.")
            continue
        plugins = declarations(text, aliases, versions)
        if not plugins and not re.search(r"\bandroid(?:Library|Target)?\s*\{", text):
            continue
        sdk = {}
        for key in ("compileSdk", "minSdk", "targetSdk"):
            numbers = re.findall(rf"\b{key}(?:Version)?\b\s*(?:[=(]\s*)?([0-9]{{1,3}})(?=[ \t\r]*(?:[\n;)}}]|\Z))", text)
            if numbers:
                sdk[key] = sorted(set(map(int, numbers)))
        modules.append({"project": name, "plugins": plugins, "declaredSdk": sdk,
                        "discoverTasks": name.rstrip(":") + ":tasks --all"})
    if not modules:
        notes.append("No literal Android module detected. Check plugin aliases and conventions manually.")

    properties = read(root, WRAPPER[-1]) or ""
    dist = re.search(rf"(?m)^[ \t]*distributionUrl\s*=\s*\S*/gradle-({VERSION})-(?:all|bin)\.zip\s*$", properties)
    missing = [name for name in WRAPPER if project_file(root, name) is None]
    if missing or not dist:
        notes.append("Check missing wrapper files or an unrecognized Gradle distribution before building.")
    environment = host({level for item in modules for level in item["declaredSdk"].get("compileSdk", [])})
    if not environment["sdkSource"]:
        notes.append("No SDK directory detected. Check Android Studio or sdk.dir locally.")
    for level, found in environment["requestedPlatformJars"].items():
        if not found:
            notes.append(f"android-{level}/android.jar absent from detected SDK. Confirm Gradle's actual SDK.")
    if not environment["toolFiles"]["javac"]:
        notes.append("Check the Gradle JDK. No javac file found via JAVA_HOME or PATH.")
    return {
        "scope": "Static hints only. No dependency resolution, executable validation, device or build checks.",
        "wrapper": {"gradle": dist[1] if dist else None, "missing": missing},
        "declaredVersions": {label: sorted(values) for label, values in sorted(versions.items())},
        "androidCandidates": modules, "host": environment, "notes": notes,
        "next": "Confirm wrapper trust and variant. Discover module tasks, then select compile, test or lint for the affected variant.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Gradle project directory")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON")
    args = parser.parse_args()
    try:
        report = inspect(args.root)
    except (OSError, UnicodeError):
        print("Cannot read project inputs. Check paths, permissions and UTF-8 encoding.", file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(report["scope"])
        wrapper = report["wrapper"]
        print("Gradle", wrapper["gradle"] or "unknown", "| Missing wrapper files", ", ".join(wrapper["missing"]) or "none")
        for label, versions in report["declaredVersions"].items():
            print(label, ", ".join(versions))
        for module in report["androidCandidates"]:
            print(module["project"], ", ".join(module["plugins"]) or "Android DSL",
                  json.dumps(module["declaredSdk"]), "| Discover", module["discoverTasks"])
        print("SDK", report["host"]["sdkSource"] or "unknown", "| Requested platform jars", json.dumps(report["host"]["requestedPlatformJars"]))
        print("Tool files found", ", ".join(k for k, found in report["host"]["toolFiles"].items() if found) or "none")
        for note in report["notes"]:
            print("-", note)
        print(report["next"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
