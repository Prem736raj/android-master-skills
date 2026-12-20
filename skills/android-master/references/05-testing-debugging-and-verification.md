# Testing, Debugging & Verification Playbook

> **Read selectively:** Find the matching `##` heading below, then read its constraints and required cross-references. Sections: 1. Vertical-Slice TDD, Fakes & Compose v2 Test Seams · 2. Pre-Fix Evidence, Debugging & Root-Cause Tracing · 3. Proportional Verification Gate · 4. High-Risk Diff Review & Chesterton's Fence Simplification (including review feedback) · 5. Helper Script Contracts · Evaluate app-building behavior, not only routing · Improve the skill with held-out workflow cases.

> Consult `https://github.com/android/nowinandroid` for working Hilt, screenshot, and baseline-profile test setups.

---

## 1. Vertical-Slice TDD, Fakes & Compose v2 Test Seams

### Vertical Slicing & Honest Tests
- **Vertical Slices, Never Horizontal**: Avoid writing giant test suites against imagined APIs upfront. Loop **one tracer bullet at a time**: identify the public seam → write one failing test (Red) → minimal implementation (Green) → targeted checks → next slice. Keep cleanup separate from red→green.
- **Name the Break & Avoid Test Anti-Patterns**: State the production bug each assertion catches. Avoid mirror assertions (recomputing expected values with prod logic), change-detector tests pinning internal constants, or verifying mocks instead of behavior.
- Scale TDD to behavioral risk. A reversible spacing/copy edit needs rendering or existing targeted checks, not a new test that merely pins its new constant; state transitions, persistence, authorization and regressions warrant behavior tests.

### 4-Tier Dependency Matrix & Fakes Over Mocks
1. **In-process** (domain logic, reducers): test directly through module interface.
2. **Local-substitutable** (Room, SQLDelight, Ktor): keep seam internal; test via `Room.inMemoryDatabaseBuilder`, `JdbcSqliteDriver.IN_MEMORY`, or Ktor `MockEngine`.
3. **Remote but owned** (your backend): define a Port interface; test with an in-memory Fake (`MutableStateFlow` + error/latency toggles).
4. **True external** (Play Billing, analytics, OS sheets): inject a narrow Port; mock or use a typed boundary Fake.
- When deepening shallow modules, delete obsolete shallow unit tests once the deepened seam is covered.

### Kotlin, Coroutines & Compose UI Seams (`Compose 1.11+` v2 APIs)
- **Coroutines & Flow**: Use `runTest` + `StandardTestDispatcher` / `UnconfinedTestDispatcher` (never `Thread.sleep` or `runBlocking` in coroutine tests) and **Turbine** (`flow.test { ... }`).
- **Compose v2 Testing (`Compose 1.11+`)**: Dependency upgrades do **not** migrate v1 imports automatically—import the v2 packages explicitly (`StandardTestDispatcher` scheduling instead of eager v1 `UnconfinedTestDispatcher`):
  ```kotlin
  import androidx.compose.ui.test.junit4.v2.createComposeRule
  import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
  import androidx.compose.ui.test.v2.runComposeUiTest
  import androidx.compose.ui.test.v2.runAndroidComposeUiTest
  ```
  Remember `waitForIdle()` drains Compose's frame/test clock, not necessarily external independent test schedulers—advance virtual time explicitly (`advanceUntilIdle()` / `mainClock.advanceTimeBy(...)`).
- **Stateless UI & Interactions**: Test stateless `*Content(state, onAction)` with `ui-test-manifest` in `debugImplementation`; query by text/semantics before `testTag`. Inject explicit `MutableInteractionSource` to emit `HoverInteraction`/`PressInteraction`/`FocusInteraction`/`DragInteraction` (`runBlocking` is allowed strictly here on the test thread for interaction emission). Use `performKeyInput` for focus/keyboard, `StateRestorationTester` for save/restore, and `DeviceConfigurationOverride` (`ForcedSize`, `FontScale`, `DarkMode`, `LayoutDirection`) for responsive/a11y checks.
- **Process Death, Permissions & Release Smoke**: Include real device/instrumented checks for process-death state restoration (`am kill` / `SavedStateHandle`), runtime permission denial/revocation flows, and **minified release APK smoke tests** (verifying R8/serialization).
- **Hilt**: Prefer `@TestInstallIn` over `@UninstallModules` (`HiltAndroidRule` at `order = 0`).
- **Failure Capture & Screenshots**:
  - *Failure Capture (`Compose UI 1.13+`)*: Resolve `TestFailurePolicy` and its owning test-config API against the exact resolved Compose UI testing artifact signature rather than assuming preview-release constructors.
  - *Screenshot Tests*: For native AGP screenshot test suites (AGP `>= 9.5.0-alpha03`, Gradle `9.6.0+`), enable `android.experimental.enableScreenshotTest=true` + `android.experimental.testSuiteSupport=true` in `gradle.properties` (where required by your AGP build), and define a named `screenshotTests` suite targeting the actual build variant(s) (`@PreviewTest` in `src/<suite>/kotlin/...`):
    ```kotlin
    android {
        testOptions {
            screenshotTests.create("screenshotTest") {
                engineVersion = "0.0.1-alpha16"
                targetVariants.add("debug")
                dependencies {
                    implementation(libs.androidx.compose.ui.tooling)
                    implementation("com.android.tools.screenshot:screenshot-validation-api:0.0.1-alpha16")
                }
            }
        }
    }
    ```
    Discover the generated test-suite Gradle task names cleanly; preserve `com.android.compose.screenshot` (`screenshotTestImplementation` / `validateDebugScreenshotTest`) only on un-migrated projects using the deprecated standalone plugin (never enable both). This DSL is experimental: verify the [current guide](https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites) against the resolved AGP. Keep an existing compatible screenshot harness rather than upgrading the build solely for this example.

### Accessibility and Visual Evidence
- On API **34+** instrumented tests, use compatible `ui-test-junit4-accessibility` or `ui-test-accessibility`, resolve `enableAccessibilityChecks()` against the actual v1/v2 test receiver, and trigger a UI action or `tryPerformAccessibilityChecks()`. These checks are **not supported on Robolectric**. Verify labels, contrast, touch targets and traversal, then test real TalkBack/keyboard interactions; automated checks do not prove the whole experience accessible. [Official guide](https://developer.android.com/develop/ui/compose/accessibility/testing).
- Screenshot fixtures should represent real content and affected loading/empty/error states. Select light/dark, narrow/expanded, font scale and locale cases based on the change ([01 visual matrix](./01-compose-design-and-polish.md#0-design-intent---working-screen---visual-review)). Pin renderer/device/font configuration for comparisons. Inspect the rendered images and diffs; never bulk-accept changed goldens just to make tests green. Preview/layoutlib images do not prove system-bar/IME animation, GPU effects or hardware behavior.
- Use `StateRestorationTester` for composable saved state only; it does not emulate the app/platform lifecycle. Test process recreation separately with the task backgrounded and a controlled device procedure (do not equate force-stop with ordinary system process death). [State restoration scope](https://developer.android.com/reference/kotlin/androidx/compose/ui/test/StateRestorationTester).

---

## 2. Pre-Fix Evidence, Debugging & Root-Cause Tracing

- **Strongest Pre-Fix Evidence**: Before patching, gather the strongest practical pre-fix evidence—a failing unit/Compose test, compiler diagnostic, lint/static finding, documented CVE, or deterministic repro loop (seconds, not minutes). Where a runtime repro isn't feasible (device-only OEM quirk, unavailable backend, dependency CVE), state the limitation explicitly rather than fabricating one.
- **Flaky Bugs & Minimisation**: Amplify timing/concurrency failures (repeat loops, stress, condition-based `waitUntil`), strip inputs down to a minimal regression fixture, rank 3–5 falsifiable hypotheses testing one variable at a time, and trace corrupted values backward to the source rather than patching downstream symptoms.
- **3-Strike Escalation**: If `>= 3` fixes fail or cause regressions elsewhere, stop speculative patching, re-examine architectural assumptions and gather stronger evidence. Involve the user when a missing product constraint or consequential design choice prevents progress; do not ask for routine re-authorization. Clean up temporary `[DEBUG-...]` probes before finishing.

---

## 3. Proportional Verification Gate

### Requirement-to-Evidence Mapping

For substantial features, multiple requested outcomes, security boundaries or releases, name observable acceptance criteria before implementation and match each to a suitable check. Reuse existing task notes or a short inline table; a small edit can need only one row. This is a workflow instruction, not a host-enforced completion lock.

| Requirement | Proving check | Observed result and evidence |
| :--- | :--- | :--- |
| Draft survives recreation | Relevant instrumented recreation test | Actual test count/result and log; distinguish this from process death |
| Save remains reachable with IME | Actual device interaction and inspected state | Device/font/window/IME configuration and capture observations |
| Release formatter works | Same changed path in the minified APK | Command result, exact APK hash and matching mapping provenance |

Use `pass`, `fail`, `blocked` or `not_run` for the check with its exact scope. A passing unrelated test does not close an uncovered requirement. Recheck after the last relevant edit; preserve a failing baseline or negative control where practical. For visual judgments, retain observations instead of converting screenshot existence into a pass. If the project already uses Gravitas or another evidence system, reuse its supported mechanism and report its actual host capabilities; installing a second runtime is not a prerequisite.

For companion selection, supported Gravitas modes, worker ownership and interrupted-task recovery, read only the relevant section of [07 — Agentic workflows](./07-agentic-workflows-and-companions.md).

- Select verification checks **proportional to risk and changed behavior** (don't claim a doc change needs a full device suite, and don't claim a single unit test covers an IPC or R8 release change).
- **Gate**: Identify the proving Gradle/Lint/test commands → run them after your final edit → read full output & exit code → report exact scope, observed results, and any unrun checks (or host toolchain gaps).
- **Non-Destructive Regression Sensitivity Proof**: When proving a regression test catches the bug, use an isolated git worktree, temporary test fixture, or narrowly scoped reversible edit—**never** `git reset`/`checkout`/`stash` over unrelated user changes.

---

## 4. High-Risk Diff Review & Chesterton's Fence Simplification

- **Lightweight Adversarial Check (High-Risk Diffs Only)**: For security boundaries, concurrency, DB migrations, or tricky invariants, re-read **only the final diff + stated contract** skeptically (ignoring your earlier implementation narrative), checking **Spec Compliance** separately from **Code Standards** (Fowler smells like *Middle Man*, *Primitive Obsession*, *Shotgun Surgery*).
- **Chesterton's Fence Simplification**: Before rewriting or deleting working code, inspect callers, error paths, pinning tests, and `git blame` rationale. Scan for (1) existing helpers to reuse, (2) flatter control flow, (3) dead/redundant work, and (4) cleaner clarity—changing **one piece at a time** while keeping behavior and error semantics intact.

### Trace Impact and Make Findings Reproducible

For a cross-module change or risky data/interface boundary, follow actual callers and consumers before editing. Include affected Room schemas, serialized payloads, background workers, generated/merged artifacts and the release variant where relevant. Use the existing task note for uncertainties and proving checks; directory names alone do not establish dependencies. After implementation, compare this affected surface with the actual diff and investigate unplanned changes. Adapted from [change-impact](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/change-impact/SKILL.md).

Name the snapshot being reviewed: committed range, index, working tree and untracked files are different inputs. Review the candidate that will ship, including new files; do not interpret an empty committed diff as an unchanged working tree. One path may affect UI, tests and persistence together. A [historical diff-scope report](https://github.com/garrytan/gstack/issues/2299) illustrates that failure class; it does not establish a current upstream defect.

For each defect finding, state the triggering input/state, observed or demonstrable wrong behavior, source location, user consequence and smallest adequate correction. Judge load against the real product: a finite local list and an unbounded shared queue need different evidence. Label unverified concerns and areas not checked rather than inventing findings from style preferences. Search callers, dynamic/configuration references and relevant history before declaring behavior dead. This follows the evidence standard in [Ponytail audit](https://github.com/DietrichGebert/ponytail/blob/386199a97450e45314772049c268b9a7f1312380/skills/ponytail-audit/SKILL.md).

### Check That Tests Protect a Real Failure

Before adding or removing a test, name its observable contract, a plausible regression that should fail it, overlap with existing coverage and the real production boundary it exercises. Extend an existing table/fixture when that covers the gap. Avoid adding production-only exports, flags or injection hooks that no actual caller needs just to test private mechanics.

When practical, show the regression fails for the relevant broken behavior and passes after repair, using an isolated fixture or scoped reversible change. A fixture/import/environment failure is not evidence that an assertion detected the bug. Preserve useful protocol, migration, packaging and screenshot contracts even when they inspect exact output; meaningful goldens are not automatically low-value tests. A fake backend can prove retry/state behavior while leaving provider acceptance unverified. Report that limit explicitly. Derived from [test-audit's value criteria](https://github.com/garrytan/gstack/blob/3d086382832aa8835f8c9f0d30fe4e0db19f469e/test-audit/SKILL.md); no test-deletion sweep or external runner is required.

---

### Evaluate Review Feedback Against This App

Turn each review suggestion into a checkable claim before editing: affected behavior, source location, supported versions and proposed evidence. Check callers and existing decisions; a confident reviewer or newer documentation does not establish that an API exists in the resolved artifact. Explain a declined suggestion using project evidence, and apply justified fixes within the requested scope. Clarify only consequential ambiguity; continue independent, understood work.

For example, a recommendation to migrate a working screen to a newer effect API needs its dependency/SDK requirements checked first. A compatibility-preserving fix can be preferable to a toolchain migration the user did not request. After an accepted change, rerun the check covering that claim. Distinguish correctness findings from optional preferences. This adapts [evidence-based review reception](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/receiving-code-review/SKILL.md) to Android's artifact and lifecycle boundaries.

## 5. Helper Script Contracts

Resolve helpers from the installed skill's `scripts/` directory and pass the target repository root separately. Python **3.10+**; use `py` or `python` on Windows when appropriate. Write generated reports into a fresh temporary directory outside the plugin.

### Bounded Audit Pre-Screen

```bash
python /absolute/skill/scripts/android_audit.py /target/repo --diff --strict-diff --fail-on-high --fail-unresolved
python /absolute/skill/scripts/android_audit.py /target/repo --staged --fail-on-high --fail-unresolved
```

- `--diff [--base <commit>]` selects Git-visible working-tree changes and untracked files; it is not a commit/index check. `--staged` scans exact index blobs. Use a clean checkout and resolved release artifacts for release verification.
- `--fail-on-high` / `--fail-on-medium` consider `confirmed` findings; `--fail-unresolved` also includes `review` candidates. `INFO` does not trigger thresholds. A token-shaped string is a **review candidate**, not proof of a live secret. Confirmation of syntax (such as `!!`) is not proof of a crash.
- Exit **0**: configured threshold not reached; inspect `meta.status` and scope. Exit **1**: threshold reached. Exit **2**: input/coverage/parse failure, including selected conflicts, hidden index flags, unreadable files or unsupported Java Unicode preprocessing. Never interpret exit 2 as a clean audit.
- `--max-file-bytes` bounds each eligible text payload. Binary keystores are metadata-only presence checks; contents are not fetched. `--allow-oversized-skip` can permit partial scans; inspect `PARTIAL_ALLOWED` and skipped counts, and do not call partial coverage complete. An otherwise empty full scan still fails.
- `--json` emits schema `1.6.0`, coverage metadata, `thresholdReached`, total/confirmed counts and findings. [audit_rules.json](../scripts/audit_rules.json) is the rule catalog. The helper does not resolve Kotlin/Java symbols, variants, merged manifests, dataflow or visual appearance. Delegate authoritative checks to project-compatible Android Lint/security lints, Detekt, Compose lints, Gitleaks and Gradle/runtime verification.

### R8 Reports and Routing Fixtures

- Follow [03's R8 workflow](./03-compose-performance-r8-anr.md). Install `scripts/requirements-r8.txt` into an isolated environment; `r8_report_guard.py` validates the bundled protobuf report schema and score/blast-radius references before invoking the unmodified upstream analyzer. Invalid/no-data reports exit **2**. Scores describe that report, not a universal performance grade; source ownership is heuristic and dependency caches are never editable project inputs.
- Export bundled `assets/routing-evals.json` cases with `python /absolute/skill/scripts/export_skill_reach.py --output /temporary/queries.jsonl`. Abstention cases become `out_of_scope` with a null oracle; `neighbor_negative` in Skill Reach requires an actual other-skill oracle. Invalid local fixtures exit **2**. The bundled tests validate structure and regressions; they do not prove live skill activation or reference loading. For an empirical evaluation, discover the installed [Skill Reach](https://github.com/google/skill-reach) CLI/version and inspect invocation/file-read traces, including expected and forbidden references. Do not claim live routing was tested when only exporting fixtures.

## Evaluate app-building behavior, not only routing

For skill maintenance, load the on-demand [app evaluation protocol](../assets/evals/README.md) and [three case contracts](../assets/evals/cases.json): expense screen, IME/accessibility repair, and minified-release R8 failure. `prepare_app_eval.py` creates a fresh external workspace from original fixtures plus a trusted external Gradle wrapper; it neither runs tests nor grades the result.

Keep **compilation**, **behavior**, **inspected visual quality** and **observed reference loading** as separate results. Preserve failing seed evidence, acceptance tests and final diffs; inspect actual read traces for progressive disclosure. Use an explicitly targeted emulator and preserve fresh command output/results: JUnit XML for Gradle-connected tests, raw runner output for direct instrumentation, and JSON plus APK hashes for external CLI smokes. Missing device/render/trace access remains `blocked` or `not_run`, even if the plugin's Python suite passes. These intentionally incomplete fixture sources must never be copied as production guidance. For shipping changes, also preserve [release diagnostics provenance](./03-compose-performance-r8-anr.md#production-diagnostics-and-release-provenance).

## Improve the Skill with Held-Out Workflow Cases

When changing Android Master, use the [manual workflow cases](../assets/evals/workflow-cases.md) to assess decisions that app compilation alone misses. Select realistic prompts before revising guidance, hold some unseen variations aside, and compare the same model/harness, initial artifacts and budget with and without the skill. Keep tuning prompts separate from held-out prompts; do not edit an oracle after seeing an inconvenient result. Add a variation from a demonstrated failure rather than accumulating generic instructions.

Record actual tool/read traces, changed files, observed outcomes and unnecessary work. Keep failures, incomplete runs, token/time cost and tool-access differences visible. A review-only case can assess diagnosis and restraint but cannot establish a working runtime fix. Require app/device evidence for behavior claims. Use repeat trials and blinded output review when feasible within existing authorization and budget; this file does not start agents or purchase API runs. Report unrun comparisons plainly.

The [skill evaluation approach](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/SKILL.md) informs this maintenance loop. Portable files and Python regression passes establish packaging/helper behavior; comparative skill effectiveness requires recorded live evaluations.

For the matching new scope, use the [design/first-use cases](../assets/evals/design-workflow-cases.md) or [offline/delivery cases](../assets/evals/offline-workflow-cases.md). Do not load all catalogs for an ordinary app edit; these are manual evaluation inputs, not extra cases executable by `prepare_app_eval.py`.


For authentication, API and Play guide maintenance, use [integration and release scenarios](../assets/evals/integration-release-cases.md). These exercises require no account changes or publishing.
