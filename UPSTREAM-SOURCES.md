# Upstream Sources & Provenance Manifest

Exact Git URLs and commit SHAs inspected when synthesizing `android-master`:

| Local Concept Source | Repository URL | Commit SHA | License | Disposition |
| :--- | :--- | :--- | :--- | :--- |
| `android-skills` | `https://github.com/android/skills.git` | `7f7b21730a605d112ca9f79b6e40105ce7b670ee` | Apache-2.0 | R8 analyzer scripts copied byte-for-byte from git blob (`analyze.py` SHA-256 `59b55ac94cc1509e244792edeef26111b048d130eb74b6eb4f14ad5f1f30473b`, `convert_pb_to_json.py` SHA-256 `06397052c96d80cc0ffd7077faf197555c2e9c9363a7fff59ae84f28169998e2`, `keep_radius_pb2.py` SHA-256 `37f0f038d7870c71b8d3cdd5b9b9361d79bde265e2754e3ffd511f53107a2e1a`; `APACHE-2.0-LICENSE.txt` `58d1e17ffe5109a7ae296caafcadfdbe6a7d176f0bc4ab01e12a689b0499d8bd`); Android/Security/Perf/Testing/AGP skills synthesized |
| `chrisbanes-skills` | `https://github.com/chrisbanes/skills.git` | `4ef1d9bc0bbfea585a85b70c175bf6046eb58d10` | Apache-2.0 | Compose component, animation, focus, testing, performance & Kotlin API/Flow guidance synthesized |
| `skydoves-compose-perf` | `https://github.com/skydoves/compose-performance-skills.git` | `1b32f81724c0d71fe9ef093ca44697f559fdab6e` | Apache-2.0 | Compose stability, subcomposition, LazyLayoutCacheWindow prefetch, HotSwan MCP & R8 Compose guidance synthesized |
| `kotlin-agent-skills` | `https://github.com/Kotlin/kotlin-agent-skills.git` | `087f5689c1934135ed58718cdf524525e452b7e9` | Apache-2.0 | AGP 9 KMP migration, `kotlinx.collections.immutable` 0.5.x, and Java-to-Kotlin guidance synthesized |
| `aldefy-compose` | `https://github.com/aldefy/compose-skill.git` | `6e838c050468b8e4c1988f121033775326d38f20` | MIT | Material 3 Expressive, `MotionScheme`, `TextFieldState`, Compose shadows & AGSL guidance synthesized |
| `android-review` | `https://github.com/liuyi0808/android-review.git` | `93807ad0bbf361a1189cfeca678302f8361a54b6` | MIT | OWASP MASVS v2 Kotlin security & privacy patterns synthesized |
| `ui-ux-pro-max` | `https://github.com/nextlevelbuilder/ui-ux-pro-max-skill.git` | `3442615dcc7dcb3f70a1c9f69d5c287f37db023e` | MIT | Mobile vector icon, contrast & touch-target rules (`pro-rules.md`) synthesized |
| `ecc` | `https://github.com/affaan-m/ECC.git` | `4adeee6732a12d1540f49a4d50a38ce8c97f9a53` | MIT | Kotlin security rule basics & clean architecture conventions synthesized |
| `mattpocock-skills` | `https://github.com/mattpocock/skills.git` | `6f7f7831a625f040a8e06a0e7954826b87ce775a` | MIT | Deep modules, Deletion Test, dependency-testing matrix, vertical-slice TDD & bug-repro loops synthesized |
| `addyosmani-skills` | `https://github.com/addyosmani/agent-skills.git` | `e997ac5b9a74eab332d5e9793bb38a38c8cfdd74` | MIT | Chesterton's Fence code simplification, adversarial check & LLM output trust boundaries synthesized |
| `superpowers` | `https://github.com/obra/superpowers.git` | `22f0b463e7a5e579904dd6211a520321035526f7` | MIT | Fresh-evidence verification gate, root-cause tracing & 3-strike escalation synthesized |
| `karpathy-skills` | `https://github.com/multica-ai/andrej-karpathy-skills.git` | `2c606141936f1eeef17fa3043a72095b4765b9c2` | Unspecified | Behavioral minimalism, surgical edits & clarify-before-guessing principles synthesized in original wording |
| `kotlin-footguns` | `https://github.com/maxrave-dev/kotlin-footguns.git` | `2c391bc9c9f873580aa855d7a7b1c3a2ed9e68ae` | GPL-3.0 | Runtime pitfall concepts studied and re-expressed independently in original prose + clean original `android_audit.py`; zero GPL-3.0 code or verbatim text copied |

## Recommended External Tooling (Not Bundled)
- `https://github.com/google/android-security-lints` (Apache-2.0) — Android Lint security rules
- `https://github.com/slackhq/compose-lints` (Apache-2.0) — Compose component/modifier lint checks
- `https://github.com/detekt/detekt` (Apache-2.0) — Kotlin AST/type-aware static analysis
- `https://github.com/gitleaks/gitleaks` (MIT) — Dedicated repository & history secret scanner (`--redact=100`)
- `https://github.com/android/nowinandroid` (Apache-2.0) — Reference Android architecture, adaptive, Hilt & macrobenchmark examples
- `https://github.com/android/compose-samples` (Apache-2.0) — Selective examples: Reply for adaptive navigation, Jetsnack for custom design/layout, Jetchat for input/state, JetLagged for custom drawing; not bundled
- `https://github.com/google/skill-reach` (Apache-2.0) — Routing evaluation; adapter checked against `Query` at `6568a12173d4b91c79e3d3844cdfa469f851e5da`; not bundled

## v1.6 Research and Maintenance Record — 2026-12-02

The three corrected concept-source commit IDs above were checked against the existing repositories' origin URLs and commit objects. All thirteen concept sources remain disclosed. No additional upstream code or manuals were vendored. New workflow prose and regression tests were authored for this plugin; official samples are references, not application templates to copy wholesale. An automated text/token comparison is supporting evidence, not proof of clean-room development history.

Primary sources consulted for the update (follow links only when the task needs them; this ledger is not an instruction to load all sources):

| Source | Decision informed |
| :--- | :--- |
| [Android layout basics](https://developer.android.com/design/ui/mobile/guides/layout-and-content/layout-basics) | Content hierarchy, ergonomic structure, safe areas and input visibility |
| [Custom Compose design systems](https://developer.android.com/develop/ui/compose/designsystems/custom) | Deliberate visual identity and app-owned tokens |
| [Official Compose samples](https://github.com/android/compose-samples) | Different content/layout patterns instead of one generic dashboard |
| [Now in Android](https://github.com/android/nowinandroid) | Realistic fakes, theme variants and measured release behavior without copying module count |
| [Accessibility testing](https://developer.android.com/develop/ui/compose/accessibility/testing) | Manual service testing plus executable accessibility checks |
| [ComposeUiTest API](https://developer.android.com/reference/kotlin/androidx/compose/ui/test/ComposeUiTest) | API 34+, artifact/receiver and non-Robolectric limits |
| [Semantics](https://developer.android.com/develop/ui/compose/accessibility/semantics) | Control roles, state, error and custom interaction meaning |
| [Pseudolocales](https://developer.android.com/guide/topics/resources/pseudolocales) | Expanded text and RTL visual review |
| [Insets](https://developer.android.com/develop/ui/compose/system/insets) | Inset ownership and system/IME interaction |
| [List-detail layout](https://developer.android.com/develop/ui/compose/layouts/adaptive/list-detail) | Pane reflow for content browsing/editing |
| [Saved UI state](https://developer.android.com/develop/ui/compose/state-saving) | Minimal saved-state payloads and restoration ownership |
| [StateRestorationTester](https://developer.android.com/reference/kotlin/androidx/compose/ui/test/StateRestorationTester) | Local save/restore is not platform/process-death testing |
| [AnimatedVisibility API](https://developer.android.com/reference/kotlin/androidx/compose/animation/AnimatedVisibility.composable) | Function qualification does not create overlapping placement |
| [Compose performance](https://developer.android.com/develop/ui/compose/performance/bestpractices) | Profile first, defer phase reads, avoid reflexive memoization |
| [Architecture recommendations](https://developer.android.com/topic/architecture/recommendations) | UDF, screen state owners, optional domain layers |
| [Offline-first architecture](https://developer.android.com/topic/architecture/data-layer/offline-first) | Choose durable local ownership when the product needs offline behavior |
| [Compose Foundation releases](https://developer.android.com/jetpack/androidx/releases/compose-foundation) | 1.13 SDK 37.1 requirement and version-specific APIs |
| [AGP compatibility](https://developer.android.com/build/releases/about-agp) | Gradle floors and separate KMP migration path |
| [Room2-to-Room3 migration](https://developer.android.com/training/data-storage/room/migration-2-to-3) | Namespace, driver and coroutine differences |
| [Room3 Gradle plugin](https://developer.android.com/jetpack/androidx/releases/room3#use-the-room-gradle-plugin) | Branch-correct plugin and `room3` extension |
| [Screenshot test suites](https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites) | Experimental DSL, fixture paths and migration boundaries |
| [Baseline Profiles](https://developer.android.com/topic/performance/baselineprofiles/overview) | Profile the actual startup/interaction journey on a release-like build |
| [Slack Compose lints](https://github.com/slackhq/compose-lints) | Delegate component/API checks to compatible project tooling |
| [Google security lints](https://github.com/google/android-security-lints) | Delegate semantic Android security checks |
| [HotSwan maintainer docs](https://github.com/skydoves/compose-hotswan-issuetracker) | Optional iteration tooling; discover installed capabilities and verify results |
| [Skill Reach Query schema](https://github.com/google/skill-reach/blob/6568a12173d4b91c79e3d3844cdfa469f851e5da/src/reach/models.py) | Null oracles require `out_of_scope`; structural fixtures are not live activation evidence |

Additional relevant concepts were checked in the already listed, pinned chrisbanes component/focus skills, aldefy design-to-Compose guidance, skydoves visual-iteration guidance, and Kotlin AGP/KMP workflows. They are not extra always-loaded dependencies.

## v1.7.0 focused additions (checked 2026-12-02)

- [16 KB page sizes](https://developer.android.com/guide/practices/page-sizes): transitive native dependencies, ELF versus ZIP alignment, actual 16 KB runtime verification.
- [zipalign](https://developer.android.com/tools/zipalign): APK packaging check; distinct from ELF segment alignment.
- [R8 retrace](https://developer.android.com/tools/retrace): stack recovery requires the matching build's mapping.
- [Android vitals](https://developer.android.com/google/play/vitals): production cohorts, metric populations and diagnostic scope.
- Android CLI `1.1.16919734` local command help and downloaded official `android-cli` skill: create, SDK, emulator, run, layout, screen, preview, docs and skills capabilities. No CLI template code or wrapper binaries are bundled; the evaluation sources, preparation helper and external Android CLI receipt-smoke helper are original.
- [Gradle 9.3.1 distribution checksum](https://services.gradle.org/distributions/gradle-9.3.1-bin.zip.sha256): integrity pin for evaluation Gradle distribution.

The app fixtures are separate from routing fixtures and are not evidence of live agent success. The preparation worksheet explicitly starts all four evidence dimensions as not run. No additional third-party skill or native code was vendored for this release.

## v1.8.0 release-readiness improvements (2026-12-03)

The December 3 read-only comparison checked metadata for 26 repositories and targeted primary-source guidance. New wording here is original; no additional skill runtime or third-party implementation was vendored.

- [Agent Skills specification](https://agentskills.io/specification): keep the installable directory self-contained, with resources and license context.
- [Antigravity rule activation](https://antigravity.google/docs/rules/): distinguish model-decision disclosure from always-on injection.
- [Gravitas readiness](https://github.com/udaysharmadev/Gravitas/blob/35b8b155d0690018ea0dabfa133182ce536972c0/docs/production-readiness.md): criterion/evidence mapping and honest host/measurement boundaries; no runtime copied.
- [Impeccable native critique](https://github.com/pbakaus/impeccable/blob/3f28d7b7350a9e748cb041b6471cd4b24aec5119/skill/reference/critique.md) and [Unslop Anything](https://github.com/erkamyaman/unslop-anything/tree/3f34aa62182b95a10b159a290d43c0446d472a64): target real user tasks, preserve intent/brand, inspect native evidence; no web detector is presented as Compose validation.
- [Anthropic skill evaluation](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md) and [Google Skill Reach](https://github.com/google/skill-reach): paired outcomes, repeated trials and observed activation remain distinct from fixture/schema validity.
- [GitHub checkout](https://github.com/actions/checkout/tree/v6) and [setup-python](https://github.com/actions/setup-python/tree/v6): supported CI action versions; CI is configured, not claimed executed before publication.

Runtime fixture sources were moved into skill assets without normalized-content changes. Published historical controls keep their original observation date and clearly mark model comparison and visual review as unrun. Audit JSON remains schema 1.6.0.

## Unreleased agentic companion integration (checked 2026-12-03)

Reference 07 is original interoperability guidance. The providers below were inspected to confirm their scope, discovery/installation boundaries and supported evidence semantics. They remain external; no skill implementation, runtime, hooks or design database is copied. Existing vendored artifact hashes and the audit schema are unchanged.

| External provider | Reviewed revision | License context | Integration evidence |
| :--- | :--- | :--- | :--- |
| [Gravitas](https://github.com/udaysharmadev/Gravitas) | `35b8b155d0690018ea0dabfa133182ce536972c0` | MIT | [Host modes](https://github.com/udaysharmadev/Gravitas/blob/35b8b155d0690018ea0dabfa133182ce536972c0/docs/hosts.md), [receipt/freshness boundaries](https://github.com/udaysharmadev/Gravitas/blob/35b8b155d0690018ea0dabfa133182ce536972c0/docs/proof.md) |
| [Official Android skills](https://github.com/android/skills) | `7f7b21730a605d112ca9f79b6e40105ce7b670ee` | Apache-2.0 | [Catalog installation](https://github.com/android/skills/blob/7f7b21730a605d112ca9f79b6e40105ce7b670ee/README.md) |
| [Chris Banes' skills](https://github.com/chrisbanes/skills) | `61e9239f857da711b8e27bad7d7a684ea053f1b7` | Apache-2.0 | [Focused routing](https://github.com/chrisbanes/skills/blob/61e9239f857da711b8e27bad7d7a684ea053f1b7/skills/using-chrisbanes-skills/SKILL.md), [evaluation protocol](https://github.com/chrisbanes/skills/blob/61e9239f857da711b8e27bad7d7a684ea053f1b7/evals/README.md) |
| [Skydoves' performance skills](https://github.com/skydoves/compose-performance-skills) | `1b32f81724c0d71fe9ef093ca44697f559fdab6e` | Apache-2.0 | [Narrow performance workflows](https://github.com/skydoves/compose-performance-skills/blob/1b32f81724c0d71fe9ef093ca44697f559fdab6e/README.md) |
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | `9ef93c0d87e466c23a5352ca0bc59f10c5fcca9f` | MIT | [Query/stack selection](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/9ef93c0d87e466c23a5352ca0bc59f10c5fcca9f/.claude/skills/ui-ux-pro-max/SKILL.md) |
| [Anthropic skill evaluation](https://github.com/anthropics/skills) | `6e83444ffacecd38b93d1be8381967de84a427f6` | Upstream per-skill terms; linked only | [Baseline and blind-comparison workflow](https://github.com/anthropics/skills/blob/6e83444ffacecd38b93d1be8381967de84a427f6/skills/skill-creator/SKILL.md) |

Inspection of upstream instructions does not demonstrate live interoperation in a host. Routing fixtures and portable-install tests cover structure only; provider invocation, runtime enforcement and with/without-skill effectiveness remain unmeasured for this integration.


## v1.9.0 candidate research — 2026-12-10

Reviewed established general-purpose skill repositories and Android specialists, then selected techniques missing from or insufficiently concrete in this bundle. GitHub stars below were observed on the check date as a discovery signal; this is a relevance-based selection, not a comprehensive ranking or proof that any skill is best. Commit IDs were confirmed through each repository's `commits/main` response. Historical source pins above remain unchanged.

| Reviewed source | Inspected commit | Observed stars | License at inspected path | Inclusion decision |
| :--- | :--- | ---: | :--- | :--- |
| [Gravitas](https://github.com/udaysharmadev/Gravitas/blob/4901e35520ae47499c891d8ce0b8a563cc361fe7/skills/gravitas/SKILL.md) | `4901e35520ae47499c891d8ce0b8a563cc361fe7` | 1,211 | MIT | Portable scope/criteria/freshness/recovery and supported host/receipt boundaries in reference 07. Read host, proof, readiness and recovery documents. |
| [Official Android skills](https://github.com/android/skills/blob/3b5552aefa4cdf0fe5996a002ff4dea7f0e14fe9/device-ai/ml-kit-genai-decision/SKILL.md) | `3b5552aefa4cdf0fe5996a002ff4dea7f0e14fe9` | 10,948 | Apache-2.0 | AI task selection and unavailable-device behavior in reference 06; exact alpha signatures are not copied. |
| [Chris Banes](https://github.com/chrisbanes/skills/blob/fa475425b9057aaf946bc07f1cc72b309d025f0e/skills/compose-state-and-effects/SKILL.md) | `fa475425b9057aaf946bc07f1cc72b309d025f0e` | 1,181 | Apache-2.0 | State/effect ownership, Gradle triage and controlled benchmark comparisons in references 00/03/04; also read skills/gradle-run and skills/android-benchmark-comparison. |
| [Matt Pocock](https://github.com/mattpocock/skills/blob/1fffdf0c54d934d4cde43044cdf7477ec5284dfd/skills/engineering/domain-modeling/SKILL.md) | `1fffdf0c54d934d4cde43044cdf7477ec5284dfd` | 343,666 | MIT | Domain meaning and invariants in reference 04; diagnosing-bugs reviewed against the existing symptom-first debugging loop. |
| [Superpowers](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/receiving-code-review/SKILL.md) | `22f0b463e7a5e579904dd6211a520321035526f7` | 335,507 | MIT | Check a review claim against actual Android callers, versions and scope before applying it (reference 05). |
| [Addy Osmani](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/source-driven-development/SKILL.md) | `57d90c8b288b6d87787e6451f24af6e095ef4488` | 123,811 | MIT | Extract version-matched API evidence without allowing retrieved instructions to expand task authority (reference 00). |
| [Anthropic](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/SKILL.md) | `c82f95bc9d46711013adb11f692bcd915f559ce0` | 206,394 | Apache-2.0 for skill-creator (per-skill LICENSE.txt) | Held-out evaluation and review of outputs in reference 05; original manual cases, no Claude-specific evaluator or API execution bundled. |

Primary platform cross-checks: [Compose effects](https://developer.android.com/develop/ui/compose/side-effects), [Gradle task outcomes](https://docs.gradle.org/current/userguide/more_about_tasks.html#sec:task_outcomes), [Macrobenchmark](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview), [ML Kit GenAI overview](https://developers.google.com/ml-kit/genai), [GenAI Decisions](https://developers.google.com/ml-kit/genai/decision/android), [AppFunctions](https://developer.android.com/ai/appfunctions), and [LiteRT-LM](https://developers.google.com/edge/litert-lm). SDK guidance is a dated selection aid; projects must verify resolved APIs and actual device support.

**Adaptation decisions:** preserve Android Master's small direct path and installed project workflow. Do not import another skill's mandatory wrappers, universal approval stops, host-specific agents, fixed benchmark settings, automatic upgrades, marketing performance claims or autonomous publication behavior. Keep substantive guidance available locally; companions are optional. New wording and workflow scenarios are original. No additional third-party code, skill implementation or manuals are vendored; original R8 hashes and audit schema 1.6.0 remain unchanged.

**Evidence limits:** the SDK-free Python suite and portable packaging checks establish helper/structure behavior. The separate [qualitative forward check](evals/results/qualitative-forward-check-2026-12-10.md) records one independent session's three scoped responses and read trace, without app execution or a baseline. It is not a paired effectiveness benchmark. Android/device tests, installed Gravitas runtime interoperability and comparative model studies for these additions remain unrun. This research prepares a local v1.9.0 candidate and does not publish a release.

### Broader research and user-feedback pass — 2026-12-10

The [additional source and feedback review](RESEARCH-REVIEW.md) pins twelve more distinct repositories/source snapshots, including design packs, ECC, Ponytail, gstack, OpenAI, curated catalogs and the official Now in Android sample. It records current star observations, per-path license distinctions, primary skill paths, inclusion/exclusion decisions and the limits of external reviews. Together with the seven sources above, this is a selected nineteen-repository comparison, not an exhaustive ranking.

Original additions cover first-use/comprehension and interruption continuity in 01; actual commit/job CI diagnosis in 00; affected-consumer and test-value review in 05; and conditional offline-write/retry/account/upgrade guidance in new reference 08. Manual design/offline cases supplement routing and workflow inputs. No additional upstream code, scripts, hooks, runtime or skill prose is vendored; the existing artifact hashes and audit schema remain unchanged.

