# Notices & Attributions

This plugin bundles unmodified upstream Apache-2.0 R8 blast-radius analysis files alongside newly authored documentation and stdlib Python tooling. Exact upstream URLs, commit SHAs, and licenses are recorded in [UPSTREAM-SOURCES.md](UPSTREAM-SOURCES.md).

## Bundled Files (Apache License 2.0)

Copied byte-for-byte (LF bytes from commit `7f7b21730a605d112ca9f79b6e40105ce7b670ee`) from `android/skills` (`LICENSE.txt` and `performance/r8-analyzer/scripts/`) under the Apache License, Version 2.0 (see [APACHE-2.0-LICENSE.txt](APACHE-2.0-LICENSE.txt)):

| File | Upstream Path | Exact SHA-256 (Raw Bytes) |
| :--- | :--- | :--- |
| `APACHE-2.0-LICENSE.txt` | `LICENSE.txt` (`11357` bytes, no trailing newline) | `58d1e17ffe5109a7ae296caafcadfdbe6a7d176f0bc4ab01e12a689b0499d8bd` |
| `skills/android-master/scripts/analyze.py` | `performance/r8-analyzer/scripts/analyze.py` | `59b55ac94cc1509e244792edeef26111b048d130eb74b6eb4f14ad5f1f30473b` |
| `skills/android-master/scripts/convert_pb_to_json.py` | `performance/r8-analyzer/scripts/convert_pb_to_json.py` | `06397052c96d80cc0ffd7077faf197555c2e9c9363a7fff59ae84f28169998e2` |
| `skills/android-master/scripts/keep_radius_pb2.py` | `performance/r8-analyzer/scripts/keep_radius_pb2.py` | `37f0f038d7870c71b8d3cdd5b9b9361d79bde265e2754e3ffd511f53107a2e1a` |

*(Note: Verify hashes against packaged plugin files or a ZIP archive; Markdown-fenced review exports append a trailing newline to `APACHE-2.0-LICENSE.txt`.)*

## Original Plugin Content

- Copyright 2026 Prem raj (`Prem736raj`).
- Original plugin code and documentation are distributed under the Apache License, Version 2.0; see [LICENSE](LICENSE) and [APACHE-2.0-LICENSE.txt](APACHE-2.0-LICENSE.txt). Upstream bundled artifacts retain their existing licensing and byte identity.
- All Markdown guidance (`SKILL.md`, `rules/android-engineering.md`, `references/*.md`), manifests (`plugin.json`, `scripts/audit_rules.json`), `scripts/android_audit.py`, `scripts/r8_report_guard.py`, `scripts/export_skill_reach.py`, `scripts/prepare_app_eval.py`, original Kotlin/Gradle evaluation fixtures in `skills/android-master/assets/evals/`, and tests are original works authored cleanly for this plugin; zero code or verbatim prose from GPL-3.0 repositories (including `maxrave-dev/kotlin-footguns`) or unlicensed repositories (including `multica-ai/andrej-karpathy-skills`) is included.

## Trademarks & Non-Affiliation

- Android and Jetpack Compose are trademarks of Google LLC. This plugin is an independent community work and is not affiliated with, sponsored by, or endorsed by Google LLC.

Standalone distributions retain their own `skills/android-master/LICENSE.txt` and `NOTICE.md`. v1.8.0 adds original release packaging, CI, portable-install tests and guidance; the upstream analyzer bytes are unchanged.

The unreleased agentic-companion playbook is original integration guidance. Gravitas, official Android skills, Chris Banes' skills, Skydoves' performance skills, UI UX Pro Max and skill-evaluation references are external links, not bundled dependencies. No additional third-party code or skill text is copied; the existing vendored artifact list is unchanged.

The v1.9.0 candidate adds original Android guidance and manual evaluation cases informed by the pinned December 10 research in `UPSTREAM-SOURCES.md`, including Gravitas, Chris Banes, Matt Pocock, Superpowers, Addy Osmani, official Android skills and Anthropic's skill-creator. No additional upstream implementation, wrapper, runtime or skill text is vendored. Linked sources retain their own licenses; the original R8 artifact hashes are unchanged.

The broader December 10 review in [RESEARCH-REVIEW.md](RESEARCH-REVIEW.md) records additional design/engineering sources and user-feedback limitations. Its original Android adaptations and manual scenarios do not bundle the reviewed catalogs or their runtimes. Consult the pinned per-path license context before separately importing upstream content.
