#!/usr/bin/env python3
"""Deterministic heuristic pre-screening helper for Android/Kotlin/Java/XML/Gradle trees.

CONTRACT & LIMITATIONS:
This tool performs bounded heuristic pre-screening (lexical tokenizing, namespace-aware Expat XML
without DTDs, Java .properties decoding, and structural Gradle candidate checks). It is NOT a
compiler/UAST resolver, AGP variant merger, or security certification gate. Pair findings with
Android Lint (google/android-security-lints), Detekt, slackhq/compose-lints, Gitleaks, and Gradle.

Exit Codes:
  0 — Completed across selected inputs (or PARTIAL_ALLOWED with --allow-oversized-skip); threshold not reached.
  1 — Completed cleanly; findings reached --fail-on-high / --fail-on-medium
      (confirmed findings only unless --fail-unresolved is set; INFO never fails thresholds).
  2 — Invalid CLI args, symlink/reparse root, invalid --base ref, git failure/timeout/conflict,
      missing selected inputs, hidden-index flags in --diff mode, UTF-8/DTD/XML/lexer/unparsed error,
      EMPTY_FULL_SCAN, or INCOMPLETE_COVERAGE.
"""

from __future__ import annotations

import argparse
from bisect import bisect_right
from dataclasses import dataclass
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import xml.parsers.expat as expat


class _DtdRejectedError(Exception):
    """Raised when XML input declares a DOCTYPE/DTD."""


class _PropertiesParseError(Exception):
    """Raised on malformed Java .properties Unicode escapes."""


@dataclass(frozen=True)
class RuleMeta:
    rule_id: str
    severities: tuple[str, ...]
    confidence: str  # "confirmed" or "review"
    scope: str
    opt_in: bool = False


@dataclass(frozen=True)
class Finding:
    severity: str       # HIGH, MEDIUM, INFO
    confidence: str     # confirmed, review
    rule_id: str
    path: str
    line: int | None
    message: str


@dataclass(frozen=True)
class CallSite:
    name: str
    full_args: str
    exec_args: str
    args: tuple[str, ...]
    exec_parts: tuple[str, ...]
    has_trailing_lambda: bool
    line: int
    start_offset: int
    complete: bool


RULE_CATALOG: tuple[RuleMeta, ...] = (
    RuleMeta("SEC_GOOGLE_API_KEY", ("MEDIUM", "INFO"), "review", "raw_text"),
    RuleMeta("SEC_PRIVATE_TOKEN", ("HIGH",), "review", "raw_text"),
    RuleMeta("SEC_DOTENV_SECRET", ("HIGH",), "review", "dotenv_raw"),
    RuleMeta("SEC_PRIVATE_KEY_FILE", ("HIGH", "MEDIUM"), "review", "key_file_or_pem_header"),
    RuleMeta("SEC_HARDCODED_CREDENTIAL", ("HIGH", "MEDIUM"), "review", "raw_text"),
    RuleMeta("SEC_KEYSTORE_PASSWORD", ("HIGH", "INFO"), "review", "raw_text"),
    RuleMeta("SEC_BUILDCONFIG_SECRET", ("MEDIUM",), "review", "gradle_tokens"),
    RuleMeta("SEC_TRUST_ALL_CERT", ("HIGH",), "review", "code_exec"),
    RuleMeta("SEC_KTOR_HTTPS_DOWNGRADE", ("HIGH",), "review", "code_exec"),
    RuleMeta("SEC_WEBVIEW_SSL_PROCEED", ("HIGH",), "review", "code_exec"),
    RuleMeta("SEC_CLEARTEXT_HTTP", ("HIGH",), "review", "xml_expat_ns"),
    RuleMeta("SEC_WEAK_CIPHER", ("HIGH",), "review", "code_calls"),
    RuleMeta("SEC_HARDCODED_KEY_SPEC", ("HIGH", "MEDIUM"), "review", "code_calls"),
    RuleMeta("SEC_INSECURE_RANDOM", ("MEDIUM",), "review", "code_exec"),
    RuleMeta("SEC_WEAK_HASH", ("MEDIUM",), "review", "code_calls"),
    RuleMeta("SEC_WORLD_MODE", ("HIGH",), "review", "code_exec"),
    RuleMeta("SEC_MANIFEST_DEBUGGABLE", ("HIGH",), "review", "xml_expat_ns"),
    RuleMeta("SEC_WILDCARD_URI_GRANT", ("HIGH",), "review", "xml_expat_ns"),
    RuleMeta("SEC_STICKY_BROADCAST", ("HIGH",), "review", "code_exec"),
    RuleMeta("SEC_WEBVIEW_FILE_ACCESS", ("HIGH",), "review", "code_exec"),
    RuleMeta("SEC_WEBVIEW_MIXED_CONTENT", ("HIGH",), "review", "code_exec"),
    RuleMeta("SEC_WEBVIEW_JS_ENABLED", ("MEDIUM",), "review", "code_exec"),
    RuleMeta("SEC_WEBVIEW_JS_BRIDGE", ("MEDIUM",), "review", "code_exec"),
    RuleMeta("WEBVIEW_RENDER_GONE_MISSING", ("MEDIUM",), "review", "code_blocks"),
    RuleMeta("SEC_DEPRECATED_SECURITY_CRYPTO", ("MEDIUM",), "review", "code_exec"),
    RuleMeta("SEC_CALLING_OR_SELF", ("MEDIUM",), "review", "ipc_exec"),
    RuleMeta("SEC_BIOMETRIC_NO_CRYPTO", ("INFO",), "review", "code_calls"),
    RuleMeta("PI_UNSAFE_IMPLICIT_OVERRIDE", ("HIGH",), "review", "code_calls"),
    RuleMeta("PI_CONFLICTING_FLAGS", ("HIGH",), "review", "code_calls"),
    RuleMeta("SEC_PENDING_INTENT_NO_FLAG", ("MEDIUM",), "review", "code_calls"),
    RuleMeta("PI_MUTABLE_IMPLICIT_CANDIDATE", ("MEDIUM",), "review", "code_calls"),
    RuleMeta("PI_MUTABLE_REVIEW", ("INFO",), "review", "code_calls"),
    RuleMeta("PI_MUTABILITY_UNRESOLVED", ("MEDIUM",), "review", "code_calls"),
    RuleMeta("SQL_DYNAMIC_QUERY", ("HIGH", "MEDIUM"), "review", "code_calls"),
    RuleMeta("SQL_CONSTRUCTION_REVIEW", ("MEDIUM",), "review", "code_calls"),
    RuleMeta("SQL_NOT_IN_SUBQUERY", ("MEDIUM",), "review", "code_strings"),
    RuleMeta("SQL_RAW_VACUUM", ("INFO",), "review", "code_calls"),
    RuleMeta("SQL_LOCALTIME_TZ", ("INFO",), "review", "code_strings"),
    RuleMeta("COROUTINE_GLOBAL_SCOPE", ("MEDIUM",), "review", "kotlin_exec"),
    RuleMeta("COROUTINE_RUN_BLOCKING", ("MEDIUM",), "review", "kotlin_exec"),
    RuleMeta("KOTLIN_DOUBLE_BANG", ("MEDIUM",), "confirmed", "kotlin_exec"),
    RuleMeta("ANR_PREFS_COMMIT", ("MEDIUM",), "review", "code_exec"),
    RuleMeta("RELEASE_MINIFY_DISABLED", ("HIGH",), "review", "gradle_direct_build_types"),
    RuleMeta("R8_FULL_MODE_DISABLED", ("HIGH",), "review", "properties_effective"),
    RuleMeta("R8_GLOBAL_DONT_FLAG", ("MEDIUM",), "review", "proguard"),
    RuleMeta("R8_KEEP_COMPOSE_ALL", ("MEDIUM",), "review", "proguard"),
    RuleMeta("SEC_QUERY_ALL_PACKAGES", ("INFO",), "review", "xml_expat_ns"),
    RuleMeta("SEC_ALLOW_BACKUP_REVIEW", ("INFO",), "review", "xml_expat_ns"),
    RuleMeta("COMPOSE_HARDCODED_HEX_COLOR", ("INFO",), "review", "kotlin_exec"),
    RuleMeta("COMPOSE_CLICK_BEFORE_CLIP", ("INFO",), "review", "kotlin_exec"),
    RuleMeta("COMPOSE_ON_GLOBALLY_POS", ("INFO",), "review", "kotlin_exec"),
    RuleMeta("COMPOSE_HALF_SLIDE_DEFAULT", ("INFO",), "review", "kotlin_calls", opt_in=True),
    RuleMeta("COMPOSE_TRANSPARENT_GRADIENT", ("INFO",), "review", "kotlin_calls", opt_in=True),
    RuleMeta("CONFIG_FILE_DELETED_REVIEW", ("INFO",), "review", "git_diff_status"),
)
RULE_BY_ID: dict[str, RuleMeta] = {r.rule_id: r for r in RULE_CATALOG}

AUDIT_SCHEMA_VERSION = "1.6.0"

DEFAULT_SKIP_DIRS = {
    ".git",
    ".gradle",
    ".idea",
    ".kotlin",
    "build",
    "node_modules",
    "__pycache__",
}

CODE_EXTS = {
    ".kt",
    ".kts",
    ".java",
    ".xml",
    ".pro",
    ".keep",
    ".properties",
    ".gradle",
    ".toml",
    ".json",
    ".env",
    ".pem",
    ".key",
    ".p12",
    ".jks",
    ".keystore",
}

BINARY_KEYSTORE_EXTS = {".p12", ".jks", ".keystore"}
TEXT_KEY_EXTS = {".pem", ".key"}

TEST_DIRS = {
    "test",
    "androidtest",
    "commontest",
    "jvmtest",
    "androidhosttest",
    "androiddevicetest",
    "sharedtest",
    "testfixtures",
    "desktoptest",
    "iostest",
    "nativetest",
    "screenshottest",
}
TEST_DIR_PREFIX_RE = re.compile(r"^(?:test|androidtest)[a-z0-9]+$", re.IGNORECASE)
DEBUG_DIR_RE = re.compile(r"^(?:debug|[a-z0-9]+debug)$", re.IGNORECASE)

ANDROID_URI = "http://schemas.android.com/apk/res/android"
DEFAULT_MAX_FILE_BYTES = 2 * 1024 * 1024
SUBPROCESS_TIMEOUT_SECS = 30
EMPTY_TREE_SHA = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

CONFIG_WATCH_EXACT = {
    "AndroidManifest.xml",
    "network_security_config.xml",
    "backup_rules.xml",
    "data_extraction_rules.xml",
    "build.gradle",
    "build.gradle.kts",
    "settings.gradle",
    "settings.gradle.kts",
    "libs.versions.toml",
    "gradle.properties",
    "proguard-rules.pro",
}

RE_CTRL_AND_BIDI = re.compile(
    r"[\x00-\x1f\x7f-\x9f\u200e\u200f\u061c\u202a-\u202e\u2066-\u2069]"
)
RE_GOOGLE_API_KEY = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
RE_SK_TOKEN = re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}")
RE_DOTENV_ASSIGN = re.compile(
    r"^\s*(?:export\s+)?(?!PUBLIC_)([A-Z0-9_]*(?:SECRET|PASSWORD|TOKEN|KEY|AUTH|CREDENTIAL)[A-Z0-9_]*)\s*=\s*([^\s#]{6,})"
)
RE_CRED_CODE = re.compile(
    r'(?i)\b(?:api[_-]?key|client[_-]?secret|auth[_-]?token|password|secret[_-]?key)\s*(?::\s*[A-Za-z0-9_?<>]+\s*)?[=:]\s*(?:\r?\n\s*)?"[^"${\n]{8,}"'
)
RE_CRED_JSON = re.compile(
    r'(?i)"(?:api[_-]?key|client[_-]?secret|auth[_-]?token|password|secret[_-]?key)"\s*:\s*"[^"${\n]{8,}"'
)
RE_PROP_CRED_KEY = re.compile(
    r"(?:^|[._-])(?:api[_-]?key|client[_-]?secret|auth[_-]?token|password|secret)(?:$|[._-])",
    re.IGNORECASE,
)
RE_PROP_KEYSTORE_KEY = re.compile(r"(?:^|[._-])(?:storepassword|keypassword)(?:$|[._-])", re.IGNORECASE)
RE_KEYSTORE_GRADLE = re.compile(
    r'(?i)\b(?:storePassword|keyPassword)\s*[=(]?\s*["\']([^"\'$]{3,})["\']'
)
RE_PEM_PRIVATE_HEADER = re.compile(r"-----BEGIN\s+[A-Z0-9 ]*PRIVATE KEY-----")
RE_PEM_PUBLIC_HEADER = re.compile(r"-----BEGIN\s+(?:CERTIFICATE|PUBLIC KEY|X509 CRL)-----")

RE_CIPHER_CALL = re.compile(r"\bCipher\s*\.\s*getInstance\s*\(")
RE_KEYSPEC_CALL = re.compile(r"\bSecretKeySpec\s*\(")
RE_DIGEST_CALL = re.compile(r"\bMessageDigest\s*\.\s*getInstance\s*\(")
RE_SSL_HANDLER_PROC = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*(?:\s*(?:\?|!!))?\.\s*proceed\s*\(\s*\)")
RE_SSL_HEADER = re.compile(r"\b(?:override\s+fun|public\s+void)\s+onReceivedSslError\s*\(")
RE_HV_KOTLIN = re.compile(r"\bHostnameVerifier\s*\{[^}]*->\s*true\s*\}", re.DOTALL)
RE_HV_OKHTTP = re.compile(r"\.\s*hostnameVerifier\s*\{[^}]*->\s*true\s*\}", re.DOTALL)
RE_HV_JAVA = re.compile(r"\bverify\s*\([^)]*\)\s*\{\s*return\s+true\s*;\s*\}", re.DOTALL)
RE_TRUST_EMPTY = re.compile(
    r"(?:\bfun\b|\bvoid\b)\s+checkServerTrusted\s*\([^)]*\)\s*(?:\{\s*\}|=\s*Unit\b)",
    re.DOTALL,
)
RE_KTOR_DOWNGRADE = re.compile(r"\ballowHttpsDowngrade\s*=\s*true\b")
RE_WORLD_MODE = re.compile(r"\bMODE_WORLD_(?:READABLE|WRITEABLE)\b")
RE_STICKY_BCAST = re.compile(r"\bsendSticky(?:Ordered)?Broadcast\s*\(")
RE_WV_FILE = re.compile(
    r"\b(?:allowFileAccess|allowContentAccess|allowFileAccessFromFileURLs|allowUniversalAccessFromFileURLs)\s*=\s*true\b|"
    r"\bsetAllow(?:FileAccess|ContentAccess|FileAccessFromFileURLs|UniversalAccessFromFileURLs)\s*\(\s*true\s*\)"
)
RE_WV_MIXED = re.compile(r"\bMIXED_CONTENT_(?:ALWAYS_ALLOW|COMPATIBILITY_MODE)\b")
RE_WV_JS = re.compile(r"\bjavaScriptEnabled\s*=\s*true\b|\bsetJavaScriptEnabled\s*\(\s*true\s*\)")
RE_WV_BRIDGE = re.compile(r"\baddJavascriptInterface\s*\(")
RE_CRYPTO_DEP = re.compile(
    r"\b(?:EncryptedSharedPreferences|EncryptedFile|MasterKey|MasterKeys)\b|androidx\.security\.crypto"
)
RE_GLOBAL_SCOPE = re.compile(r"\bGlobalScope\s*\.")
RE_RUN_BLOCKING = re.compile(r"\brunBlocking\s*[({]")
RE_INSECURE_RANDOM = re.compile(r"\bjava\.util\.Random\b")
RE_ON_GLOB_POS = re.compile(r"\.onGloballyPositioned\s*\(")
RE_ON_GLOB_POS_BRACE = re.compile(r"\.onGloballyPositioned\s*\{")
RE_HEX_COLOR = re.compile(r"\bColor\s*\(\s*0x[0-9A-Fa-f]{6,8}")
RE_NOT_IN = re.compile(r"\bNOT\s+IN\s*\(\s*SELECT\b", re.IGNORECASE)
RE_LOCALTIME = re.compile(r"\b(?:datetime|date|strftime)\s*\([^)]*'localtime'", re.IGNORECASE)
RE_IPC_CLASS = re.compile(r"\b(?:class|object)\b[^{]*?(?::|\bextends\b)\s*[^{\n]*(?:Service|Binder|\.Stub)\b")
RE_CALLING_SELF = re.compile(r"\b(?:checkCallingOrSelfPermission|enforceCallingOrSelfPermission)\s*\(")
RE_WV_CLIENT = re.compile(r"\bWebViewClient(?:Compat)?\b")
RE_BIOMETRIC_AUTH = re.compile(r"\.\s*authenticate\s*\(")

PI_METHODS = r"(getActivity|getActivities|getBroadcast|getService|getForegroundService)"
RE_PI_QUALIFIED_CALL = re.compile(
    rf"\bPendingIntent\s*\.\s*(?:{PI_METHODS}|`{PI_METHODS}`)\s*\("
)
RE_PI_STATIC_IMPORT = re.compile(
    r"^\s*import\s+(?:static\s+)?android\.app\.PendingIntent\.(?:\*|get(?:Activity|Activities|Broadcast|Service|ForegroundService))(?:\s*;)?(?:\s|$)",
    re.MULTILINE,
)
RE_PI_BARE_CALL = re.compile(rf"(?<!\.)\b{PI_METHODS}\s*\(")
RE_SQL_CALL = re.compile(r"\b(execSQL|rawQuery|SimpleSQLiteQuery|RoomRawQuery)\s*\(")
RE_SLIDE_CALL = re.compile(
    r"\b(slideInVertically|slideOutVertically|slideInHorizontally|slideOutHorizontally)\s*\("
)
RE_GRAD_CALL = re.compile(
    r"\b(verticalGradient|horizontalGradient|linearGradient|radialGradient|sweepGradient)\s*\("
)
RE_MODIFIER_START = re.compile(r"\b(?:Modifier|modifier)\b")
RE_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
RE_BUILDCONFIG_SECRET = re.compile(
    r"""\bbuildConfigField\s*\(?\s*["']String["']\s*,\s*["']([A-Z0-9_]*(?:SECRET|PASSWORD|PRIVATE_KEY|API_KEY|AUTH_TOKEN)[A-Z0-9_]*)["']\s*,\s*([^)\n]+)"""
)


def _sanitize_text(val: str) -> str:
    """Strip ANSI, control, and bidi chars; redact recognized token patterns."""
    cleaned = val.encode("utf-8", errors="replace").decode("utf-8", errors="replace")
    cleaned = RE_CTRL_AND_BIDI.sub("?", cleaned)
    cleaned = RE_SK_TOKEN.sub("<REDACTED_TOKEN>", cleaned)
    cleaned = RE_GOOGLE_API_KEY.sub("<REDACTED_API_KEY>", cleaned)
    return cleaned


def _line_index(text: str) -> list[int]:
    starts = [0]
    pos = text.find("\n")
    while pos != -1:
        starts.append(pos + 1)
        pos = text.find("\n", pos + 1)
    return starts


def _line_at(starts: list[int], offset: int) -> int:
    return bisect_right(starts, offset)


def _decode_string_unicode_escapes(s: str) -> str:
    """Decode \\uXXXX escapes inside a single extracted string token."""
    return re.sub(
        r"\\u+([0-9a-fA-F]{4})",
        lambda m: chr(int(m.group(1), 16)),
        s,
    )


def _scan_code_stream(text: str, lang: str) -> tuple[str, str, int]:
    """Return (exec_text, comment_free_text, lexer_errors) preserving 1:1 indices."""
    n = len(text)
    cf: list[str] = []
    ex: list[str] = []
    errors = 0
    i = 0

    def emit_blank(ch: str, into_cf: bool = True, into_ex: bool = True) -> None:
        out = "\n" if ch == "\n" else " "
        if into_cf:
            cf.append(out)
        if into_ex:
            ex.append(out)

    def scan_block_comment(idx: int) -> int:
        nonlocal errors
        nested = lang == "kotlin"
        depth = 1
        emit_blank(text[idx])
        emit_blank(text[idx + 1])
        idx += 2
        while idx < n and depth > 0:
            if nested and text.startswith("/*", idx):
                depth += 1
                emit_blank(text[idx])
                emit_blank(text[idx + 1])
                idx += 2
            elif text.startswith("*/", idx):
                depth -= 1
                emit_blank(text[idx])
                emit_blank(text[idx + 1])
                idx += 2
            else:
                emit_blank(text[idx])
                idx += 1
        if depth > 0:
            errors += 1
        return idx

    def scan_backtick_ident(idx: int) -> int:
        nonlocal errors
        cf.append("`")
        ex_start = len(ex)
        ex.append("`")
        idx += 1
        closed = False
        inner_chars: list[str] = []
        while idx < n:
            ch = text[idx]
            cf.append(ch)
            if ch == "`":
                ex.append("`")
                idx += 1
                closed = True
                break
            inner_chars.append(ch)
            emit_blank(ch, into_cf=False, into_ex=True)
            if ch == "\n":
                break
            idx += 1
        if closed and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", "".join(inner_chars)):
            for k, ich in enumerate(inner_chars):
                ex[ex_start + 1 + k] = ich
        if not closed:
            errors += 1
        return idx

    def scan_single_quote(idx: int) -> int:
        nonlocal errors
        if lang == "gradle" and text.startswith("'''", idx):
            cf.extend("'''")
            ex.extend("'  ")
            idx += 3
            closed = False
            while idx < n:
                if text.startswith("'''", idx):
                    cf.extend("'''")
                    ex.extend("  '")
                    idx += 3
                    closed = True
                    break
                ch = text[idx]
                if ch == "\\" and idx + 1 < n:
                    cf.append(ch)
                    cf.append(text[idx + 1])
                    emit_blank(ch, into_cf=False, into_ex=True)
                    emit_blank(text[idx + 1], into_cf=False, into_ex=True)
                    idx += 2
                    continue
                cf.append(ch)
                emit_blank(ch, into_cf=False, into_ex=True)
                idx += 1
            if not closed:
                errors += 1
            return idx

        cf.append("'")
        ex.append("'")
        idx += 1
        closed = False
        while idx < n:
            ch = text[idx]
            if ch == "\\" and idx + 1 < n:
                cf.append(ch)
                cf.append(text[idx + 1])
                emit_blank(ch, into_cf=False, into_ex=True)
                emit_blank(text[idx + 1], into_cf=False, into_ex=True)
                idx += 2
                continue
            cf.append(ch)
            if ch == "'":
                ex.append("'")
                idx += 1
                closed = True
                break
            emit_blank(ch, into_cf=False, into_ex=True)
            if ch == "\n":
                break
            idx += 1
        if not closed:
            errors += 1
        return idx

    def scan_template_braced(idx: int, tpl_depth: int) -> int:
        nonlocal errors
        cf.append("{")
        ex.append("{")
        idx += 1
        bdepth = 1
        while idx < n and bdepth > 0:
            ch = text[idx]
            if ch == "{":
                bdepth += 1
                cf.append(ch)
                ex.append(ch)
                idx += 1
            elif ch == "}":
                bdepth -= 1
                cf.append(ch)
                ex.append(ch)
                idx += 1
            elif ch == "/" and idx + 1 < n and text[idx + 1] == "/":
                while idx < n and text[idx] != "\n":
                    emit_blank(text[idx])
                    idx += 1
            elif ch == "/" and idx + 1 < n and text[idx + 1] == "*":
                idx = scan_block_comment(idx)
            elif text.startswith('"""', idx) or ch == '"':
                if tpl_depth >= 8:
                    errors += 1
                    emit_blank(ch, into_cf=False, into_ex=True)
                    cf.append(ch)
                    idx += 1
                    break
                idx = (
                    scan_raw_string(idx, tpl_depth + 1)
                    if text.startswith('"""', idx)
                    else scan_normal_string(idx, tpl_depth + 1)
                )
            elif ch == "'":
                idx = scan_single_quote(idx)
            elif lang == "kotlin" and ch == "`":
                idx = scan_backtick_ident(idx)
            else:
                cf.append(ch)
                ex.append(ch)
                idx += 1
        if bdepth > 0:
            errors += 1
        return idx

    def consume_short_tpl(idx_dollar_end: int) -> int:
        nxt = text[idx_dollar_end]
        if nxt == "`":
            return scan_backtick_ident(idx_dollar_end)
        j = idx_dollar_end
        while j < n and (text[j].isalnum() or text[j] == "_"):
            cf.append(text[j])
            ex.append(text[j])
            j += 1
        return j

    def scan_normal_string(idx: int, tpl_depth: int = 0, req_dollars: int = 1) -> int:
        nonlocal errors
        cf.append('"')
        ex.append('"')
        idx += 1
        closed = False
        allow_tpl = lang in {"kotlin", "gradle"}
        while idx < n:
            ch = text[idx]
            if ch == "\\" and idx + 1 < n:
                cf.append(ch)
                cf.append(text[idx + 1])
                emit_blank(ch, into_cf=False, into_ex=True)
                emit_blank(text[idx + 1], into_cf=False, into_ex=True)
                idx += 2
                continue
            if allow_tpl and ch == "$":
                d_end = idx
                while d_end < n and text[d_end] == "$":
                    d_end += 1
                d_count = d_end - idx
                if d_count >= req_dollars and d_end < n:
                    nxt = text[d_end]
                    if nxt == "{":
                        for _ in range(d_count):
                            cf.append("$")
                            ex.append(" ")
                        idx = scan_template_braced(d_end, tpl_depth)
                        continue
                    if nxt.isalpha() or nxt == "_" or (lang == "kotlin" and nxt == "`"):
                        for _ in range(d_count):
                            cf.append("$")
                            ex.append(" ")
                        idx = consume_short_tpl(d_end)
                        continue
            if ch == '"':
                cf.append('"')
                ex.append('"')
                idx += 1
                closed = True
                break
            cf.append(ch)
            emit_blank(ch, into_cf=False, into_ex=True)
            idx += 1
            if ch == "\n":
                break
        if not closed:
            errors += 1
        return idx

    def scan_raw_string(idx: int, tpl_depth: int = 0, req_dollars: int = 1) -> int:
        nonlocal errors
        cf.extend('"""')
        ex.extend('"  ')
        idx += 3
        closed = False
        allow_tpl = lang in {"kotlin", "gradle"}
        while idx < n:
            if text.startswith('"""', idx):
                while idx + 3 < n and text[idx + 3] == '"':
                    cf.append('"')
                    emit_blank('"', into_cf=False, into_ex=True)
                    idx += 1
                cf.extend('"""')
                ex.extend('  "')
                idx += 3
                closed = True
                break
            ch = text[idx]
            if lang == "java" and ch == "\\" and idx + 1 < n:
                cf.append(ch)
                cf.append(text[idx + 1])
                emit_blank(ch, into_cf=False, into_ex=True)
                emit_blank(text[idx + 1], into_cf=False, into_ex=True)
                idx += 2
                continue
            if allow_tpl and ch == "$":
                d_end = idx
                while d_end < n and text[d_end] == "$":
                    d_end += 1
                d_count = d_end - idx
                if d_count >= req_dollars and d_end < n:
                    nxt = text[d_end]
                    if nxt == "{":
                        for _ in range(d_count):
                            cf.append("$")
                            ex.append(" ")
                        idx = scan_template_braced(d_end, tpl_depth)
                        continue
                    if nxt.isalpha() or nxt == "_" or (lang == "kotlin" and nxt == "`"):
                        for _ in range(d_count):
                            cf.append("$")
                            ex.append(" ")
                        idx = consume_short_tpl(d_end)
                        continue
            cf.append(ch)
            emit_blank(ch, into_cf=False, into_ex=True)
            idx += 1
        if not closed:
            errors += 1
        return idx

    while i < n:
        ch = text[i]
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                emit_blank(text[i])
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i = scan_block_comment(i)
        elif lang == "kotlin" and ch == "$":
            d_end = i
            while d_end < n and text[d_end] == "$":
                d_end += 1
            d_count = d_end - i
            if d_count >= 2 and d_end < n and text[d_end] == '"':
                for _ in range(d_count):
                    cf.append("$")
                    ex.append("$")
                if text.startswith('"""', d_end):
                    i = scan_raw_string(d_end, 0, d_count)
                else:
                    i = scan_normal_string(d_end, 0, d_count)
                continue
            cf.append(ch)
            ex.append(ch)
            i += 1
        elif text.startswith('"""', i):
            i = scan_raw_string(i)
        elif ch == '"':
            i = scan_normal_string(i)
        elif ch == "'":
            i = scan_single_quote(i)
        elif lang == "kotlin" and ch == "`":
            i = scan_backtick_ident(i)
        else:
            cf.append(ch)
            ex.append(ch)
            i += 1

    return "".join(ex), "".join(cf), errors


def _strip_hash_comments(text: str) -> str:
    out: list[str] = []
    for line in text.splitlines(keepends=True):
        nl = "\n" if line.endswith("\n") else ""
        body = line[:-1] if nl else line
        in_sq = in_dq = False
        esc = False
        cut = len(body)
        for idx, ch in enumerate(body):
            if esc:
                esc = False
                continue
            if ch == "\\" and (in_sq or in_dq):
                esc = True
                continue
            if ch == "'" and not in_dq:
                in_sq = not in_sq
            elif ch == '"' and not in_sq:
                in_dq = not in_dq
            elif ch == "#" and not in_sq and not in_dq:
                cut = idx
                break
        out.append(body[:cut] + nl)
    return "".join(out)


def _unescape_java_properties(s: str) -> str:
    """Decode Java java.util.Properties escapes (\\uXXXX, \\t, \\n, \\r, \\f, \\\\, etc.)."""
    out: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "\\" and i + 1 < n:
            nxt = s[i + 1]
            if nxt == "u":
                hex_part = s[i + 2 : i + 6]
                if len(hex_part) < 4 or not re.fullmatch(r"[0-9a-fA-F]{4}", hex_part):
                    raise _PropertiesParseError("Malformed \\uXXXX escape in .properties")
                out.append(chr(int(hex_part, 16)))
                i += 6
                continue
            esc_map = {"t": "\t", "n": "\n", "r": "\r", "f": "\f"}
            out.append(esc_map.get(nxt, nxt))
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _parse_java_properties(text: str) -> list[tuple[str, str, int]]:
    """Parse Java .properties logically with continuation lines and escape decoding (M10)."""
    cleaned = text.lstrip("\ufeff")
    lines = cleaned.splitlines()
    entries: list[tuple[str, str, int]] = []
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        stripped = raw.lstrip(" \t\f")
        if not stripped or stripped[0] in {"#", "!"}:
            i += 1
            continue
        start_ln = i + 1
        logical: list[str] = []
        while i < n:
            cur = lines[i] if len(logical) == 0 else lines[i].lstrip(" \t\f")
            bs = 0
            k = len(cur) - 1
            while k >= 0 and cur[k] == "\\":
                bs += 1
                k -= 1
            if bs % 2 == 1 and i + 1 < n:
                logical.append(cur[:-1])
                i += 1
                continue
            logical.append(cur)
            i += 1
            break
        full_line = "".join(logical).lstrip(" \t\f")
        sep_idx = -1
        esc = False
        for idx_c, ch in enumerate(full_line):
            if esc:
                esc = False
                continue
            if ch == "\\":
                esc = True
                continue
            if ch in {"=", ":", " ", "\t", "\f"}:
                sep_idx = idx_c
                break
        if sep_idx == -1:
            entries.append((_unescape_java_properties(full_line), "", start_ln))
        else:
            raw_key = full_line[:sep_idx]
            rest = full_line[sep_idx:].lstrip(" \t\f")
            if rest and rest[0] in {"=", ":"}:
                rest = rest[1:].lstrip(" \t\f")
            entries.append((_unescape_java_properties(raw_key), _unescape_java_properties(rest), start_ln))
    return entries


def _looks_like_type_args(exec_text: str, lt_idx: int) -> int:
    if lt_idx == 0 or not (exec_text[lt_idx - 1].isalnum() or exec_text[lt_idx - 1] in "_`"):
        return -1
    n = len(exec_text)
    g_end = lt_idx + 1
    g_depth = 1
    while g_end < n and g_depth > 0:
        ch = exec_text[g_end]
        if ch in ";\n{}()[]=!&|+-%/\"'":
            return -1
        if ch == "<":
            g_depth += 1
        elif ch == ">":
            g_depth -= 1
        elif not (ch.isalnum() or ch in "._,?*\t "):
            return -1
        g_end += 1
    return g_end if g_depth == 0 else -1


def _extract_calls(
    exec_text: str, cf_text: str, starts: list[int], name_pattern: re.Pattern[str]
) -> list[CallSite]:
    calls: list[CallSite] = []
    n = len(exec_text)
    for m in name_pattern.finditer(exec_text):
        open_idx = m.end() - 1
        if open_idx >= n or exec_text[open_idx] != "(":
            continue
        line_no = _line_at(starts, m.start())
        stack: list[str] = []
        args: list[str] = []
        exec_parts: list[str] = []
        arg_start = open_idx + 1
        i = open_idx
        close_idx = -1
        malformed = False

        while i < n:
            ch = exec_text[i]
            if ch in "({[":
                stack.append(ch)
            elif ch in ")}]":
                expected = {")": "(", "}": "{", "]": "["}[ch]
                if not stack or stack[-1] != expected:
                    malformed = True
                    break
                stack.pop()
                if ch == ")" and not stack:
                    arg_piece = cf_text[arg_start:i].strip()
                    exec_piece = exec_text[arg_start:i].strip()
                    if arg_piece:
                        args.append(arg_piece)
                        exec_parts.append(exec_piece)
                    close_idx = i
                    break
            elif ch == "<" and stack == ["("]:
                g_end = _looks_like_type_args(exec_text, i)
                if g_end != -1:
                    i = g_end
                    continue
            elif ch == "," and stack == ["("]:
                args.append(cf_text[arg_start:i].strip())
                exec_parts.append(exec_text[arg_start:i].strip())
                arg_start = i + 1
            i += 1

        call_name = ""
        if m.lastindex:
            for gi in range(1, m.lastindex + 1):
                if m.group(gi):
                    call_name = m.group(gi).strip("`")
                    break
        if not call_name:
            call_name = m.group(0).strip("`")

        if close_idx == -1 or malformed or stack:
            calls.append(
                CallSite(
                    call_name,
                    cf_text[open_idx + 1 : open_idx + 257],
                    exec_text[open_idx + 1 : open_idx + 257],
                    tuple(args),
                    tuple(exec_parts),
                    False,
                    line_no,
                    m.start(),
                    False,
                )
            )
            continue

        trailing = exec_text[close_idx + 1 :].lstrip()
        calls.append(
            CallSite(
                call_name,
                cf_text[open_idx + 1 : close_idx],
                exec_text[open_idx + 1 : close_idx],
                tuple(args),
                tuple(exec_parts),
                trailing.startswith("{"),
                line_no,
                m.start(),
                True,
            )
        )
    return calls


def _extract_brace_block(exec_text: str, open_brace_idx: int) -> tuple[int, int, bool]:
    n = len(exec_text)
    depth = 0
    for i in range(open_brace_idx, n):
        ch = exec_text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return open_brace_idx + 1, i, True
    return open_brace_idx + 1, n, False


def _strip_outer_parens(expr: str) -> str:
    s = expr.strip()
    while s.startswith("(") and s.endswith(")") and len(s) >= 2:
        d = 0
        matched = True
        for idx_p, pch in enumerate(s):
            if pch == "(":
                d += 1
            elif pch == ")":
                d -= 1
                if d == 0 and idx_p < len(s) - 1:
                    matched = False
                    break
        if not matched or d != 0:
            break
        s = s[1:-1].strip()
    return s


def _eval_pending_intent_flags(expr: str) -> tuple[bool, bool, bool, bool]:
    """Conservative constant/OR-only PendingIntent flag evaluator (C01, C02, M06, Gemini).

    Evaluates ONLY:
      - 32-bit int/hex literals (e.g., 0, 0x0400_0000), OR
      - Qualified PendingIntent.FLAG_* constants joined strictly by '|' / 'or'.
    Bare unqualified names (e.g., FLAG_IMMUTABLE, M06), shifts, mixed operators,
    conditionals, and variables all return resolved=False cleanly.
    """
    tokens_map = {
        "PendingIntent.FLAG_IMMUTABLE": 0x04000000,
        "PendingIntent.FLAG_MUTABLE": 0x02000000,
        "PendingIntent.FLAG_ALLOW_UNSAFE_IMPLICIT_INTENT": 0x01000000,
        "PendingIntent.FLAG_ONE_SHOT": 0x40000000,
        "PendingIntent.FLAG_NO_CREATE": 0x20000000,
        "PendingIntent.FLAG_CANCEL_CURRENT": 0x10000000,
        "PendingIntent.FLAG_UPDATE_CURRENT": 0x08000000,
    }
    s = _strip_outer_parens(expr)
    if not s:
        return False, False, False, False

    parts = re.split(r"\s*(?:\||\bor\b)\s*", s)
    combined = 0
    for raw_part in parts:
        part = _strip_outer_parens(raw_part)
        if not part:
            return False, False, False, False
        normalized_qual = re.sub(r"^PendingIntent\s*\.\s*", "PendingIntent.", part)
        if normalized_qual in tokens_map:
            combined |= tokens_map[normalized_qual]
            continue
        if re.fullmatch(r"0x[0-9a-fA-F][0-9a-fA-F_]*|[0-9][0-9_]*", part):
            try:
                num = int(part.replace("_", ""), 0)
            except ValueError:
                return False, False, False, False
            if 0 <= num <= 0xFFFFFFFF:
                combined |= num
                continue
        return False, False, False, False

    return (
        True,
        bool(combined & 0x04000000),
        bool(combined & 0x02000000),
        bool(combined & 0x01000000),
    )


def _extract_single_string_literal(cf_arg: str, exec_arg: str) -> tuple[bool, int, str] | None:
    """Verify SQL argument is a single string token (supporting trailing .trimIndent/.trimMargin)."""
    trim_re = re.compile(r"\.\s*(?:trimIndent|trimMargin)\s*\([^)]*\)\s*$", re.DOTALL)
    cs = trim_re.sub("", cf_arg.strip()).strip()
    es = trim_re.sub("", exec_arg.strip()).strip()
    if "+" in es or re.search(r'"\s*\+', es):
        return None
    m = re.fullmatch(r'(\$*)("""|")(.*)\2', cs, re.DOTALL)
    if not m:
        return None
    dollars, delim, inner = m.group(1), m.group(2), m.group(3)
    if es and (es[0] not in {'"', "$"} or not es.endswith('"')):
        return None
    if delim == '"':
        depth = 0
        q_count = 0
        for c in es:
            if c == "{":
                depth += 1
            elif c == "}" and depth > 0:
                depth -= 1
            elif depth == 0 and c == '"':
                q_count += 1
        if q_count != 2:
            return None
    return delim == '"""', max(1, len(dollars)) if dollars else 1, inner


# ---------------------------------------------------------------------------
# Rule Checks
# ---------------------------------------------------------------------------

def _check_raw_secrets(
    rel: str, raw_text: str, is_git_ignored: bool, file_name: str, is_binary_keystore: bool = False
) -> list[Finding]:
    """Scan bounded raw text/metadata for credential patterns without leaking values."""
    findings: list[Finding] = []
    suffix = Path(file_name).suffix.lower()

    if is_binary_keystore:
        findings.append(
            Finding(
                "MEDIUM",
                "review",
                "SEC_PRIVATE_KEY_FILE",
                rel,
                1,
                "Keystore artifact present; verify whether release signing material vs public truststore/debug keystore.",
            )
        )
        return findings

    if suffix in TEXT_KEY_EXTS:
        if RE_PEM_PRIVATE_HEADER.search(raw_text):
            findings.append(
                Finding(
                    "HIGH",
                    "review",
                    "SEC_PRIVATE_KEY_FILE",
                    rel,
                    1,
                    "Private key PEM header detected; verify whether test fixture or secret and remove real keys.",
                )
            )
        elif suffix == ".key" or (suffix == ".pem" and not RE_PEM_PUBLIC_HEADER.search(raw_text)):
            findings.append(
                Finding(
                    "MEDIUM",
                    "review",
                    "SEC_PRIVATE_KEY_FILE",
                    rel,
                    1,
                    "Key-like file present; verify it does not contain private key material.",
                )
            )

    is_dotenv = file_name == ".env" or file_name.startswith(".env.")
    cleaned_raw = raw_text.lstrip("\ufeff")
    lines = cleaned_raw.splitlines()
    for idx, line in enumerate(lines, 1):
        if RE_SK_TOKEN.search(line):
            findings.append(Finding("HIGH", "review", "SEC_PRIVATE_TOKEN", rel, idx, "sk-* token candidate detected; verify whether a private credential or non-secret fixture/identifier."))
        if RE_GOOGLE_API_KEY.search(line):
            if file_name == "google-services.json":
                findings.append(Finding("INFO", "review", "SEC_GOOGLE_API_KEY", rel, idx, "Firebase client API key in google-services.json; verify Cloud Console restrictions."))
            else:
                findings.append(Finding("MEDIUM", "review", "SEC_GOOGLE_API_KEY", rel, idx, "Google API key pattern detected; verify restrictions and keep privileged secrets server-side."))

        if is_dotenv:
            s = line.strip()
            if s and not s.startswith("#") and RE_DOTENV_ASSIGN.search(s):
                findings.append(Finding("HIGH", "review", "SEC_DOTENV_SECRET", rel, idx, "Credential-like entry in dotenv file; verify whether public config or secret and keep untrackable secrets out of VCS."))
            continue

        if suffix == ".json" and RE_CRED_JSON.search(line):
            findings.append(Finding("MEDIUM", "review", "SEC_HARDCODED_CREDENTIAL", rel, idx, "Credential-like JSON field detected; verify it is not a real secret."))

        if suffix in {".kts", ".gradle"} and RE_KEYSTORE_GRADLE.search(line):
            findings.append(Finding("HIGH", "review", "SEC_KEYSTORE_PASSWORD", rel, idx, "Signing password literal candidate in Gradle script; use env vars or git-ignored local.properties."))

    if suffix in {".kt", ".java", ".kts", ".gradle", ".toml"}:
        starts = _line_index(cleaned_raw)
        for cm in RE_CRED_CODE.finditer(cleaned_raw):
            findings.append(Finding("MEDIUM", "review", "SEC_HARDCODED_CREDENTIAL", rel, _line_at(starts, cm.start()), "Credential-like string assignment detected; verify it is not a real secret."))

    if suffix == ".properties":
        try:
            prop_entries = _parse_java_properties(cleaned_raw)
        except _PropertiesParseError:
            prop_entries = []
        for key, val, start_ln in prop_entries:
            low = key.lower()
            v_clean = val.strip().strip('"').strip("'")
            if not v_clean or re.fullmatch(r"\$\{[^}]+\}", v_clean):
                continue
            if RE_PROP_CRED_KEY.search(low) and len(v_clean) >= 6:
                sev = "INFO" if (is_git_ignored and file_name == "local.properties") else "HIGH"
                findings.append(Finding(sev, "review", "SEC_HARDCODED_CREDENTIAL", rel, start_ln, "Credential-like .properties entry; ensure it is git-ignored and excluded from release artifacts."))
            if RE_PROP_KEYSTORE_KEY.search(low) and len(v_clean) >= 3:
                sev = "INFO" if (is_git_ignored and file_name == "local.properties") else "HIGH"
                findings.append(Finding(sev, "review", "SEC_KEYSTORE_PASSWORD", rel, start_ln, "Signing password in .properties; verify file is git-ignored or injected via CI secrets."))

    return findings


def _check_kotlin_java(
    rel: str,
    exec_text: str,
    cf_text: str,
    starts: list[int],
    is_test: bool,
    include_style_hints: bool,
) -> tuple[list[Finding], int]:
    findings: list[Finding] = []
    unparsed = 0
    suffix = Path(rel).suffix.lower()
    is_kt = suffix == ".kt"

    def add(sev: str, conf: str, rid: str, offset: int, msg: str) -> None:
        findings.append(Finding(sev, conf, rid, rel, _line_at(starts, offset), msg))

    for pat in (RE_HV_KOTLIN, RE_HV_OKHTTP):
        for m in pat.finditer(exec_text):
            add("HIGH", "review", "SEC_TRUST_ALL_CERT", m.start(), "Permissive HostnameVerifier candidate disables TLS hostname verification.")
    if "HostnameVerifier" in exec_text:
        for m in RE_HV_JAVA.finditer(exec_text):
            if "HostnameVerifier" in exec_text[max(0, m.start() - 250) : m.start()]:
                add("HIGH", "review", "SEC_TRUST_ALL_CERT", m.start(), "Permissive HostnameVerifier.verify() candidate returns true.")

    for m in RE_TRUST_EMPTY.finditer(exec_text):
        add("HIGH", "review", "SEC_TRUST_ALL_CERT", m.start(), "Empty checkServerTrusted candidate; confirm X509TrustManager disables verification.")

    for m in RE_KTOR_DOWNGRADE.finditer(exec_text):
        add("HIGH", "review", "SEC_KTOR_HTTPS_DOWNGRADE", m.start(), "allowHttpsDowngrade=true candidate permits HTTPS-to-HTTP redirect downgrade.")

    # Scope onReceivedSslError handler block strictly (supporting multiline '=' bodies M15)
    for sm in RE_SSL_HEADER.finditer(exec_text):
        paren_d = 1
        pos = sm.end()
        while pos < len(exec_text) and paren_d > 0:
            if exec_text[pos] == "(":
                paren_d += 1
            elif exec_text[pos] == ")":
                paren_d -= 1
            pos += 1
        after = exec_text[pos:].lstrip()
        body_start = pos + (len(exec_text[pos:]) - len(after))
        if after.startswith(":"):
            eq_or_brace = re.search(r"(?:\{|=(?!\s*>))", exec_text[body_start:])
            if not eq_or_brace:
                continue
            body_start += eq_or_brace.start()
            after = exec_text[body_start:]
        if after.startswith("{"):
            b_s, b_e, _ = _extract_brace_block(exec_text, body_start)
            scope_txt = exec_text[b_s:b_e]
            base_off = b_s
        elif after.startswith("="):
            # Multiline Kotlin expression body extends up to next member/closing brace/blank line
            end_m = re.search(r"\n\s*(?:\b(?:override|fun|val|var|private|public|protected|internal|class|object)\b|\})", exec_text[body_start:])
            end_i = body_start + end_m.start() if end_m else len(exec_text)
            scope_txt = exec_text[body_start:end_i]
            base_off = body_start
        else:
            continue
        for pm in RE_SSL_HANDLER_PROC.finditer(scope_txt):
            add("HIGH", "review", "SEC_WEBVIEW_SSL_PROCEED", base_off + pm.start(), "handler.proceed() inside onReceivedSslError; confirm SslErrorHandler cancels instead.")

    for pat, sev, conf, rid, msg in (
        (RE_WORLD_MODE, "HIGH", "review", "SEC_WORLD_MODE", "MODE_WORLD_READABLE/WRITEABLE candidate; verify receiver/removal."),
        (RE_STICKY_BCAST, "HIGH", "review", "SEC_STICKY_BROADCAST", "Sticky broadcast candidate; readable by any app and deprecated."),
        (RE_WV_FILE, "HIGH", "review", "SEC_WEBVIEW_FILE_ACCESS", "WebView file/content access candidate; confirm WebSettings receiver and disable unless sandboxed."),
        (RE_WV_MIXED, "HIGH", "review", "SEC_WEBVIEW_MIXED_CONTENT", "WebView mixed content constant candidate; confirm MIXED_CONTENT_NEVER_ALLOW."),
        (RE_WV_JS, "MEDIUM", "review", "SEC_WEBVIEW_JS_ENABLED", "WebView JavaScript enabled candidate; verify trusted origin allowlists."),
        (RE_WV_BRIDGE, "MEDIUM", "review", "SEC_WEBVIEW_JS_BRIDGE", "addJavascriptInterface candidate; prefer WebViewCompat.addWebMessageListener."),
        (RE_CRYPTO_DEP, "MEDIUM", "review", "SEC_DEPRECATED_SECURITY_CRYPTO", "Deprecated androidx.security.crypto symbol candidate; prefer DataStore + AndroidKeyStore AES-GCM or Tink."),
        (RE_INSECURE_RANDOM, "MEDIUM", "review", "SEC_INSECURE_RANDOM", "java.util.Random usage; confirm SecureRandom for tokens, keys, or nonces."),
        (RE_ON_GLOB_POS, "INFO", "review", "COMPOSE_ON_GLOBALLY_POS", "Review onGloballyPositioned: prefer onVisibilityChanged, onSizeChanged, or onPlaced if sufficient."),
        (RE_ON_GLOB_POS_BRACE, "INFO", "review", "COMPOSE_ON_GLOBALLY_POS", "Review onGloballyPositioned: prefer onVisibilityChanged, onSizeChanged, or onPlaced if sufficient."),
    ):
        for m in pat.finditer(exec_text):
            add(sev, conf, rid, m.start(), msg)

    for call in _extract_calls(exec_text, cf_text, starts, RE_CIPHER_CALL):
        if not call.complete:
            unparsed += 1
            continue
        if call.args and call.exec_parts:
            lit_info = _extract_single_string_literal(call.args[0], call.exec_parts[0])
            if lit_info is not None:
                _, _, raw_lit = lit_info
                decoded = _decode_string_unicode_escapes(raw_lit)
                upper = decoded.upper()
                alg = upper.split("/", 1)[0]
                mode = upper.split("/", 2)[1] if "/" in upper else ""
                if alg in {"DES", "DESEDE", "RC2", "RC4", "BLOWFISH"} or (alg == "AES" and mode in {"", "ECB"}):
                    findings.append(Finding("HIGH", "review", "SEC_WEAK_CIPHER", rel, call.line, "Insecure Cipher transformation candidate (ECB/default/weak algorithm); confirm javax.crypto usage."))

    for call in _extract_calls(exec_text, cf_text, starts, RE_KEYSPEC_CALL):
        if not call.complete:
            unparsed += 1
            continue
        if call.args:
            arg0 = call.args[0]
            if '"' in arg0:
                findings.append(Finding("HIGH", "review", "SEC_HARDCODED_KEY_SPEC", rel, call.line, "Literal key candidate in SecretKeySpec; confirm key origin and protect secrets in AndroidKeyStore."))
            elif "toByteArray" in arg0:
                findings.append(Finding("MEDIUM", "review", "SEC_HARDCODED_KEY_SPEC", rel, call.line, "SecretKeySpec(...toByteArray()) candidate; verify key material originates from secure derivation/storage."))

    for call in _extract_calls(exec_text, cf_text, starts, RE_DIGEST_CALL):
        if not call.complete:
            unparsed += 1
            continue
        if call.args and call.exec_parts:
            lit_info = _extract_single_string_literal(call.args[0], call.exec_parts[0])
            if lit_info is not None:
                _, _, raw_lit = lit_info
                decoded = _decode_string_unicode_escapes(raw_lit)
                if decoded.upper().replace("-", "") in {"MD5", "SHA1"}:
                    findings.append(Finding("MEDIUM", "review", "SEC_WEAK_HASH", rel, call.line, "Weak MD5/SHA-1 MessageDigest candidate; confirm not used for security hashing/integrity."))

    if is_kt:
        exempt_spans: list[tuple[int, int]] = []
        for hm in re.finditer(r"\bfun\s+(?:main|onRestoreFinished)\s*\([^)]*\)\s*(?:=|\{)", exec_text):
            last_ch = exec_text[hm.end() - 1]
            if last_ch == "{":
                _, b_end, _ = _extract_brace_block(exec_text, hm.end() - 1)
                exempt_spans.append((hm.end() - 1, b_end))
            else:
                nl = exec_text.find("\n", hm.end())
                exempt_spans.append((hm.end(), len(exec_text) if nl == -1 else nl))

        has_run_test = "runTest" in exec_text
        for m in RE_RUN_BLOCKING.finditer(exec_text):
            pos = m.start()
            if any(s <= pos <= e for s, e in exempt_spans):
                continue
            if not is_test or has_run_test:
                msg = (
                    "runBlocking inside test with runTest; avoid nested blocking in coroutine tests."
                    if is_test
                    else "Review runBlocking usage; avoid on Main thread and inside suspend functions."
                )
                add("MEDIUM", "review", "COROUTINE_RUN_BLOCKING", pos, msg)

        if not is_test:
            for m in RE_GLOBAL_SCOPE.finditer(exec_text):
                add("MEDIUM", "review", "COROUTINE_GLOBAL_SCOPE", m.start(), "Review GlobalScope usage; prefer structured scopes or explicit lifecycle-owned app scopes.")
            for m in re.finditer(r"!!", exec_text):
                add("MEDIUM", "confirmed", "KOTLIN_DOUBLE_BANG", m.start(), "Bare !! risks NullPointerException; prefer requireNotNull/checkNotNull or safe fallback.")

            posix_lower = rel.lower()
            if "/ui/theme/" not in posix_lower and not posix_lower.endswith(("theme.kt", "color.kt")):
                for m in RE_HEX_COLOR.finditer(exec_text):
                    add("INFO", "review", "COMPOSE_HARDCODED_HEX_COLOR", m.start(), "Color(0x...) outside ui/theme; review against MaterialTheme.colorScheme / data-viz palette policy.")

    if RE_IPC_CLASS.search(exec_text):
        for m in RE_CALLING_SELF.finditer(exec_text):
            add("MEDIUM", "review", "SEC_CALLING_OR_SELF", m.start(), "Review checkCallingOrSelfPermission inside Service/Binder; use checkCallingPermission for remote IPC.")

    if RE_WV_CLIENT.search(exec_text):
        wv_matches = list(
            re.finditer(
                r"(?:\b(?:class|object)\b(?:\s+[A-Za-z_][A-Za-z0-9_]*\s*(?:\((?:[^()]|\([^()]*\))*\))?)?[^\n{;]*?(?::|\bextends\b)[^{;]*?\bWebViewClient(?:Compat)?\b[^{;]*?(?=\{)|"
                r"\bWebViewClient(?:Compat)?\s*\(\s*\))",
                exec_text,
            )
        )
        for wm in wv_matches:
            after = exec_text[wm.end() :].lstrip()
            if after.startswith("{"):
                brace_off = wm.end() + (len(exec_text[wm.end() :]) - len(after))
                b_start, b_end, _ = _extract_brace_block(exec_text, brace_off)
                body = exec_text[b_start:b_end]
                m_override = re.search(
                    r"\bonRenderProcessGone\s*\([^)]*\)(?:\s*:\s*Boolean)?\s*(?:(\{)|(=))",
                    body,
                )
                if not m_override:
                    add("MEDIUM", "review", "WEBVIEW_RENDER_GONE_MISSING", wm.start(), "WebViewClient missing onRenderProcessGone override (renderer crash terminates host).")
                elif m_override.group(1):
                    ob_s, ob_e, _ = _extract_brace_block(body, m_override.end() - 1)
                    fn_body = body[ob_s:ob_e]
                    if re.search(r"\breturn\s+(?:false|super\.onRenderProcessGone\b)", fn_body):
                        add("MEDIUM", "review", "WEBVIEW_RENDER_GONE_MISSING", wm.start(), "onRenderProcessGone returns false or delegates super; verify cleanup and true recovery.")
                else:
                    line_end = body.find("\n", m_override.end())
                    expr_rhs = body[m_override.end() : len(body) if line_end == -1 else line_end]
                    if re.search(r"\bfalse\b|\bsuper\.onRenderProcessGone\b", expr_rhs):
                        add("MEDIUM", "review", "WEBVIEW_RENDER_GONE_MISSING", wm.start(), "onRenderProcessGone evaluates false/super; verify cleanup and true recovery.")
            else:
                add("MEDIUM", "review", "WEBVIEW_RENDER_GONE_MISSING", wm.start(), "Bare WebViewClient() instance without onRenderProcessGone override.")

    if "BiometricPrompt" in exec_text:
        for call in _extract_calls(exec_text, cf_text, starts, RE_BIOMETRIC_AUTH):
            if not call.complete:
                unparsed += 1
                continue
            if len(call.args) < 2:
                findings.append(Finding("INFO", "review", "SEC_BIOMETRIC_NO_CRYPTO", rel, call.line, "BiometricPrompt.authenticate() without CryptoObject; bind auth-required key if protecting secrets."))

    if not is_test:
        for m in re.finditer(r"\.edit\s*\(\s*commit\s*=\s*true\s*\)", exec_text):
            add("MEDIUM", "review", "ANR_PREFS_COMMIT", m.start(), "SharedPreferences.edit(commit = true) blocks caller synchronously; prefer apply() or DataStore.")
        if re.search(r"\bSharedPreferences(?:\.Editor)?\b|\.edit\s*\(", exec_text):
            for m in re.finditer(r"\.\s*commit\s*\(\s*\)", exec_text):
                win = exec_text[max(0, m.start() - 220) : m.start()]
                frag_matches = list(re.finditer(r"\bbeginTransaction\b|\bFragmentTransaction\b|\bcommitAllowingStateLoss\b", win))
                sp_matches = list(re.finditer(r"\bSharedPreferences(?:\.Editor)?\b|\bgetSharedPreferences\b|\.edit\s*\(", win))
                if frag_matches and (not sp_matches or frag_matches[-1].end() > sp_matches[-1].end()):
                    continue
                add("MEDIUM", "review", "ANR_PREFS_COMMIT", m.start(), "Verify SharedPreferences.Editor.commit() executes off Main thread (prefer apply() or DataStore).")

    # PendingIntent checks: dedupe by exact start_offset (M07)
    pi_calls = _extract_calls(exec_text, cf_text, starts, RE_PI_QUALIFIED_CALL)
    seen_pi_offsets = {c.start_offset for c in pi_calls}
    if RE_PI_STATIC_IMPORT.search(exec_text):
        for bc in _extract_calls(exec_text, cf_text, starts, RE_PI_BARE_CALL):
            if bc.start_offset not in seen_pi_offsets and (not bc.complete or len(bc.args) >= 4):
                pi_calls.append(bc)
                seen_pi_offsets.add(bc.start_offset)

    for call in pi_calls:
        if not call.complete:
            unparsed += 1
            continue
        flags_expr = ""
        intent_expr = ""
        for a in call.args:
            if re.match(r"flags\s*=", a):
                flags_expr = a.split("=", 1)[1].strip()
            elif re.match(r"intent\s*=", a):
                intent_expr = a.split("=", 1)[1].strip()
        if not flags_expr and len(call.args) >= 4:
            flags_expr = call.args[3].strip()
        if not intent_expr and len(call.args) >= 3:
            intent_expr = call.args[2].strip()

        if not flags_expr:
            findings.append(Finding("MEDIUM", "review", "PI_MUTABILITY_UNRESOLVED", rel, call.line, "Cannot establish PendingIntent flags argument; verify mutability."))
            continue
        resolved, has_imm, has_mut, has_unsafe = _eval_pending_intent_flags(flags_expr)
        if not resolved:
            findings.append(Finding("MEDIUM", "review", "PI_MUTABILITY_UNRESOLVED", rel, call.line, "Cannot establish PendingIntent mutability statically (unresolved/bare/operator flags); inspect all branches."))
            continue
        if has_unsafe:
            findings.append(Finding("HIGH", "review", "PI_UNSAFE_IMPLICIT_OVERRIDE", rel, call.line, "FLAG_ALLOW_UNSAFE_IMPLICIT_INTENT weakens Android 14 mutable PendingIntent protections."))
        if has_imm and has_mut:
            findings.append(Finding("HIGH", "review", "PI_CONFLICTING_FLAGS", rel, call.line, "PendingIntent specifies both FLAG_MUTABLE and FLAG_IMMUTABLE."))
        elif has_mut:
            looks_implicit = bool(re.match(r'^Intent\s*\(\s*"', intent_expr)) and "setComponent" not in intent_expr and "setPackage" not in intent_expr and "setClass" not in intent_expr
            if looks_implicit:
                findings.append(Finding("MEDIUM", "review", "PI_MUTABLE_IMPLICIT_CANDIDATE", rel, call.line, "Mutable PendingIntent wraps an apparently implicit Intent; ensure explicit ComponentName or package restriction."))
            else:
                findings.append(Finding("INFO", "review", "PI_MUTABLE_REVIEW", rel, call.line, "Mutable PendingIntent requires explicit ComponentName (or justified RemoteInput flow); prefer FLAG_IMMUTABLE."))
        elif not has_imm:
            findings.append(Finding("MEDIUM", "review", "SEC_PENDING_INTENT_NO_FLAG", rel, call.line, "Apps targeting API 31+ must set FLAG_IMMUTABLE or FLAG_MUTABLE on PendingIntent."))

    # SQL checks (M08 $$user / $`user` / .trimIndent(), M09 SQL_CONSTRUCTION_REVIEW)
    for call in _extract_calls(exec_text, cf_text, starts, RE_SQL_CALL):
        if not call.complete:
            unparsed += 1
            continue
        sql_arg = ""
        sql_exec = ""
        for idx_a, a in enumerate(call.args):
            if re.match(r"sql\s*=", a):
                sql_arg = a.split("=", 1)[1].strip()
                sql_exec = call.exec_parts[idx_a].split("=", 1)[1].strip()
                break
        if not sql_arg and call.args:
            sql_arg = call.args[0].strip()
            sql_exec = call.exec_parts[0].strip()
        if not sql_arg:
            continue

        if re.search(r"\bVACUUM\b", sql_arg, re.IGNORECASE) and call.name in {"RoomRawQuery", "SimpleSQLiteQuery"}:
            findings.append(Finding("INFO", "review", "SQL_RAW_VACUUM", rel, call.line, "Verify VACUUM executes through a writable connection outside any active transaction."))

        if "+" in sql_exec:
            findings.append(Finding("HIGH", "review", "SQL_DYNAMIC_QUERY", rel, call.line, "Dynamic SQL concatenation candidate; use bind parameters."))
            continue

        if re.search(r"\.\s*format\s*\(|\bbuildString\s*\{", sql_exec):
            findings.append(Finding("MEDIUM", "review", "SQL_DYNAMIC_QUERY", rel, call.line, "Formatted/constructed SQL string candidate; verify bind parameters."))
            continue

        lit_info = _extract_single_string_literal(sql_arg, sql_exec)
        if lit_info is not None:
            is_raw, req_dollars, inner = lit_info
            if is_kt:
                if not is_raw:
                    cleaned_inner = re.sub(r"\\(.)", lambda m: " " if m.group(1) in {"$", "\\"} else m.group(0), inner)
                else:
                    cleaned_inner = re.sub(r"\$\{\s*'[^']*'\s*\}", "", inner)
                # Scan maximal $ runs cleanly: len(run) >= req_dollars followed by {expr}, `ident`, or ident interpolates in Kotlin!
                found_tpl = False
                for dm in re.finditer(r"(\$+)(?:\{[^}]+\}|`[^`\n]+`|[^\W\d]\w*)", cleaned_inner, re.UNICODE):
                    if len(dm.group(1)) >= req_dollars:
                        found_tpl = True
                        break
                if found_tpl:
                    findings.append(Finding("HIGH", "review", "SQL_DYNAMIC_QUERY", rel, call.line, "Kotlin string template inside raw SQL call; replace with bind args or verified safe identifiers."))
                    continue
        else:
            findings.append(Finding("MEDIUM", "review", "SQL_CONSTRUCTION_REVIEW", rel, call.line, "Non-literal SQL expression passed; verify parameterization at origin (Room compile checks / UAST taint)."))

    for m in RE_NOT_IN.finditer(cf_text):
        add("MEDIUM", "review", "SQL_NOT_IN_SUBQUERY", m.start(), "Review NOT IN (SELECT ...): evaluates UNKNOWN when subquery yields NULL; check anti-join null semantics.")
    for m in RE_LOCALTIME.finditer(cf_text):
        add("INFO", "review", "SQL_LOCALTIME_TZ", m.start(), "SQLite 'localtime' uses process TZ; bucket timestamps in Kotlin if device ZoneId matters.")

    if is_kt:
        for m in RE_MODIFIER_START.finditer(exec_text):
            pos = m.end()
            n_len = len(exec_text)
            chain_calls: list[tuple[str, int]] = []
            while pos < n_len:
                while pos < n_len and exec_text[pos].isspace():
                    pos += 1
                if pos >= n_len or exec_text[pos] != ".":
                    break
                pos += 1
                while pos < n_len and exec_text[pos].isspace():
                    pos += 1
                id_m = RE_IDENT.match(exec_text, pos)
                if not id_m:
                    break
                cname = id_m.group(0)
                cname_line = _line_at(starts, pos)
                pos = id_m.end()
                while pos < n_len and exec_text[pos].isspace():
                    pos += 1
                if pos < n_len and exec_text[pos] == "(":
                    p_d = 0
                    while pos < n_len:
                        if exec_text[pos] == "(":
                            p_d += 1
                        elif exec_text[pos] == ")":
                            p_d -= 1
                            if p_d == 0:
                                pos += 1
                                break
                        pos += 1
                while pos < n_len and exec_text[pos].isspace():
                    pos += 1
                if pos < n_len and exec_text[pos] == "{":
                    _, close_b, _ = _extract_brace_block(exec_text, pos)
                    pos = close_b + 1
                chain_calls.append((cname, cname_line))
            click_idx = next((idx for idx, (nm, _) in enumerate(chain_calls) if nm in {"clickable", "combinedClickable"}), None)
            clip_idx = next((idx for idx, (nm, _) in enumerate(chain_calls) if nm == "clip"), None)
            if click_idx is not None and clip_idx is not None and click_idx < clip_idx:
                findings.append(Finding("INFO", "review", "COMPOSE_CLICK_BEFORE_CLIP", rel, chain_calls[click_idx][1], "Review modifier order: placing .clip(shape) before .clickable(...) clips ripples inside corners."))

        if include_style_hints:
            for call in _extract_calls(exec_text, cf_text, starts, RE_SLIDE_CALL):
                if not call.complete:
                    unparsed += 1
                    continue
                has_offset_arg = (
                    call.has_trailing_lambda
                    or len(call.args) >= 2
                    or any(re.match(r"^(?:initial|target)Offset[XY]\s*=|^\{", a) for a in call.args)
                )
                if not has_offset_arg:
                    findings.append(Finding("INFO", "review", "COMPOSE_HALF_SLIDE_DEFAULT", rel, call.line, "Style hint: slide transition uses default half-size offset; verify full vs half edge motion."))
            for call in _extract_calls(exec_text, cf_text, starts, RE_GRAD_CALL):
                if not call.complete:
                    unparsed += 1
                    continue
                if "Color.Transparent" in call.exec_args:
                    findings.append(Finding("INFO", "review", "COMPOSE_TRANSPARENT_GRADIENT", rel, call.line, "Style hint: Color.Transparent fades RGB toward black; use targetColor.copy(alpha = 0f) if dark banding appears."))

    return findings, unparsed


def _check_xml(rel: str, raw_text: str, is_debug_src: bool) -> tuple[list[Finding], bool]:
    findings: list[Finding] = []
    parser = expat.ParserCreate(namespace_separator="|")
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)

    root_tag: str | None = None
    app_line: int | None = None
    app_has_extraction_rules = False
    app_has_legacy_rules = False
    has_main_action = False

    def start_doctype(*_args: object) -> None:
        raise _DtdRejectedError("XML DOCTYPE/DTD declarations rejected")

    def start_element(name: str, attrs: dict[str, str]) -> None:
        nonlocal root_tag, app_line, app_has_extraction_rules, app_has_legacy_rules, has_main_action
        ln = parser.CurrentLineNumber
        local_name = name.split("|", 1)[-1]
        if root_tag is None:
            root_tag = local_name

        def get_android_attr(local: str) -> str | None:
            return attrs.get(f"{ANDROID_URI}|{local}")

        if local_name == "grant-uri-permission" and root_tag == "manifest":
            # Distinguish literal pathPrefix vs glob pathPattern/pathAdvancedPattern (M17)
            vp = get_android_attr("pathPrefix")
            if vp in {"", "/"}:
                findings.append(Finding("HIGH", "review", "SEC_WILDCARD_URI_GRANT", rel, ln, "Broad grant-uri-permission pathPrefix exposes provider tree; verify merged manifest."))
            for pat_attr in ("pathPattern", "pathAdvancedPattern"):
                val = get_android_attr(pat_attr)
                if val in {"", "/", "/*", ".*", "/.*"}:
                    findings.append(Finding("HIGH", "review", "SEC_WILDCARD_URI_GRANT", rel, ln, f"Broad grant-uri-permission {pat_attr} candidate exposes provider tree; verify merged manifest."))
        elif local_name == "uses-permission" and root_tag == "manifest":
            if get_android_attr("name") == "android.permission.QUERY_ALL_PACKAGES":
                findings.append(Finding("INFO", "review", "SEC_QUERY_ALL_PACKAGES", rel, ln, "QUERY_ALL_PACKAGES requires Google Play justification; prefer targeted <queries>."))
        elif local_name == "action" and root_tag == "manifest":
            if get_android_attr("name") == "android.intent.action.MAIN":
                has_main_action = True
        elif local_name == "application" and root_tag == "manifest":
            app_line = ln
            app_has_extraction_rules = bool(get_android_attr("dataExtractionRules"))
            app_has_legacy_rules = bool(get_android_attr("fullBackupContent"))
            if get_android_attr("debuggable") == "true" and not is_debug_src:
                findings.append(Finding("HIGH", "review", "SEC_MANIFEST_DEBUGGABLE", rel, ln, "android:debuggable=\"true\" in non-debug source manifest; confirm merged release manifest sets false."))
            if get_android_attr("usesCleartextTraffic") == "true" and not is_debug_src:
                findings.append(Finding("HIGH", "review", "SEC_CLEARTEXT_HTTP", rel, ln, "android:usesCleartextTraffic=\"true\" in non-debug source manifest; verify merged release policy."))
        elif local_name in {"base-config", "domain-config"} and root_tag == "network-security-config":
            if attrs.get("cleartextTrafficPermitted") == "true" and not is_debug_src:
                findings.append(Finding("HIGH", "review", "SEC_CLEARTEXT_HTTP", rel, ln, f"{local_name} enables cleartextTrafficPermitted=\"true\" in non-debug network security config."))

    parser.StartDoctypeDeclHandler = start_doctype
    parser.StartElementHandler = start_element
    try:
        parser.Parse(raw_text.lstrip("\ufeff"), True)
    except (expat.ExpatError, _DtdRejectedError):
        return findings, True

    if root_tag == "manifest" and has_main_action and not is_debug_src and app_line is not None:
        if not app_has_extraction_rules:
            findings.append(Finding("INFO", "review", "SEC_ALLOW_BACKUP_REVIEW", rel, app_line, "Launcher manifest omits android:dataExtractionRules (API 31+ cloud/device-transfer exclusion); verify merged manifest."))
        if not app_has_legacy_rules:
            findings.append(Finding("INFO", "review", "SEC_ALLOW_BACKUP_REVIEW", rel, app_line, "Launcher manifest omits android:fullBackupContent (pre-API 31 backup rules if minSdk < 31); verify merged manifest."))

    return findings, False


def _direct_child_blocks(block_exec: str) -> list[tuple[str, int, int, int]]:
    n = len(block_exec)
    depth = 0
    results: list[tuple[str, int, int, int]] = []
    stmt_start = 0
    i = 0
    while i < n:
        ch = block_exec[i]
        if ch == "{":
            if depth == 0:
                header = block_exec[stmt_start:i].strip()
                bs, be, _ = _extract_brace_block(block_exec, i)
                results.append((header, i, bs, be))
                i = be + 1
                stmt_start = i
                continue
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
        elif ch in ";\n" and depth == 0:
            stmt_start = i + 1
        i += 1
    return results


def _strip_nested_braces(exec_text: str) -> str:
    """Replace nested '{ ... }' blocks with spaces preserving character offsets (M18)."""
    out = list(exec_text)
    depth = 0
    for idx, ch in enumerate(exec_text):
        if ch == "{":
            depth += 1
            out[idx] = " "
        elif ch == "}":
            if depth > 0:
                depth -= 1
            out[idx] = " "
        elif depth > 0 and ch != "\n":
            out[idx] = " "
    return "".join(out)


def _check_gradle_and_r8(rel: str, raw_text: str, suffix: str) -> tuple[list[Finding], int]:
    cleaned_raw = raw_text.lstrip("\ufeff")
    findings: list[Finding] = []
    if suffix in {".kts", ".gradle"}:
        lang = "kotlin" if suffix == ".kts" else "gradle"
        exec_text, cf_text, lex_errs = _scan_code_stream(cleaned_raw, lang)
        starts = _line_index(cleaned_raw)

        for m in RE_BUILDCONFIG_SECRET.finditer(cf_text):
            val_expr = m.group(2).strip()
            if not (val_expr.startswith('"') or val_expr.startswith("'")):
                continue
            findings.append(Finding("MEDIUM", "review", "SEC_BUILDCONFIG_SECRET", rel, _line_at(starts, m.start()), "Credential-like string literal in BuildConfig field; keep private secrets off client builds."))

        for bt_m in re.finditer(r"\bbuildTypes\s*\{", exec_text):
            bt_s, bt_e, bt_ok = _extract_brace_block(exec_text, bt_m.end() - 1)
            if not bt_ok:
                lex_errs += 1
                continue
            bt_exec = exec_text[bt_s:bt_e]
            bt_cf = cf_text[bt_s:bt_e]
            for header, h_open, rs, re_idx in _direct_child_blocks(bt_exec):
                h_start = max(0, h_open - len(header) - 20)
                cf_header = bt_cf[h_start:h_open].strip()
                is_release_child = bool(re.search(r"(?:^|\s)release\s*$", header)) or bool(
                    re.search(r'\b(?:getByName|named|create)\s*\(\s*["\']release["\']\s*\)\s*$', cf_header)
                )
                if not is_release_child:
                    continue
                rel_exec = bt_exec[rs:re_idx]
                rel_abs_base = bt_s + rs
                top_rel_exec = _strip_nested_braces(rel_exec)
                bad_min = re.search(
                    r"\b(?:isMinifyEnabled\s*=\s*false|minifyEnabled(?:\s*=\s*|\s+)false)\b",
                    top_rel_exec,
                )
                if bad_min:
                    findings.append(Finding("HIGH", "review", "RELEASE_MINIFY_DISABLED", rel, _line_at(starts, rel_abs_base + bad_min.start()), "Direct release buildType candidate disables minification; verify resolved variant."))
                for sub_hdr, _, os_i, oe_i in _direct_child_blocks(rel_exec):
                    if re.search(r"\boptimization\s*$", sub_hdr):
                        opt_exec = _strip_nested_braces(rel_exec[os_i:oe_i])
                        bad_opt = re.search(r"\benable\s*=\s*false\b", opt_exec)
                        if bad_opt:
                            findings.append(Finding("HIGH", "review", "RELEASE_MINIFY_DISABLED", rel, _line_at(starts, rel_abs_base + os_i + bad_opt.start()), "Direct release optimization { enable = false } disables R8; verify resolved variant."))
        return findings, lex_errs

    if suffix == ".properties":
        eff: dict[str, tuple[str, int]] = {}
        try:
            entries = _parse_java_properties(cleaned_raw)
        except _PropertiesParseError as exc:
            print(f"Error: Malformed .properties escape in {rel}: {exc}", file=sys.stderr)
            return findings, 1
        for key, val, ln in entries:
            eff[key] = (val.strip(), ln)
        if "android.enableR8.fullMode" in eff:
            val, ln = eff["android.enableR8.fullMode"]
            if val.lower() == "false":
                findings.append(Finding("HIGH", "review", "R8_FULL_MODE_DISABLED", rel, ln, "Effective android.enableR8.fullMode=false disables R8 full-mode optimizations."))
        return findings, 0

    if suffix in {".pro", ".keep"}:
        cleaned = _strip_hash_comments(cleaned_raw)
        for idx, line in enumerate(cleaned.splitlines(), 1):
            if re.search(r"^\s*-(?:dontoptimize|dontobfuscate|dontshrink)(?:\s|$)", line):
                findings.append(Finding("MEDIUM", "review", "R8_GLOBAL_DONT_FLAG", rel, idx, "Global -dont* flags disable R8 optimization/obfuscation; verify whether needed only in debug."))
            m_keep = re.match(r"^\s*-keep((?:,[a-z]+)*)\s+(?:class|interface)\s+androidx\.compose\.\*\*", line)
            if m_keep:
                mods = set(m_keep.group(1).split(",")) - {""}
                if not {"allowoptimization", "allowshrinking", "allowobfuscation"}.issubset(mods):
                    findings.append(Finding("MEDIUM", "review", "R8_KEEP_COMPOSE_ALL", rel, idx, "Broad androidx.compose.** keep rule may restrict R8 optimization/shrinking."))
    return findings, 0


# ---------------------------------------------------------------------------
# Path Collection (Exact staged index entries C01/M01/M05, hidden-index M02)
# ---------------------------------------------------------------------------

def _is_reparse_or_symlink(p: Path) -> bool:
    if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
        return True
    if os.name == "nt":
        try:
            attrs = getattr(p.lstat(), "st_file_attributes", 0)
            return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
        except OSError:
            return False
    return False


def _has_symlink_ancestor(root_resolved: Path, path: Path) -> bool:
    cur = path
    while True:
        if _is_reparse_or_symlink(cur):
            return True
        if cur == root_resolved or cur.parent == cur:
            break
        cur = cur.parent
    return False


def _is_eligible_filename(p: Path) -> bool:
    return p.suffix.lower() in CODE_EXTS or p.name == ".env" or p.name.startswith(".env.")


def _validate_candidate(root_resolved: Path, path: Path) -> str:
    try:
        if _is_reparse_or_symlink(path) or _has_symlink_ancestor(root_resolved, path):
            return "unsafe"
        if not path.exists():
            return "missing"
        resolved = path.resolve(strict=True)
        resolved.relative_to(root_resolved)
        if resolved.is_dir():
            return "dir"
        if not resolved.is_file():
            return "unsafe"
        if not _is_eligible_filename(resolved):
            return "unsupported"
        return "ok"
    except ValueError:
        return "unsafe"
    except (OSError, RuntimeError):
        return "error"


def _is_test_parts(parts: tuple[str, ...]) -> bool:
    low = [p.lower() for p in parts]
    for i in range(len(low) - 2):
        if low[i] == "src" and (low[i + 1] in TEST_DIRS or TEST_DIR_PREFIX_RE.match(low[i + 1])):
            return True
    return False


def _is_debug_parts(parts: tuple[str, ...]) -> bool:
    low = [p.lower() for p in parts]
    for i in range(len(low) - 2):
        if low[i] == "src" and DEBUG_DIR_RE.match(low[i + 1]):
            return True
    return False


def _is_watched_config(rel_posix: str) -> bool:
    p = PurePosixPath(rel_posix)
    if p.name in CONFIG_WATCH_EXACT or p.suffix.lower() in {".pro", ".keep"}:
        return True
    low = p.name.lower()
    return any(tok in low for tok in ("network_security", "backup", "data_extraction"))


def _is_git_ignored(root_resolved: Path, rel_posix: str) -> bool:
    try:
        res = subprocess.run(
            ["git", "--literal-pathspecs", "-C", str(root_resolved), "check-ignore", "-q", "--", rel_posix],
            capture_output=True,
            timeout=SUBPROCESS_TIMEOUT_SECS,
            check=False,
        )
        return res.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _parse_name_status_z(raw: bytes) -> tuple[list[str], list[str]]:
    tokens = [os.fsdecode(t) for t in raw.split(b"\0") if t]
    present: list[str] = []
    deleted_old: list[str] = []
    i = 0
    n = len(tokens)
    while i < n:
        status = tokens[i]
        i += 1
        if status.startswith(("R", "C")) and i + 1 < n:
            old_p = tokens[i]
            new_p = tokens[i + 1]
            i += 2
            if status.startswith("R"):
                deleted_old.append(old_p)
            present.append(new_p)
        elif i < n:
            path_p = tokens[i]
            i += 1
            if status == "D":
                deleted_old.append(path_p)
            else:
                present.append(path_p)
    return present, deleted_old


def _count_hidden_index_flags(root_resolved: Path, skip_dirs: set[str]) -> int:
    """Count eligible files hidden via assume-unchanged (lowercase tag) or skip-worktree ('S') without mutating index."""
    res = subprocess.run(
        ["git", "-C", str(root_resolved), "ls-files", "-v", "-z", "--", "."],
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECS,
        check=False,
    )
    if res.returncode != 0:
        raise OSError("git ls-files failed while checking hidden index flags")
    hidden = 0
    for rec in res.stdout.split(b"\0"):
        if len(rec) < 3 or rec[1:2] != b" ":
            continue
        tag = chr(rec[0])
        if tag.islower() or tag == "S":
            rel_s = os.fsdecode(rec[2:])
            p_obj = PurePosixPath(rel_s)
            if not any(part in skip_dirs for part in p_obj.parts) and _is_eligible_filename(Path(p_obj.name)):
                hidden += 1
    return hidden


def _has_unmerged_inputs(root_resolved: Path, skip_dirs: set[str]) -> bool:
    """Reject relevant conflict stages without trying to parse conflict markers as code."""
    result = subprocess.run(
        ["git", "-C", str(root_resolved), "ls-files", "--unmerged", "-z", "--", "."],
        capture_output=True, timeout=SUBPROCESS_TIMEOUT_SECS, check=False,
    )
    if result.returncode != 0:
        raise OSError("git ls-files failed while checking unmerged inputs")
    for record in result.stdout.split(b"\0"):
        if b"\t" not in record:
            continue
        path = PurePosixPath(os.fsdecode(record.split(b"\t", 1)[1]))
        if not any(part in skip_dirs for part in path.parts) and _is_eligible_filename(Path(path.name)):
            return True
    return False


def _read_exact_staged_blobs(
    root_resolved: Path,
    present_paths: list[str],
    skip_dirs: set[str],
    max_file_bytes: int,
    stats: dict[str, object],
) -> list[tuple[str, bytes]]:
    """Resolve exact index entries from single `git ls-files --stage -z` map (C01, M01, M05)."""
    ls_stage = subprocess.run(
        ["git", "-C", str(root_resolved), "ls-files", "--stage", "-z", "--", "."],
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECS,
        check=False,
    )
    if ls_stage.returncode != 0:
        stats["git_errors"] = int(stats["git_errors"]) + 1
        return []

    index_map: dict[str, list[tuple[str, str, str]]] = {}
    for rec in ls_stage.stdout.split(b"\0"):
        if not rec:
            continue
        tab_idx = rec.find(b"\t")
        if tab_idx == -1:
            continue
        meta_part = rec[:tab_idx].decode("ascii", errors="replace").split()
        if len(meta_part) != 3:
            continue
        mode, oid, stage = meta_part
        rel_p = os.fsdecode(rec[tab_idx + 1 :])
        index_map.setdefault(rel_p, []).append((mode, oid, stage))

    candidates: list[tuple[str, str, str]] = []  # (rel_p, mode, oid)
    metadata_blobs: list[tuple[str, bytes]] = []
    for rel_p in present_paths:
        p_obj = PurePosixPath(rel_p)
        if any(part in skip_dirs for part in p_obj.parts):
            continue
        entries = index_map.get(rel_p, [])
        if len(entries) != 1 or entries[0][2] != "0":
            # Missing entry or unmerged conflict stages (1/2/3)
            stats["git_errors"] = int(stats["git_errors"]) + 1
            continue
        mode, oid, _ = entries[0]
        if mode == "120000":
            stats["rejected_unsafe_paths"] = int(stats["rejected_unsafe_paths"]) + 1
            continue
        if mode == "160000":
            stats["excluded_unsupported"] = int(stats["excluded_unsupported"]) + 1
            continue
        if mode not in {"100644", "100755"}:
            stats["git_errors"] = int(stats["git_errors"]) + 1
            continue
        if not _is_eligible_filename(Path(p_obj.name)):
            stats["excluded_unsupported"] = int(stats["excluded_unsupported"]) + 1
            continue
        stats["eligible_found"] = int(stats["eligible_found"]) + 1
        if Path(p_obj.name).suffix.lower() in BINARY_KEYSTORE_EXTS:
            # Only the artifact's presence is analyzed; never fetch an unbounded binary.
            metadata_blobs.append((rel_p, b""))
            continue
        candidates.append((rel_p, mode, oid))

    if not candidates:
        return metadata_blobs

    # Check sizes before reading blobs via git cat-file --batch-check
    oid_input = ("\n".join(c[2] for c in candidates) + "\n").encode("ascii")
    check_res = subprocess.run(
        ["git", "-C", str(root_resolved), "cat-file", "--batch-check"],
        input=oid_input,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECS,
        check=False,
    )
    if check_res.returncode != 0:
        stats["git_errors"] = int(stats["git_errors"]) + 1
        return []
    size_lines = check_res.stdout.decode("ascii", errors="replace").splitlines()
    if len(size_lines) != len(candidates):
        stats["git_errors"] = int(stats["git_errors"]) + 1
        return []

    approved: list[tuple[str, str]] = []
    for (rel_p, _, oid), sline in zip(candidates, size_lines):
        sparts = sline.split()
        if len(sparts) != 3 or sparts[1] != "blob":
            stats["git_errors"] = int(stats["git_errors"]) + 1
            continue
        blob_sz = int(sparts[2])
        if blob_sz > max_file_bytes:
            stats["skipped_oversized"] = int(stats["skipped_oversized"]) + 1
            continue
        approved.append((rel_p, oid))

    if not approved:
        return metadata_blobs

    # Stream approved blobs cleanly in one batch call, parsing exact byte lengths
    batch_in = ("\n".join(oid for _, oid in approved) + "\n").encode("ascii")
    batch_res = subprocess.run(
        ["git", "-C", str(root_resolved), "cat-file", "--batch"],
        input=batch_in,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECS,
        check=False,
    )
    if batch_res.returncode != 0:
        stats["git_errors"] = int(stats["git_errors"]) + 1
        return []

    raw_stream = batch_res.stdout
    pos = 0
    blobs: list[tuple[str, bytes]] = metadata_blobs
    for rel_p, _ in approved:
        nl = raw_stream.find(b"\n", pos)
        if nl == -1:
            stats["git_errors"] = int(stats["git_errors"]) + 1
            break
        hdr = raw_stream[pos:nl].decode("ascii", errors="replace").split()
        pos = nl + 1
        if len(hdr) != 3 or hdr[1] != "blob":
            stats["git_errors"] = int(stats["git_errors"]) + 1
            break
        sz = int(hdr[2])
        blobs.append((rel_p, raw_stream[pos : pos + sz]))
        pos += sz + 1  # skip trailing LF delimiter
    return blobs


def _collect_inputs(
    root_resolved: Path,
    diff_only: bool,
    staged_only: bool,
    base_ref: str,
    strict_diff: bool,
    skip_dirs: set[str],
    max_file_bytes: int,
) -> dict[str, object]:
    stats: dict[str, object] = {
        "files": [],
        "staged_blobs": [],
        "deleted_paths": [],
        "mode": "full",
        "eligible_found": 0,
        "skipped_oversized": 0,
        "rejected_unsafe_paths": 0,
        "missing_selected": 0,
        "hidden_index_files": 0,
        "excluded_unsupported": 0,
        "traversal_errors": 0,
        "git_errors": 0,
        "git_timeouts": 0,
    }

    def accept_disk_path(p: Path, count_selected: bool) -> Path | None:
        outcome = _validate_candidate(root_resolved, p)
        if outcome == "unsafe":
            stats["rejected_unsafe_paths"] = int(stats["rejected_unsafe_paths"]) + 1
            return None
        if outcome == "missing":
            if count_selected:
                stats["missing_selected"] = int(stats["missing_selected"]) + 1
            return None
        if outcome == "error":
            stats["traversal_errors"] = int(stats["traversal_errors"]) + 1
            return None
        if outcome == "unsupported":
            stats["excluded_unsupported"] = int(stats["excluded_unsupported"]) + 1
            return None
        if outcome == "dir":
            return None

        resolved = p.resolve(strict=True)
        if any(part in skip_dirs for part in resolved.relative_to(root_resolved).parts):
            return None
        stats["eligible_found"] = int(stats["eligible_found"]) + 1
        if resolved.suffix.lower() in BINARY_KEYSTORE_EXTS:
            return resolved
        try:
            if resolved.stat().st_size > max_file_bytes:
                stats["skipped_oversized"] = int(stats["skipped_oversized"]) + 1
                return None
            return resolved
        except OSError:
            stats["traversal_errors"] = int(stats["traversal_errors"]) + 1
            return None

    if staged_only:
        try:
            is_git = subprocess.run(
                ["git", "-C", str(root_resolved), "rev-parse", "--is-inside-work-tree"],
                capture_output=True,
                timeout=SUBPROCESS_TIMEOUT_SECS,
                check=False,
            )
            if is_git.returncode != 0:
                stats["mode"] = "git staged (error: not a git repo)"
                stats["git_errors"] = 1
                return stats
            head_rev = subprocess.run(
                ["git", "-C", str(root_resolved), "rev-parse", "--verify", "HEAD"],
                capture_output=True,
                text=True,
                timeout=SUBPROCESS_TIMEOUT_SECS,
                check=False,
            )
            compare_ref = head_rev.stdout.strip() if head_rev.returncode == 0 else EMPTY_TREE_SHA
            st_diff = subprocess.run(
                ["git", "-C", str(root_resolved), "diff", "--cached", "--relative", "--name-status", "-z", compare_ref, "--", "."],
                capture_output=True,
                timeout=SUBPROCESS_TIMEOUT_SECS,
                check=False,
            )
            if st_diff.returncode != 0:
                stats["mode"] = "git staged (error)"
                stats["git_errors"] = 1
                return stats
            present, deleted = _parse_name_status_z(st_diff.stdout)
            stats["deleted_paths"] = deleted
            stats["mode"] = f"git staged (index vs {'HEAD' if head_rev.returncode == 0 else 'EMPTY'})"
            stats["staged_blobs"] = _read_exact_staged_blobs(
                root_resolved, present, skip_dirs, max_file_bytes, stats
            )
            return stats
        except subprocess.TimeoutExpired:
            stats["mode"] = "git staged (timeout)"
            stats["git_timeouts"] = 1
            return stats
        except OSError as exc:
            stats["mode"] = f"git staged (error: {_sanitize_text(str(exc))})"
            stats["git_errors"] = 1
            return stats

    if diff_only:
        try:
            is_git = subprocess.run(
                ["git", "-C", str(root_resolved), "rev-parse", "--is-inside-work-tree"],
                capture_output=True,
                timeout=SUBPROCESS_TIMEOUT_SECS,
                check=False,
            )
            if is_git.returncode != 0:
                if strict_diff:
                    stats["mode"] = "git diff (error: not a git repo)"
                    stats["git_errors"] = 1
                    return stats
                print("Warning: not inside a git worktree; falling back to full scan.", file=sys.stderr)
            else:
                if _has_unmerged_inputs(root_resolved, skip_dirs):
                    stats["mode"] = "git diff (error: unmerged inputs)"
                    stats["git_errors"] = 1
                    return stats
                stats["hidden_index_files"] = _count_hidden_index_flags(root_resolved, skip_dirs)
                rev = subprocess.run(
                    ["git", "-C", str(root_resolved), "rev-parse", "--verify", "--end-of-options", f"{base_ref}^{{commit}}"],
                    capture_output=True,
                    text=True,
                    timeout=SUBPROCESS_TIMEOUT_SECS,
                    check=False,
                )
                if rev.returncode == 0:
                    commit_sha = rev.stdout.strip()
                    diff_res = subprocess.run(
                        ["git", "-C", str(root_resolved), "diff", "--relative", "--name-status", "-z", commit_sha, "--", "."],
                        capture_output=True,
                        timeout=SUBPROCESS_TIMEOUT_SECS,
                        check=False,
                    )
                    untracked_res = subprocess.run(
                        ["git", "-C", str(root_resolved), "ls-files", "--others", "--exclude-standard", "-z", "--", "."],
                        capture_output=True,
                        timeout=SUBPROCESS_TIMEOUT_SECS,
                        check=False,
                    )
                    if diff_res.returncode == 0 and untracked_res.returncode == 0:
                        present, deleted = _parse_name_status_z(diff_res.stdout)
                        untracked = [os.fsdecode(b) for b in untracked_res.stdout.split(b"\0") if b]
                        seen: set[Path] = set()
                        files: list[Path] = []
                        for rel_str in present + untracked:
                            res_p = accept_disk_path(root_resolved / rel_str, count_selected=True)
                            if res_p and res_p not in seen:
                                seen.add(res_p)
                                files.append(res_p)
                        stats["files"] = files
                        stats["deleted_paths"] = deleted
                        stats["mode"] = f"git diff ({_sanitize_text(base_ref)}@{commit_sha[:8]})"
                        return stats
                    stats["mode"] = "git diff (error)"
                    stats["git_errors"] = 1
                    return stats

                sym_head = subprocess.run(
                    ["git", "-C", str(root_resolved), "symbolic-ref", "-q", "HEAD"],
                    capture_output=True,
                    timeout=SUBPROCESS_TIMEOUT_SECS,
                    check=False,
                )
                has_any_commit = subprocess.run(
                    ["git", "-C", str(root_resolved), "rev-parse", "--verify", "HEAD"],
                    capture_output=True,
                    timeout=SUBPROCESS_TIMEOUT_SECS,
                    check=False,
                )
                is_unborn = base_ref == "HEAD" and sym_head.returncode == 0 and has_any_commit.returncode != 0
                if not is_unborn:
                    stats["mode"] = f"git diff (invalid --base {_sanitize_text(base_ref)})"
                    stats["git_errors"] = 1
                    return stats
                ls_all = subprocess.run(
                    ["git", "-C", str(root_resolved), "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", "."],
                    capture_output=True,
                    timeout=SUBPROCESS_TIMEOUT_SECS,
                    check=False,
                )
                if ls_all.returncode != 0:
                    stats["mode"] = "git diff (unborn HEAD error)"
                    stats["git_errors"] = 1
                    return stats
                seen_u: set[Path] = set()
                files_u: list[Path] = []
                for raw_b in ls_all.stdout.split(b"\0"):
                    if not raw_b:
                        continue
                    res_p = accept_disk_path(root_resolved / os.fsdecode(raw_b), count_selected=True)
                    if res_p and res_p not in seen_u:
                        seen_u.add(res_p)
                        files_u.append(res_p)
                stats["files"] = files_u
                stats["mode"] = "git diff (unborn HEAD -> working tree)"
                return stats
        except subprocess.TimeoutExpired:
            if strict_diff:
                stats["mode"] = "git diff (timeout)"
                stats["git_timeouts"] = 1
                return stats
            print("Warning: git timed out; falling back to full scan.", file=sys.stderr)
        except OSError as exc:
            if strict_diff:
                stats["mode"] = f"git diff (error: {_sanitize_text(str(exc))})"
                stats["git_errors"] = 1
                return stats
            print(f"Warning: git unavailable ({_sanitize_text(str(exc))}); falling back to full scan.", file=sys.stderr)

    collected: list[Path] = []

    def on_walk_err(_err: OSError) -> None:
        stats["traversal_errors"] = int(stats["traversal_errors"]) + 1

    for dirpath, dirnames, filenames in os.walk(root_resolved, followlinks=False, onerror=on_walk_err):
        kept_dirs: list[str] = []
        for d in dirnames:
            dp = Path(dirpath) / d
            if _is_reparse_or_symlink(dp):
                stats["rejected_unsafe_paths"] = int(stats["rejected_unsafe_paths"]) + 1
                continue
            if d not in skip_dirs:
                kept_dirs.append(d)
        dirnames[:] = kept_dirs
        for fname in filenames:
            res_p = accept_disk_path(Path(dirpath) / fname, count_selected=False)
            if res_p:
                collected.append(res_p)

    stats["files"] = collected
    stats["mode"] = "full (git fallback)" if diff_only else "full"
    return stats


def _scan_single_payload(
    rel_posix: str,
    parts: tuple[str, ...],
    file_name: str,
    raw_bytes: bytes | None,
    root_resolved: Path,
    staged_only: bool,
    include_style_hints: bool,
) -> tuple[list[Finding], int, int, int, int]:
    suffix = Path(file_name).suffix.lower()
    rel_safe = _sanitize_text(rel_posix)
    if suffix in BINARY_KEYSTORE_EXTS:
        return _check_raw_secrets(rel_safe, "", False, file_name, is_binary_keystore=True), 0, 0, 0, 0

    assert raw_bytes is not None
    try:
        raw_text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        print(f"Error: UTF-8 decode failed for {rel_safe}: {_sanitize_text(str(exc))}", file=sys.stderr)
        return [], 1, 0, 0, 0

    is_test = _is_test_parts(parts)
    is_debug_src = _is_debug_parts(parts)
    ignored_local = (
        not staged_only
        and file_name == "local.properties"
        and _is_git_ignored(root_resolved, rel_posix)
    )
    findings = _check_raw_secrets(rel_safe, raw_text, ignored_local, file_name)
    parse_err = 0
    lex_err = 0
    u_calls = 0

    if suffix in {".kt", ".java"}:
        lang = "kotlin" if suffix == ".kt" else "java"
        if lang == "java" and re.search(r"\\u+[0-9a-fA-F]{4}", raw_text):
            # Java preprocesses Unicode escapes before comments or strings are recognized.
            # Conservatively delegate all such candidates, including masked ones, to Lint.
            u_calls += 1
            print(f"Error: Java Unicode preprocessing requires authoritative analysis in {rel_safe}.", file=sys.stderr)
        exec_text, cf_text, le = _scan_code_stream(raw_text, lang)
        lex_err += le
        starts = _line_index(raw_text)
        kt_findings, unresolved = _check_kotlin_java(
            rel_safe, exec_text, cf_text, starts, is_test, include_style_hints
        )
        u_calls += unresolved
        findings.extend(kt_findings)
    elif suffix == ".xml":
        xml_findings, x_err = _check_xml(rel_safe, raw_text, is_debug_src)
        findings.extend(xml_findings)
        if x_err:
            parse_err += 1
            print(f"Error: Malformed or rejected XML in {rel_safe}.", file=sys.stderr)
    elif suffix in {".kts", ".gradle", ".properties", ".pro", ".keep"}:
        g_findings, g_lex = _check_gradle_and_r8(rel_safe, raw_text, suffix)
        findings.extend(g_findings)
        lex_err += g_lex

    return findings, 0, parse_err, lex_err, u_calls


def _read_bounded_bytes(file_path: Path, max_file_bytes: int) -> tuple[bytes | None, bool, OSError | None]:
    """Read at most max_file_bytes + 1 bytes from opened handle to prevent growth-race OOM (M05)."""
    try:
        with file_path.open("rb") as fh:
            data = fh.read(max_file_bytes + 1)
        if len(data) > max_file_bytes:
            return None, True, None
        return data, False, None
    except OSError as exc:
        return None, False, exc


def scan_repo(
    root: Path,
    diff_only: bool = False,
    staged_only: bool = False,
    base_ref: str = "HEAD",
    strict_diff: bool = False,
    include_style_hints: bool = False,
    allow_oversized_skip: bool = False,
    exclude_dirs: set[str] | None = None,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> tuple[list[Finding], dict[str, int | str]]:
    if max_file_bytes <= 0:
        raise ValueError("--max-file-bytes must be positive")
    if _is_reparse_or_symlink(root):
        return [], {
            "schemaVersion": AUDIT_SCHEMA_VERSION,
            "mode": "error (symlink root rejected)",
            "status": "INCOMPLETE_ERROR",
            "eligible_found": 0,
            "scanned": 0,
            "skipped_oversized": 0,
            "rejected_unsafe_paths": 1,
            "missing_selected": 0,
            "hidden_index_files": 0,
            "excluded_unsupported": 0,
            "traversal_errors": 0,
            "git_errors": 0,
            "git_timeouts": 0,
            "unreadable": 0,
            "decode_errors": 0,
            "parse_errors": 0,
            "lexer_errors": 0,
            "unparsed_calls": 0,
        }

    root_resolved = root.resolve(strict=True)
    skip_dirs = set(DEFAULT_SKIP_DIRS) | (exclude_dirs or set())
    cstats = _collect_inputs(
        root_resolved, diff_only, staged_only, base_ref, strict_diff, skip_dirs, max_file_bytes
    )

    findings: list[Finding] = []
    scanned = 0
    unreadable = 0
    decode_errors = 0
    parse_errors = 0
    lexer_errors = 0
    unparsed_calls = 0
    skipped_oversized = int(cstats["skipped_oversized"])  # type: ignore[arg-type]

    for d_path in cstats["deleted_paths"]:  # type: ignore[attr-defined]
        if _is_watched_config(d_path):
            findings.append(
                Finding(
                    "INFO",
                    "review",
                    "CONFIG_FILE_DELETED_REVIEW",
                    _sanitize_text(d_path),
                    None,
                    "Security/build config file deleted or renamed away vs base; verify remaining variant config.",
                )
            )

    for rel_p, blob in cstats["staged_blobs"]:  # type: ignore[attr-defined]
        p_obj = PurePosixPath(rel_p)
        f_list, d_err, p_err, l_err, u_err = _scan_single_payload(
            rel_p, p_obj.parts, p_obj.name, blob, root_resolved, True, include_style_hints
        )
        scanned += 1
        findings.extend(f_list)
        decode_errors += d_err
        parse_errors += p_err
        lexer_errors += l_err
        unparsed_calls += u_err

    for file_path in cstats["files"]:  # type: ignore[attr-defined]
        rel_path_obj = file_path.relative_to(root_resolved)
        rel_posix = rel_path_obj.as_posix()
        raw_bytes: bytes | None = None
        if file_path.suffix.lower() not in BINARY_KEYSTORE_EXTS:
            raw_bytes, grew_oversized, read_exc = _read_bounded_bytes(file_path, max_file_bytes)
            if grew_oversized:
                skipped_oversized += 1
                continue
            if read_exc is not None:
                unreadable += 1
                print(f"Error: Cannot read {_sanitize_text(rel_posix)}: {_sanitize_text(str(read_exc))}", file=sys.stderr)
                continue
        f_list, d_err, p_err, l_err, u_err = _scan_single_payload(
            rel_posix, rel_path_obj.parts, file_path.name, raw_bytes, root_resolved, False, include_style_hints
        )
        scanned += 1
        findings.extend(f_list)
        decode_errors += d_err
        parse_errors += p_err
        lexer_errors += l_err
        unparsed_calls += u_err

    mode_str = str(cstats["mode"])
    rejected_unsafe = int(cstats["rejected_unsafe_paths"])  # type: ignore[arg-type]
    missing_selected = int(cstats["missing_selected"])  # type: ignore[arg-type]
    hidden_index = int(cstats["hidden_index_files"])  # type: ignore[arg-type]
    traversal_errors = int(cstats["traversal_errors"])  # type: ignore[arg-type]
    git_errors = int(cstats["git_errors"])  # type: ignore[arg-type]
    git_timeouts = int(cstats["git_timeouts"])  # type: ignore[arg-type]

    has_error = bool(
        git_errors or git_timeouts or unreadable or decode_errors or parse_errors or lexer_errors or unparsed_calls or traversal_errors
    )
    has_incomplete_cov = bool(
        rejected_unsafe > 0
        or missing_selected > 0
        or hidden_index > 0
        or (skipped_oversized > 0 and not allow_oversized_skip)
    )

    if has_error:
        status = "INCOMPLETE_ERROR"
    elif has_incomplete_cov:
        status = "INCOMPLETE_COVERAGE"
    elif scanned == 0 and not findings:
        status = "EMPTY_FULL_SCAN" if "full" in mode_str else "NO_APPLICABLE_FILES"
    elif skipped_oversized > 0 and allow_oversized_skip:
        status = "PARTIAL_ALLOWED"
    else:
        status = "OK"

    sev_order = {"HIGH": 0, "MEDIUM": 1, "INFO": 2}
    findings.sort(key=lambda f: (sev_order.get(f.severity, 9), f.path, f.line or 0, f.rule_id, f.message))

    meta: dict[str, int | str] = {
        "schemaVersion": AUDIT_SCHEMA_VERSION,
        "mode": mode_str,
        "status": status,
        "eligible_found": int(cstats["eligible_found"]),  # type: ignore[arg-type]
        "scanned": scanned,
        "skipped_oversized": skipped_oversized,
        "rejected_unsafe_paths": rejected_unsafe,
        "missing_selected": missing_selected,
        "hidden_index_files": hidden_index,
        "excluded_unsupported": int(cstats["excluded_unsupported"]),  # type: ignore[arg-type]
        "traversal_errors": traversal_errors,
        "git_errors": git_errors,
        "git_timeouts": git_timeouts,
        "unreadable": unreadable,
        "decode_errors": decode_errors,
        "parse_errors": parse_errors,
        "lexer_errors": lexer_errors,
        "unparsed_calls": unparsed_calls,
    }
    return findings, meta


def is_scannable(root_resolved: Path, path: Path) -> bool:
    return _validate_candidate(root_resolved, path) == "ok"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Heuristic pre-screening helper for Android/Kotlin/Java/XML/Gradle repos."
    )
    parser.add_argument("root", nargs="?", default=".", help="Project root directory (must not be a symlink/junction)")
    parser.add_argument("--diff", action="store_true", help="Scan Git-visible working-tree changes + untracked files vs --base")
    parser.add_argument("--staged", action="store_true", help="Scan staged Git index blobs vs HEAD (mutually exclusive with --diff)")
    parser.add_argument("--base", default="HEAD", help="Git commit/ref for --diff comparison (default: HEAD)")
    parser.add_argument("--strict-diff", action="store_true", help="Exit 2 if --diff cannot inspect git instead of falling back")
    parser.add_argument("--fail-on-high", action="store_true", help="Exit 1 on confirmed HIGH findings (or review HIGH with --fail-unresolved)")
    parser.add_argument("--fail-on-medium", action="store_true", help="Exit 1 on confirmed HIGH/MEDIUM findings (or review HIGH/MEDIUM with --fail-unresolved)")
    parser.add_argument("--fail-unresolved", action="store_true", help="Include 'review'-confidence HIGH/MEDIUM findings toward failure thresholds (INFO excluded)")
    parser.add_argument("--include-style-hints", action="store_true", help="Include opt-in Compose animation/gradient hints")
    parser.add_argument("--allow-oversized-skip", action="store_true", help="Emit PARTIAL_ALLOWED instead of exit 2 when eligible files exceed --max-file-bytes")
    parser.add_argument("--exclude-dir", action="append", default=[], help="Additional directory names to prune")
    parser.add_argument("--max-file-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES, help="Positive max text file bytes (default: 2097152)")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = parser.parse_args()

    if args.diff and args.staged:
        print("Error: --diff and --staged are mutually exclusive.", file=sys.stderr)
        return 2
    if args.max_file_bytes <= 0:
        print("Error: --max-file-bytes must be positive.", file=sys.stderr)
        return 2

    root = Path(args.root)
    if _is_reparse_or_symlink(root):
        print(f"Error: symlink/reparse root rejected: {_sanitize_text(str(root))}", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"Error: root directory not found: {_sanitize_text(str(root))}", file=sys.stderr)
        return 2

    findings, meta = scan_repo(
        root,
        diff_only=args.diff,
        staged_only=args.staged,
        base_ref=args.base,
        strict_diff=args.strict_diff,
        include_style_hints=args.include_style_hints,
        allow_oversized_skip=args.allow_oversized_skip,
        exclude_dirs=set(args.exclude_dir),
        max_file_bytes=args.max_file_bytes,
    )

    counts = {"HIGH": 0, "MEDIUM": 0, "INFO": 0}
    confirmed_counts = {"HIGH": 0, "MEDIUM": 0, "INFO": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
        if f.confidence == "confirmed":
            confirmed_counts[f.severity] = confirmed_counts.get(f.severity, 0) + 1

    high_hit = counts["HIGH"] if args.fail_unresolved else confirmed_counts["HIGH"]
    med_hit = (counts["HIGH"] + counts["MEDIUM"]) if args.fail_unresolved else (confirmed_counts["HIGH"] + confirmed_counts["MEDIUM"])
    threshold_reached = bool((args.fail_on_high and high_hit > 0) or (args.fail_on_medium and med_hit > 0))

    if args.json:
        payload = {
            "schemaVersion": AUDIT_SCHEMA_VERSION,
            "meta": meta,
            "thresholdReached": threshold_reached,
            "counts": counts,
            "confirmedCounts": confirmed_counts,
            "findings": [f.__dict__ for f in findings],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"android_audit: status={meta['status']} scanned={meta['scanned']}/{meta['eligible_found']} ({meta['mode']}) in {_sanitize_text(str(root.resolve()))} "
            f"[oversized={meta['skipped_oversized']}, unsafe={meta['rejected_unsafe_paths']}, missing={meta['missing_selected']}, hidden_idx={meta['hidden_index_files']}, "
            f"traversal_err={meta['traversal_errors']}, git_err={meta['git_errors']}, git_timeout={meta['git_timeouts']}, "
            f"unreadable={meta['unreadable']}, decode_err={meta['decode_errors']}, parse_err={meta['parse_errors']}, lexer_err={meta['lexer_errors']}, unparsed_calls={meta['unparsed_calls']}]"
        )
        for f in findings:
            loc = f"{f.path}:{f.line}" if f.line is not None else f.path
            print(f"[{f.severity}/{f.confidence}] {f.rule_id} {loc} — {f.message}")
        print(
            f"\nSummary: {len(findings)} heuristic findings "
            f"(HIGH={counts['HIGH']} [confirmed={confirmed_counts['HIGH']}], "
            f"MEDIUM={counts['MEDIUM']} [confirmed={confirmed_counts['MEDIUM']}], INFO={counts['INFO']})"
        )

    if meta["status"] in {"INCOMPLETE_ERROR", "INCOMPLETE_COVERAGE", "EMPTY_FULL_SCAN"}:
        return 2
    if threshold_reached:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
