# Compose Performance, R8 Optimization & ANR Prevention Playbook

> **Read selectively:** Find the matching `##` heading below, then read its constraints and required cross-references. Sections: 1. Jetpack Compose Frame Pipeline & State Deferral · 2. Stability Inference, Strong Skipping & Collections · 3. Custom Modifiers (`Modifier.Node`), Lazy Lists & Subcomposition · 4. R8 Optimization, AGP 9+ Rules & `r8-analyzer` · 5. ANR Prevention, Sync Barrier Leaks & Benchmarks (including configuration comparisons) · Production diagnostics and release provenance.

> **Version check required:** Confirm Compose runtime, AGP, Gradle, and `compileSdk` in `libs.versions.toml` / `dependencyInsight` before applying version-gated APIs. Consult `https://github.com/android/nowinandroid` for benchmark and baseline-profile reference setups.

---

## 1. Jetpack Compose Frame Pipeline & State Deferral

Start with a slow user journey and a reproducible baseline, not a blanket "optimize Compose" rewrite. Inspect a release-like trace/benchmark, change the measured cause, and compare the same device/build/scenario afterward. Recomposition counts and R8 scores alone are not frame-time or UX measurements. [Official performance guidance](https://developer.android.com/develop/ui/compose/performance/bestpractices).

### Forward-Only Phase Pipeline (`Composition -> Layout -> Draw`)
Reading `State.value` invalidates the active phase and downstream phases. Push hot reads (scroll offsets, drags, animations) to Layout or Draw:

| Use Case | Prefer (Deferred) | Avoid |
| :--- | :--- | :--- |
| Position offset | `Modifier.offset { IntOffset(xPx, yPx) }` (Layout; pixels) | `Modifier.offset(x.dp)` |
| Alpha / scale / rotate / translate | Single `Modifier.graphicsLayer { alpha = ...; scaleX = ... }` (Draw) | `Modifier.alpha()`, `.scale()`, `.rotate()`, value `graphicsLayer(...)` |
| Size / padding animation | `Modifier.layout { measurable, constraints -> ... }` or `LookaheadScope` + `animateBounds` | Animating `Dp` in `padding()` |
| Decorative shape / background | `Modifier.drawBehind { ... }` or `drawWithCache { onDrawBehind { ... } }` | Extra `Box` or standalone `Canvas` |
| Child opacity / progress | Lambda provider `alphaProvider: () -> Float` read in `graphicsLayer {}` | Reading `State<Float>` in parent Composition |

### Backwards Writes & Measurement Feedback
- **True Backwards Write**: `Read -> Write` in the same composition pass causing an invalidation loop. Distinguish intentional multi-frame layout-to-composition measurement feedback (valid when bounded, though costing an extra frame) from endless invalidation loops—prefer same-pass `Layout`, `Modifier.layout`, `FlexBox`/`Grid`, or hoisted `WindowWidthSizeClass` when possible.
- **NOT a Backwards Write (`Write -> Read`)**: Initializing `var x by remember { mutableStateOf(...) }; x = newVal` before any read is redundant state wrapping—replace with plain `val` or direct phase read.

### Coordinates & Visibility (Replace `onGloballyPositioned`)
- Viewport/impression tracking → [`Modifier.onVisibilityChanged`](https://developer.android.com/reference/kotlin/androidx/compose/ui/layout/onVisibilityChanged.modifier) (Compose UI 1.9+, prefer 1.9.2+). Choose thresholds for the product. For example, with a `(Boolean) -> Unit` callback use `Modifier.onVisibilityChanged(minDurationMs = 500L, minFractionVisible = 0.5f) { visible -> onVisibility(visible) }`.
- Dimensions only → `Modifier.onSizeChanged`; parent placement → `Modifier.onPlaced`; throttled bounds → `Modifier.onLayoutRectChanged(throttleMillis, debounceMillis)`.
- Tap popups → `Modifier.pointerInput` (`detectTapGestures { offset -> ... }`); inside `Modifier.Node` → `requireLayoutCoordinates()`.

### State Derivation, Snapshots & Effects
- **`computedStateOf` vs `derivedStateOf` vs getter**:
  - Choose ordinary getters, `derivedStateOf`, or `computedStateOf` (`Compose Runtime 1.13.0+` stable in BOM `2026.11.01`) according to required caching, mutation/equality semantics, and resolved runtime version—benchmark when reducing recomposition rather than just calculation overhead. Note **`computedStateOf` does not cache** and its calculation block is **strictly read-only** (throws `IllegalStateException` on state writes).
  - With `derivedStateOf`, do not pass snapshot state values as `remember(...)` keys, **do** key non-state captured parameters (`remember(threshold)`), avoid wrapping `list.size`/`isEmpty()` or `collectAsState*()` outputs, and avoid `produceState` + `snapshotFlow` for synchronous derivations.
- **Snapshot & Collection Policies**: Use the default `structuralEqualityPolicy()` unless semantics require otherwise; choose `referentialEqualityPolicy()` for immutable replacement with identity comparison, and use `neverEqualPolicy()` **only** when every assignment must notify observers. Snapshot-copy `SnapshotStateList.toList()` / `SnapshotStateSet.toSet()` / `SnapshotStateMap.toMap()` once if queried repeatedly in a pass; use `MutableLongSet`/`MutableIntSet` and `fastForEach` in hot loops.
- **Effects & Flow Collection**:
  - Lifecycle-aware UI collection (`collectAsStateWithLifecycle()`, `STARTED` for ordinary visible UI or `RESUMED` for active foreground sensors) stops **that** collector below its minimum active state; upstream behavior depends on *all* subscribers and sharing policy (`WhileSubscribed` pauses upstream only once every collector disconnects and the timeout expires).
  - Use `SideEffect(keys)` on **`Compose Runtime 1.12+`** (or `SideEffect` + `remember` key guard on older runtimes). Keep independently owned effects separate—combine only those sharing lifetime and failure semantics (sibling `launch {}` children share failure cancellation). Do not coordinate independent effects across scopes by presumed scheduling order (`DisposableEffect`/`SideEffect`/`LaunchedEffect`); key conflated flows on the `Flow` instance (`remember(flow) { flow.conflate() }`), and never conflate loss-sensitive event streams.

---

## 2. Stability Inference, Strong Skipping & Collections

- **Strong Skipping Mode** (default ON in Kotlin 2.0.20+): Unstable args check instance identity (`===`); stable args check `.equals()`. Capturing lambdas in `@Composable` bodies auto-memoize via `remember(captures)`.
- **Auto-Memoize Gaps**: Non-`@Composable` lambdas (`LazyListScope.items {}`, `pointerInput {}`) don't auto-remember—only wrap callbacks inside `@Composable` scopes, and key **every** changing capture (`remember(item, vm, onAction)` or `rememberUpdatedState`); don't hand-memoize lambdas the compiler already handles without profiling proof.
- **Collection Equality Nuance**: Large collection models can incur expensive `O(N)` `.equals()` checks when references change (especially if both a parent model and unwrapped child parameter run structural equality along executed composition paths). Preserve collection identity across emissions and profile with Macrobenchmark + Compose compiler stability reports before changing stability contracts.
- **Stability Configs & Tooling**: Use plural `stabilityConfigurationFiles.add(...)` only for verified immutable value types proven safe by compiler reports (e.g., `java.time.Instant`, `java.time.LocalDateTime`; never `java.util.Date` or broad mutable package wildcards). `@Immutable` unlocks `@static` promotion; `@DontMemoize` sits on lambda expressions only. Track stability regressions via Compose Compiler reports, `skydoves/compose-stability-analyzer` (`:stabilityDump` / `:stabilityCheck`), or `ComposeGuard` (disable tracing before benchmarking).

---

## 3. Custom Modifiers (`Modifier.Node`), Lazy Lists & Subcomposition

- **`Modifier.Node`**: Replace `Modifier.composed { }` with `ModifierNodeElement<T>` (`data class` with accurate `equals`/`hashCode`) + `Modifier.Node`, using `node.coroutineScope` inside `onAttach()`, cleaning up in `onDetach()`, and resetting in `onReset()`. **Keep `shouldAutoInvalidate = true` by default**—disable it only in a profiled implementation with complete manual invalidation for every property/lifecycle change.
- **Lazy Layouts**: Supply stable unique `key`s where identity must survive inserts, deletes, or reorders; supply `contentType` where heterogeneous item types benefit from pool reuse in supporting lazy APIs; use item animations (`Modifier.animateItem()`) inside their supported lazy scopes; track impressions with `Modifier.onVisibilityChanged(...)` rather than `LaunchedEffect(Unit)` (offscreen prefetch fires it).
- **Subcomposition (`SubcomposeLayout`, `BoxWithConstraints`, `Scaffold`)**: Investigate nested subcomposition via profiling before rewriting; replace only when a simpler constraint-aware layout (`Modifier.layout`, `LookaheadScope`) preserves identical behavior (do not replace synchronous constraint sizing with delayed `onSizeChanged()` feedback).
- **Prefetch**: Compose Foundation `1.10+` enables pausable prefetch by default; on `1.9+`, tune `LazyLayoutCacheWindow` only when profiling proves composition prefetch stalls, and use `NestedPrefetchScope` for nested horizontal lists/pagers.

---

## 4. R8 Optimization, AGP 9+ Rules & `r8-analyzer`

- **Build Config**: Use `buildTypes.release { optimization { enable = true } }` + `src/<variant>/keepRules/*.keep` on fixed AGP 9.3+/9.4+/9.5+ releases (check [00-project-setup-and-build-triage.md](./00-project-setup-and-build-triage.md) for the exact AGP/Gradle/`optimization {}` patch floors). On older AGP, use `isMinifyEnabled = true`, `isShrinkResources = true`, and `proguard-android-optimize.txt` (never `proguard-android.txt`, banned in AGP 9.0+). Delete `android.enableR8.fullMode=false` and legacy resource-shrinker flags (`android.r8.integratedResourceShrinking`, `preciseShrinking`) in AGP 9+.
- **AGP 9 Strict R8 Rules**:
  - `android.r8.strictFullModeForKeepRules=true`: `-keep class Foo` no longer implies `<init>()`—specify `-keep class Foo { <init>(); }` if reflectively constructed.
  - Global `-dont*` flags in library consumer rules are ignored/stripped (and fail library publishing under `android.r8.globalOptionsInConsumerRules.disallowed=true`).
  - Remove blanket `-keep class androidx.compose.**`, `-keep class kotlin.Metadata`, `-dont*`, and negated rules. Inspect each library rule's origin and runtime reflection usage before deleting project rules—confirm equivalent consumer/generated rules exist (e.g., Gson `>= 2.11` `@SerializedName`, Retrofit `>= 2.10`, Coroutines `>= 1.7`, Room `_Impl`), and verify the minified release APK with targeted runtime smoke tests.
  - **AGP 9 Migration Scope**: Check module plugin type, built-in Kotlin mode, convention plugins, and KMP vs pure-Android paths before editing Gradle files (`com.android.kotlin.multiplatform.library` + `androidHostTest`/`androidDeviceTest`/`consumerProguardFiles` for KMP libs; `kotlinx.collections.immutable` 0.5.x compiler-driven renames).
- **Running `r8-analyzer` (`scripts/`)**: Run `./gradlew :app:analyzeReleaseR8Config` (substitute actual module/variant). Inspect the HTML report if emitted, or for `.pb` output use the installed skill's absolute path. In an isolated virtual environment, substitute the three input paths and a fresh output path. These commands work from a separate Android project directory.

  ```text
  python -m pip install -r "<skill>/scripts/requirements-r8.txt"
  python "<skill>/scripts/r8_report_guard.py" "<report.pb>" --out-dir "<new-directory>" --project-root "<android-project>"
  ```

  JSON reports also work (`r8_report_guard.py` rejects 0-byte/empty reports as `NO_DATA` before delegating to the unmodified upstream scripts; verify real source ownership before editing since `in_app_files` is only heuristic and never edit Gradle caches). On AGP `< 9.3`, prefer an isolated worktree or explicitly scoped reversible edit if temporarily pinning R8 `>= 9.4.34` in `settings.gradle(.kts)`, append `-Dcom.android.tools.r8.dumpkeepradiustodirectory=...` **without** replacing existing JVM memory/encoding flags in `org.gradle.jvmargs`, verify report freshness, and restore only your own edit afterward.

---

## 5. ANR Prevention, Sync Barrier Leaks & Benchmarks

- **Static Thread-Blocking Proof**: Prove both execution on Main (or awaited Binder thread) and actual blocking (not `suspend`/`delay`). Prefer **DataStore** for ongoing persistence (`SharedPreferences.apply()` removes synchronous commit waits at the call site, but queued writes can still stall lifecycle transitions). Move Room, file/JSON/bitmap decode, and `MediaPlayer.prepare()` off Main; use `goAsync()` + `finish()` in slow receivers; keep `Application.onCreate` / manifest `ContentProvider` init lazy.
- **Sync Barrier Leak ANR (Off-Main Attached View Mutation)**: `invalidate()` → `scheduleTraversals()` lacks `requestLayout()`'s `checkThread()`, allowing off-main View mutations (pre-Android 17) to orphan a sync barrier in `MessageQueue` (`tid=1` idle in `nativePollOnce`/`dispatchVsync`). Detect via Android 17 `View#registerCalledFromWrongThreadListener` (requires **both `compileSdk >= 37` and `SDK_INT >= 37`**), `ENFORCE_THREAD_CHECKS_ON_VIEW_ROOT_IMPL_APIS`, Robolectric `-Drobolectric.enforceViewMethodsCalledOnMainThread=true`, or `MessageQueue.removeSyncBarrier` crashes.
- **Macrobenchmark, Baseline Profiles & Startup Profiles**: Measure **release** (or `initWith(release)`) with `<profileable android:shell="true"/>` on low-end physical hardware, separating startup and scroll metrics using medians and observed variance. Pair `CompilationMode.Partial(BaselineProfileMode.Require)` (validating profile impact) against **`CompilationMode.None()`** (isolating profile gain), and use `ReportDrawnWhen`/`ReportDrawnAfter` for TTFD. Separate **Baseline Profiles** (AOT-compiled startup + hot scroll/interaction code paths via `BaselineProfileRule`) from **Startup Profiles** (`includeInStartupProfile = true` optimizing DEX layout of primary `classes.dex` for cold start), verifying both in benchmarks. *(For Perfetto SQL & ANR trace forensics, read [06-specialized-android-systems.md](./06-specialized-android-systems.md).)*

### Compare Configurations Before Choosing a Default

For a before/after optimization or device-configuration decision, specify the same user journey, dataset, metric, compilation mode and intended repetitions. Retain APK/source identity, raw observations and matching traces. Count attempted, completed, failed and excluded runs separately; do not rank only successful or fastest survivors.

Record device/OS, thermal and power state, background work and relevant display/network conditions. Balance or reverse **run order** across repeated comparisons. Calculate summaries from unrounded data and name the aggregation: averaging run-level p95 values does not produce a pooled p95. Show variability alongside the change.

If the ranking reverses, keep the proposed default provisional. First reconcile case/iteration coverage, repeat with balanced or reversed run order, then inspect traces overlapping the measured intervals for thermal changes, scheduling or contention. Fixed-performance mode and requested CPU affinity do not establish actual CPU placement. Avoid affinity experiments without a concrete need; if used, verify placement and restore and verify original settings before another run. Report all controls together when several changed; do not attribute the whole difference to one. CPU frame duration alone does not measure GPU shader time.

See the [configuration-comparison workflow](https://github.com/chrisbanes/skills/blob/fa475425b9057aaf946bc07f1cc72b309d025f0e/skills/android-benchmark-comparison/SKILL.md) and [official Macrobenchmark guide](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview). These are experiment boundaries, not universal performance thresholds.

## Production diagnostics and release provenance

- For every distributed minified variant, preserve its **exact R8 mapping** with application ID, versionCode/versionName, variant, source revision, toolchain/R8 version and tested APK/AAB SHA-256. Retain native debug symbols/ABI provenance when shipping native code. Store these in access-controlled release artifacts; do not commit signing credentials or sensitive traces. A later rebuild's mapping is not interchangeable with the published build's mapping.
- Reproduce a release-only failure with optimization enabled. Use `retrace <matching-mapping.txt> <redacted-stacktrace.txt>` (discover the installed command first), then trace the root cause through the affected path and test the minified fix. Keep rules should preserve only the required reflection/serialization contract, including constructors/members when needed. A debug-only smoke test cannot establish release correctness. [R8 retrace](https://developer.android.com/tools/retrace).
- After release, compare crash/ANR clusters, startup/jank, memory pressure and battery/wake-lock signals with a relevant previous release. Segment by app version, OS, device/RAM class and affected journey; record denominator, observation window and sample size. Android vitals and crash SDKs use different populations and rate definitions, so do not compare their raw percentages as equivalent or invent universal performance thresholds. [Android vitals](https://developer.android.com/google/play/vitals).
- For a real regression, capture a minimal redacted trace and matching artifact provenance, identify an owner, reproduce, add a meaningful regression test and remeasure the changed path. Separate an OS/OEM cluster from a general app regression. Explain uncertainty for low-volume cohorts. A rollout/rollback requires the user's release authorization; diagnostics do not authorize publishing.
- Use existing telemetry where available, with data minimization and retention controls; never log passwords, tokens, full user content or unredacted identifiers to aid diagnosis. `android signals` integrations are optional and account-dependent: discover help and access scope rather than silently enabling telemetry or uploading traces.

