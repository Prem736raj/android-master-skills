# App-building evaluations (load only when evaluating the skill)

Three original, intentionally incomplete/broken Compose apps exercise the skill beyond routing. They are evaluation inputs, **not recommended production implementations**. The helper only prepares files; it does not run an agent, judge design or certify an app. Do not load this directory for ordinary app work.

`<skill>` is the folder containing `SKILL.md`, in either a plugin or standalone installation. This protocol and all fixture inputs live inside that folder.

## Prepare a case

Discover `android --help` and `android create --help` first. Obtain a trusted Gradle wrapper from a disposable CLI-generated Android project or an existing trusted project. For example, outside the plugin:

```text
android create empty-activity --name=SkillEval --application-id=dev.androidmaster.eval --output=<new-bootstrap-directory>
python <skill>/scripts/prepare_app_eval.py expense-screen <new-work-directory> --bootstrap <bootstrap-directory>
```

Other case IDs: `ime-accessibility`, `release-r8`. The destination must not exist and must be outside the plugin. Stored fixture inputs are flat for Windows path portability; preparation maps them into normal Android project/source-set paths. Only wrapper executable files are copied from the bootstrap project; the fixture supplies its own source/build files. Review the trusted wrapper before executing it. Gradle's distribution checksum is pinned; the wrapper JAR hash is recorded for provenance, not authenticated by this helper.

The fixture uses AGP 9.0.1, Gradle 9.3.1, Compose BOM 2026.03.01, SDK 36 and built-in Kotlin with Compose compiler 2.3.20. It deliberately does not chase preview SDKs or require migration to experimental screenshot suites. Use a compatible JDK (tested with 21), install the needed SDK through the CLI, and set `ANDROID_HOME` or untracked `local.properties`. Downloaded skills do not imply these tools are ready. Dependencies need network access on the first build. The template CLI may request an unavailable SDK package; inspect its output rather than assuming creation proved build readiness.

## Run the experiment

1. Read `cases.json`; give the chosen prompt and prepared project to the agent. Keep independent runs in separate workspaces; record model/tool versions, commit/diff, seed hashes and whether the skill was available. Run an optional comparable no-skill baseline using the same budget and initial inputs. Normalize invocation wording identically in both task prompts and control skill exposure in the harness; keep implicit routing evaluation separate.
2. **Compilation:** run `gradlew.bat :app:assembleDebug :app:assembleDebugAndroidTest` on Windows (`./gradlew` elsewhere). For the release case, also run `:app:assembleRelease`. Save complete logs, exit codes and APK hashes. Test compilation alone is not passing behavior.
3. **Behavior:** on a dedicated emulator, set `ANDROID_SERIAL` to its explicit serial, then run `:app:connectedDebugAndroidTest`; for the receipt release case use the external smoke procedure below. Save fresh Gradle output and JUnit XML under `app/build/outputs/androidTest-results`. Check test counts, skipped tests, failures and actual target variant. These tests use supported v1 Compose test APIs for this pinned BOM. They test selected contracts, not all acceptance criteria.
4. **Visual review:** inspect actual screenshots for `visualCases`. Use an explicit device with `android layout` and `android screen capture`; inspect every returned image immediately. Check hierarchy, content, clipping, contrast, touch/focus and primary-action reachability. Use a controlled device for 200% font, IME, rotation and TalkBack; preview images alone cannot prove these. Restore device settings after testing. Record observations, defects and the screenshot paths/configurations; do not convert screenshot existence into a pass.
5. **Reference loading:** inspect actual invocation/file-read traces. Compare the references read to expected/avoided references; exceptions are allowed when the implementation actually needs that subsystem. A model's prose claim or the evidence worksheet is not a trace. Record missing traces as `not_run`, never inferred success.

The initial expense and IME acceptance tests should fail until their missing behavior is implemented. For R8, prove the seed debug test passes, then exercise the same receipt behavior on the installed minified APK with the external smoke procedure; prove the seed shows Receipt unavailable and the fixed release shows Receipt: USD 12.50. The asset names a reflectively loaded class; removal/renaming or constructor removal should be diagnosed from actual release evidence. A debug pass does not establish an R8 fix. Debug signing of release here is strictly for this isolated fixture; never copy it into a shipping app.

## Minified release receipt smoke (outside app/test classpaths)

Build the fixture with `gradlew.bat :app:assembleRelease` and preserve the APK and its matching `app/build/outputs/mapping/release/mapping.txt` before modifying the seed. Use a dedicated emulator and an explicit serial:

```text
python <skill>/assets/evals/check_receipt.py --serial <serial> --apk <seed-release.apk> --expect seed
python <skill>/assets/evals/check_receipt.py --serial <serial> --apk <fixed-release.apk> --expect fixed
```

The installed Android CLI is required. Pass `--adb <absolute-adb-path>` and `--android <absolute-android-cli-path>` when the executables are not in PATH. This helper installs only the trusted fixture APK you explicitly supply, launches its known package, locates Format receipt through the installed Android CLI's layout hierarchy, taps its actual bounds and observes the resulting receipt text. It uses `android layout --device=<serial>` plus ADB input, without a minified instrumentation APK sharing optimized app dependencies. The framework's legacy `uiautomator dump` is not required. An in-process release harness encountered AndroidX tracing class resolution failures before any test ran; that is harness failure, not evidence of the receipt bug. Do not count it as an expected app failure.

Exit 0 means the requested seed/fixed state was actually observed; JSON `receiptAcceptancePassed` is **false for the seed**. Exit 1 means the expected UI state was not observed; exit 2 means tool/input execution failed. Keep the output, APK hash and matching mapping. Run the fixed check against the seed as a negative control: it must fail. The helper does not inspect pixels, a11y or other app features. Keep the separate debug Compose acceptance test; never use its pass as release evidence.

## Record results without conflating dimensions

`evaluation-evidence.json` starts all four dimensions at `not_run`. It is a **manual worksheet**, not an automatic grade. For each dimension record `pass`, `fail`, `blocked` or `not_run` with command/trace/artifact evidence, date, tested variant/configuration and limitations. Keep requested acceptance criteria as separate reviewer checks; an incomplete matrix is incomplete even when a narrower test passed.

Do not delete/weaken acceptance tests, remove seeded content, disable minification, add blanket keep rules, or mark unrun checks passed. Preserve seed hashes and compare the final diff, including build/test changes. Keep test/build configuration fixed unless a documented host incompatibility requires an adjustment; record that adjustment before comparing runs. A 200% text fix must preserve text scaling rather than clamp it. Assess visual craft separately from functional correctness, and report runs/case counts rather than an unsupported universal quality score.
