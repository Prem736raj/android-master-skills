"""Table-driven and Git integration regression tests for android_audit.py v1.6.0."""

from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "skills" / "android-master" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import android_audit  # noqa: E402


class AndroidAuditTests(unittest.TestCase):
    def _assert_catalog_conformance(self, findings: list[android_audit.Finding]) -> None:
        for f in findings:
            meta = android_audit.RULE_BY_ID.get(f.rule_id)
            self.assertIsNotNone(meta, f"Unknown rule_id emitted: {f.rule_id}")
            assert meta is not None
            self.assertIn(f.severity, meta.severities, f"{f.rule_id} unexpected severity {f.severity}")
            self.assertEqual(f.confidence, meta.confidence, f"{f.rule_id} unexpected confidence {f.confidence}")

    def _scan_single(self, rel_path: str, content: str | bytes, **kwargs):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = root / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                target.write_bytes(content)
            else:
                target.write_text(content, encoding="utf-8")
            findings, meta = android_audit.scan_repo(root, **kwargs)
            self._assert_catalog_conformance(findings)
            return findings, meta

    def _run_cli(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "android_audit.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def _init_git(self, root: Path) -> None:
        subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "t@e.com"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "T"], check=True)

    def test_c01_exact_staged_blob_bracket_filename_and_nested_module(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve(strict=True)
            self._init_git(root)
            mod = root / "app"
            mod.mkdir()
            (mod / "z1.kt").write_text("val clean = 1\n", encoding="utf-8")
            (mod / "z[1].kt").write_text("val clean = 2\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "init"], check=True)

            tok = "sk-1234567890abcdefghijklmnop"
            (mod / "z[1].kt").write_text(f'val leaked = "{tok}"\n', encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "--literal-pathspecs", "add", "app/z[1].kt"], check=True)

            for scan_root in (root, mod):
                with self.subTest(scan_root=scan_root.name):
                    res = self._run_cli([str(scan_root), "--staged", "--fail-on-high", "--fail-unresolved", "--json"])
                    self.assertEqual(res.returncode, 1)
                    payload = json.loads(res.stdout)
                    self.assertTrue(payload["thresholdReached"])
                    self.assertEqual(payload["counts"]["HIGH"], 1)
                    self.assertIn("z[1].kt", payload["findings"][0]["path"])
                    self.assertNotIn(tok, res.stdout)

    def test_m01_staged_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve(strict=True)
            self._init_git(root)
            (root / "ok.kt").write_text("val x = 1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "init"], check=True)

            # Inject a staged 120000 symlink entry directly into index without OS symlink privilege
            blob_oid = subprocess.check_output(
                ["git", "-C", str(root), "hash-object", "-w", "--stdin"],
                input=b"/etc/passwd",
            ).decode().strip()
            subprocess.run(
                ["git", "-C", str(root), "update-index", "--add", "--cacheinfo", f"120000,{blob_oid},z.kt"],
                check=True,
            )
            res_sym = self._run_cli([str(root), "--staged", "--json"])
            self.assertEqual(res_sym.returncode, 2)
            payload_sym = json.loads(res_sym.stdout)
            self.assertEqual(payload_sym["meta"]["status"], "INCOMPLETE_COVERAGE")
            self.assertEqual(payload_sym["meta"]["rejected_unsafe_paths"], 1)

    def test_m02_m03_m05_n02_hidden_index_missing_selected_bounded_read_and_partial_allowed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve(strict=True)
            self._init_git(root)
            a_kt = root / "A.kt"
            a_kt.write_text("val a = 1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "init"], check=True)

            # M02: assume-unchanged hides working-tree change -> INCOMPLETE_COVERAGE (exit 2)
            subprocess.run(["git", "-C", str(root), "update-index", "--assume-unchanged", "A.kt"], check=True)
            a_kt.write_text('val tok = "sk-1234567890abcdefghijklmnop"\n', encoding="utf-8")
            res_hid = self._run_cli([str(root), "--diff", "--strict-diff", "--json"])
            self.assertEqual(res_hid.returncode, 2)
            self.assertEqual(json.loads(res_hid.stdout)["meta"]["hidden_index_files"], 1)

        # N02 + M05: one small safe file + one oversized file -> INCOMPLETE_COVERAGE default vs PARTIAL_ALLOWED
        with tempfile.TemporaryDirectory() as td2:
            root2 = Path(td2)
            (root2 / "Ok.kt").write_text("val ok = 1\n", encoding="utf-8")
            (root2 / "Big.kt").write_text("val big = 1\n" * 50, encoding="utf-8")

            res_def = self._run_cli([str(root2), "--max-file-bytes", "80", "--json"])
            self.assertEqual(res_def.returncode, 2)
            self.assertEqual(json.loads(res_def.stdout)["meta"]["status"], "INCOMPLETE_COVERAGE")

            res_part = self._run_cli([str(root2), "--max-file-bytes", "80", "--allow-oversized-skip", "--json"])
            self.assertEqual(res_part.returncode, 0)
            self.assertEqual(json.loads(res_part.stdout)["meta"]["status"], "PARTIAL_ALLOWED")

        # M05 bounded read helper rejects file growing past cap after stat
        with tempfile.TemporaryDirectory() as td3:
            p3 = Path(td3) / "G.kt"
            p3.write_bytes(b"a" * 50)
            data, over, exc = android_audit._read_bounded_bytes(p3, 20)
            self.assertIsNone(data)
            self.assertTrue(over)
            self.assertIsNone(exc)

        # M03 missing_selected sets INCOMPLETE_COVERAGE even when other files scan OK
        with tempfile.TemporaryDirectory() as td4:
            r4 = Path(td4).resolve(strict=True)
            self._init_git(r4)
            (r4 / "Present.kt").write_text("val x = 1\n", encoding="utf-8")
            gone = r4 / "Vanished.kt"
            gone.write_text("val y = 2\n", encoding="utf-8")
            gone.unlink()
            orig_val = android_audit._validate_candidate
            with patch.object(
                android_audit,
                "_validate_candidate",
                side_effect=lambda rt, p: "missing" if p.name == "Present.kt" else orig_val(rt, p),
            ):
                _, meta4 = android_audit.scan_repo(r4, diff_only=True)
                self.assertEqual(meta4["missing_selected"], 1)
                self.assertEqual(meta4["status"], "INCOMPLETE_COVERAGE")

    def test_m04_windows_reparse_attribute_detection(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "Dummy.kt"
            p.write_text("val x = 1", encoding="utf-8")

            class FakeStat:
                st_file_attributes = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)

            with patch("os.name", "nt"), patch.object(Path, "is_symlink", return_value=False), patch.object(Path, "lstat", return_value=FakeStat()):
                self.assertTrue(android_audit._is_reparse_or_symlink(p))

    def test_m06_m07_gemini_pending_intent_table(self):
        cases = [
            ("qualified_or", "val x = PendingIntent.getActivity(c, 0, i, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)", set()),
            ("parenthesized_or", "val x = PendingIntent.getActivity(c, 0, i, (PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT))", set()),
            ("shadowed_bare", "fun f(FLAG_IMMUTABLE: Int) = PendingIntent.getActivity(c, 0, i, FLAG_IMMUTABLE)", {"PI_MUTABILITY_UNRESOLVED"}),
            ("mixed_precedence", "val x = PendingIntent.getActivity(c, 0, i, PendingIntent.FLAG_IMMUTABLE or 0 and 0)", {"PI_MUTABILITY_UNRESOLVED"}),
            ("shift_58", "val x = PendingIntent.getActivity(c, 0, i, 1 shl 58)", {"PI_MUTABILITY_UNRESOLVED"}),
            ("cond", "val x = PendingIntent.getActivity(c, 0, i, if (b) PendingIntent.FLAG_IMMUTABLE else 0)", {"PI_MUTABILITY_UNRESOLVED"}),
            ("same_line_two_calls", "val a = PendingIntent.getActivity(c,0,i,0); val b = getActivity(c,0,j,0)", {"SEC_PENDING_INTENT_NO_FLAG"}),
        ]
        for label, body, expected_ids in cases:
            with self.subTest(label=label):
                src = "import android.app.PendingIntent.*\n" + body + "\n"
                findings, _ = self._scan_single("app/src/main/java/P.kt", src)
                got = {f.rule_id for f in findings}
                if not expected_ids:
                    self.assertEqual(got, set())
                else:
                    self.assertEqual(got, expected_ids)
                if label == "same_line_two_calls":
                    self.assertEqual(len(findings), 2)

    def test_m08_m09_gemini_sql_table(self):
        cases = [
            ("currency_raw", 'db.execSQL("""SELECT \'$100\'""")', []),
            ("two_dollar_literal", 'db.execSQL($$"SELECT \'$literal\'")', []),
            ("consecutive_dollar_interpolates", 'db.execSQL("SELECT * FROM t WHERE n = \'$$user\'")', [("SQL_DYNAMIC_QUERY", "HIGH")]),
            ("backtick_short_tpl", 'db.execSQL("SELECT * FROM t WHERE n = \'$`user`\'")', [("SQL_DYNAMIC_QUERY", "HIGH")]),
            ("trim_indent_raw", 'db.execSQL("""\n  DELETE FROM u WHERE id = $id\n""".trimIndent())', [("SQL_DYNAMIC_QUERY", "HIGH")]),
            ("wrapped_helper_medium", 'db.execSQL(buildQuery(user))', [("SQL_CONSTRUCTION_REVIEW", "MEDIUM")]),
        ]
        for label, stmt, expected in cases:
            with self.subTest(label=label):
                findings, _ = self._scan_single("app/src/main/java/Sql.kt", f"fun f(id: Int, user: String) {{ {stmt} }}\n")
                sql_res = [(f.rule_id, f.severity) for f in findings if f.rule_id.startswith("SQL_")]
                self.assertEqual(sql_res, expected)

    def test_m10_m11_m12_m13_properties_escapes_pem_and_secrets_table(self):
        # M10: \u0065 escape in key AND value + malformed \uZZZZ -> error
        f_esc1, _ = self._scan_single("gradle.properties", "android.enableR8.fullMod\\u0065=false\n")
        self.assertEqual([f.rule_id for f in f_esc1], ["R8_FULL_MODE_DISABLED"])
        f_esc2, _ = self._scan_single("gradle.properties", "android.enableR8.fullMode=fals\\u0065\n")
        self.assertEqual([f.rule_id for f in f_esc2], ["R8_FULL_MODE_DISABLED"])
        _, meta_bad = self._scan_single("gradle.properties", "bad=\\uZZZZ\n")
        self.assertEqual(meta_bad["status"], "INCOMPLETE_ERROR")

        # M11 + Gemini minor: $ inside password value, prefixed key, multiline Kotlin assignment
        f_p, _ = self._scan_single("local.properties", "openai_api_key=abc$defgh123\n")
        self.assertEqual([(f.rule_id, f.severity) for f in f_p], [("SEC_HARDCODED_CREDENTIAL", "HIGH")])

        f_ml, _ = self._scan_single("app/K.kt", 'val apiKey =\n    "multilineSecret99"\n')
        self.assertEqual([f.rule_id for f in f_ml], ["SEC_HARDCODED_CREDENTIAL"])

        # M12: .env PUBLIC_KEY ignored, API_KEY -> review (not confirmed!)
        f_env, _ = self._scan_single(".env", "PUBLIC_KEY=publicvalue\nAPI_KEY=example_value_123\n")
        self.assertEqual([(f.rule_id, f.confidence) for f in f_env], [("SEC_DOTENV_SECRET", "review")])

        # M13: public cert >8192 bytes before late PRIVATE KEY block
        pem_bundle = ("-----BEGIN CERTIFICATE-----\n" + ("A" * 9000) + "\n-----END CERTIFICATE-----\n"
                      "-----BEGIN PRIVATE KEY-----\nMIIE...\n-----END PRIVATE KEY-----\n")
        f_pem, _ = self._scan_single("certs/bundle.pem", pem_bundle)
        self.assertEqual([f.rule_id for f in f_pem], ["SEC_PRIVATE_KEY_FILE"])

    def test_m14_m15_m17_m18_crypto_webview_xml_gradle_table(self):
        # M14: Kotlin \u0045CB decoded inside string; Java Ciph\u0065r -> unparsed_calls
        f_k, _ = self._scan_single("app/C.kt", 'val c = Cipher.getInstance("AES/\\u0045CB/PKCS5Padding")\n')
        self.assertEqual([f.rule_id for f in f_k], ["SEC_WEAK_CIPHER"])
        _, meta_ju = self._scan_single("app/J.java", 'class J { void f() { Ciph\\u0065r.getInstance("AES/ECB/PKCS5Padding"); } }\n')
        self.assertEqual(meta_ju["unparsed_calls"], 1)
        self.assertEqual(meta_ju["status"], "INCOMPLETE_ERROR")

        # M15 + Gemini SSL/WebView: multiline '=' + handler!!.proceed() + multiline class constructor with interface
        wv = """
        class AppWebViewClient(
            private val onCrash: () -> Unit,
        ) : WebViewClient(), MyMarker {
            override fun onRenderProcessGone(v: WebView?, d: RenderProcessGoneDetail?) = true
            override fun onReceivedSslError(v: WebView?, handler: SslErrorHandler?, e: SslError?) =
                handler!!.proceed()
        }
        """
        f_wv, _ = self._scan_single("app/W.kt", wv)
        self.assertEqual(
            [f.rule_id for f in f_wv],
            ["SEC_WEBVIEW_SSL_PROCEED", "KOTLIN_DOUBLE_BANG"],
        )

        # M17: pathPrefix=".*" is literal prefix, NOT pattern wildcard
        xml = """<manifest xmlns:android="http://schemas.android.com/apk/res/android">
          <application>
            <provider android:name=".P" android:exported="false" android:authorities="a">
              <grant-uri-permission android:pathPrefix=".*" />
            </provider>
          </application>
        </manifest>"""
        f_x, _ = self._scan_single("app/AndroidManifest.xml", xml)
        self.assertEqual(f_x, [])

        # M18 + Gemini: Groovy minifyEnabled = false vs nested inner block inside release
        g_bad, _ = self._scan_single("app/build.gradle", "android { buildTypes { release { minifyEnabled = false } } }\n")
        self.assertEqual([f.rule_id for f in g_bad], ["RELEASE_MINIFY_DISABLED"])

        g_ok, _ = self._scan_single("app/build.gradle.kts", "android { buildTypes { release { innerHelper { isMinifyEnabled = false } } } }\n")
        self.assertEqual(g_ok, [])

    def test_continuity_unborn_invalid_base_rename_commit_runblocking_and_lexer_exit2(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve(strict=True)
            subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.email", "t@e.com"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.name", "T"], check=True)

            ufile = root / "app" / "src" / "main" / "java" / "Café.kt"
            ufile.parent.mkdir(parents=True, exist_ok=True)
            ufile.write_text('val tok = "sk-1234567890abcdefghijklmnop"\n', encoding="utf-8")

            # Unborn HEAD + --diff finds sk- token -> exit 1
            res_u = self._run_cli([str(root), "--diff", "--fail-on-high", "--fail-unresolved"])
            self.assertEqual(res_u.returncode, 1)

            # Invalid explicit --base -> exit 2
            res_b = self._run_cli([str(root), "--diff", "--base", "missing-ref"])
            self.assertEqual(res_b.returncode, 2)

            # Unclosed comment -> INCOMPLETE_ERROR -> exit 2
            ufile.write_text("/* unclosed comment\nval ok = 1\n", encoding="utf-8")
            res_lex = self._run_cli([str(root)])
            self.assertEqual(res_lex.returncode, 2)

            # Commit network_security_config.xml + git mv -> CONFIG_FILE_DELETED_REVIEW
            nsc = root / "app" / "network_security_config.xml"
            nsc.write_text("<network-security-config/>", encoding="utf-8")
            ufile.write_text("val clean = 1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "init"], check=True)
            renamed = root / "app" / "other.xml"
            subprocess.run(["git", "-C", str(root), "mv", str(nsc), str(renamed)], check=True)
            res_mv = self._run_cli([str(root), "--staged", "--json"])
            self.assertEqual(res_mv.returncode, 0)
            mv_ids = [f["rule_id"] for f in json.loads(res_mv.stdout)["findings"]]
            self.assertIn("CONFIG_FILE_DELETED_REVIEW", mv_ids)

        # FragmentTransaction.commit() vs SharedPreferences.edit().commit() & main() nested if
        kt = """
        fun f(fm: FragmentManager, ctx: Context) {
            val prefs = ctx.getSharedPreferences("p", 0)
            fm.beginTransaction().replace(1, Frag()).commit()
            prefs.edit().commit()
        }
        fun main() {
            if (cond()) { prep() }
            runBlocking { work() }
        }
        fun t() = runTest { runBlocking { delay(1) } }
        """
        f_kt, _ = self._scan_single("app/src/main/java/Mixed.kt", kt)
        self.assertEqual([f.line for f in f_kt if f.rule_id == "ANR_PREFS_COMMIT"], [5])
        self.assertEqual([f.line for f in f_kt if f.rule_id == "COROUTINE_RUN_BLOCKING"], [11])

        f_test, _ = self._scan_single("app/src/test/java/BadTest.kt", "fun t() = runTest { runBlocking { delay(1) } }\n")
        self.assertEqual([f.rule_id for f in f_test], ["COROUTINE_RUN_BLOCKING"])


if __name__ == "__main__":
    unittest.main()
