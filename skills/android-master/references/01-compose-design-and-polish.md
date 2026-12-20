# Jetpack Compose UI Design, Polish & Anti-AI-Slop Playbook

> **Read selectively:** Find the matching `##` heading below, then read its constraints and required cross-references. Sections: 0. Design Intent -> Working Screen -> Visual Review · 1. Anti-AI-Slop Visual Craft & Material 3 Tokens · 2. Composable API & Slot Design · 3. Edge-to-Edge, Insets, Adaptive Layouts, Navigation 3 & Predictive Back · 4. Animations & Custom Drawing · 5. Selected Compose Visual & Interaction Pitfalls · 6. Comprehension, First Use and Task Continuity.

> **Version check required:** Verify resolved Compose UI, Material 3, Navigation 3, and `compileSdk` versions in `libs.versions.toml` / `dependencyInsight` before using version-gated APIs. Enforce component/modifier lint contracts via `https://github.com/slackhq/compose-lints` where compatible.

---

## 0. Design Intent -> Working Screen -> Visual Review

### Match the Requested Kind of Change

| Intent | Deliverable and preserved boundaries |
| :--- | :--- |
| Review/audit | Report observed issues, evidence and unrun checks. Make edits only when the request also authorizes fixes. |
| Polish/fix | Improve clarity, hierarchy, tokens, accessibility and defects while retaining recognizable branding and working flows. |
| Simplify | Reduce visual noise, redundant steps and unnecessary abstractions while preserving the requested outcomes. |
| Redesign | Change composition or identity when requested; retain required content, accessibility and behavior. |

Infer intent from the request and existing project. Routine fixes do not require repeated approval. For an unresolved consequential product decision, ask one focused question while continuing independent work. A small screen can use an inline brief; a large multi-session app can reuse an existing product/design note recording audience, primary tasks, theme decisions and accepted exceptions. Keep those notes current instead of creating a documentation framework for every feature.

### Native UI Critique Rubric

Review the affected task before reading detector output, so lexical findings do not substitute for observing the app. For each relevant dimension, record a concrete observation, impact, evidence/configuration and smallest useful fix:

| Dimension | What to inspect |
| :--- | :--- |
| Purpose and hierarchy | The primary task/action is apparent; competing emphasis has a reason. |
| Content and composition | Real content fits; grouping and density support the task; surfaces convey meaning. |
| Interaction and feedback | Actions are discoverable, reachable and reversible when appropriate; progress/errors preserve useful context. |
| Accessibility and adaptation | Labels, focus, contrast, scaling, window changes and IME behavior work in the affected configurations. |
| Product identity | Type, color roles, shapes, icons and motion form a coherent system appropriate to this app. |
| Simplicity | Features and visible controls earn their place; essential recovery, data integrity and accessibility remain intact. |

Use impact-based findings, not a universal numerical beauty score. Standard Material components/system fonts can be the right choice. Committed screenshots may be stale: record the build/state/device/theme that produced the inspected image. Mark unseen or unexercised behavior unverified; the Python pre-screen and a web-markup detector cannot establish Compose pixel quality. After fixing an observed issue, inspect the changed state again rather than restarting an unrelated stylistic rewrite.

### Establish a Direction Without Slowing the User Down
- **Match product scope and visual complexity.** A simple request can be a polished screen with one clear action. Improve typography, alignment, spacing and feedback before adding dashboards, custom controls or animation systems. Include features needed for the stated outcome; keep optional ideas as suggestions. Useful empty/error states and accessible interaction remain part of the requested feature, not an excuse to invent extra product flows.
- Inspect the existing app and any supplied mock/reference first. Preserve recognizable typography, layout rhythm and interaction patterns. For a greenfield screen, state a short design brief: user job, primary action, representative content, hierarchy, density and visual character. If no reference exists, choose a coherent direction and proceed; do not require the user to supply a mood board.
- Choose structure from the content: a readable list for repeated records, a list-detail flow for browsing and editing, an editorial layout for reading, or a dashboard only when comparisons and metrics are genuinely useful. Use a `Card` for a meaningful contained entity/group; avoid card-inside-card layouts and a card around every label, setting or statistic.
- Use contrast in hierarchy, not decoration: distinguish primary/secondary actions, group related items through alignment and spacing, and reserve prominent surfaces/color for information that deserves attention. Avoid interchangeable purple gradients, giant empty hero banners, repetitive pill badges, arbitrary shadows and invented metrics/testimonials. An existing brand or deliberate custom design can justify any of these treatments.
- Start with realistic names, long titles, mixed image ratios and actual data density. Specify image crop/aspect ratio, loading/error treatment, and licensed asset provenance. Do not add stock imagery or animations when they obscure the task.

### Complete the Interaction, Not Just the Happy-Path Screenshot
| State / interaction | Expected behavior |
| :--- | :--- |
| First load / refresh | Reserve sensible space, keep useful stale content during refresh where appropriate, expose progress without blocking unrelated actions |
| Empty / filtered-empty | Explain what is missing and provide a relevant next action or clear-filter control; distinguish these from failure |
| Error / offline | Preserve input and useful cached content, explain recovery, offer retry when meaningful; prevent duplicate submissions |
| Editing / validation | Keep labels and error/help text visible, use suitable keyboard/IME actions and autofill, retain drafts, show saving/saved/failure feedback |
| Destructive / undoable action | Use confirmation when consequences justify it, or a reliable undo path; keep focus/navigation predictable |
| Long / localized content | Wrap and reflow without fixed-height clipping; use truncation only when the full value is reachable |

### Render, Inspect, Refine
1. Capture the affected state with available Compose previews, an emulator/device screenshot or the project's screenshot harness. Discover tools before invoking them (`android --help`, installed device/MCP tools, or the existing HotSwan workflow). Tool names, hot-reload state and connected device identity must come from the environment.
2. Inspect the image against the brief or reference: hierarchy, alignment, density, baseline rhythm, typography, imagery, surfaces, icon consistency, clipping and system-bar legibility. Fix observed defects, then re-render the affected state. A screenshot's existence is not evidence that anyone inspected it.
3. Exercise actual input for behavior: tap, keyboard/D-pad, scrolling, IME, drag cancellation and Back as relevant. A static preview cannot prove focus, insets during IME animation, process death, or runtime navigation.
4. Finish when the affected states meet the brief and practical checks below pass. If the environment cannot render/run the screen, identify the remaining visual/runtime checks explicitly; never describe an unseen UI as visually verified. Keep iterations tied to observed defects instead of making endless stylistic rewrites.

Scale the visual matrix to the changed behavior; do not require its full Cartesian product for a tiny edit:

| Dimension | Representative checks |
| :--- | :--- |
| Theme | Light/dark, dynamic color on/off when supported, actual foreground/background pairs including selected/error states |
| Geometry | Narrow phone, landscape/short height, expanded/resized window; meaningful pane reflow rather than a stretched phone screen |
| Text | Default and 200% font scale, long content, an expanded pseudolocale and RTL for localization-sensitive layouts |
| System UI | Gesture/three-button navigation where applicable, cutouts, IME open/closed, status/navigation-bar icon contrast |
| Interaction | Loading/empty/error/populated, pressed/focused/disabled states, TalkBack/keyboard order, drag/scroll cancellation |

Sources: [Android layout principles](https://developer.android.com/design/ui/mobile/guides/layout-and-content/layout-basics), [custom design systems](https://developer.android.com/develop/ui/compose/designsystems/custom), [official Compose samples](https://github.com/android/compose-samples), [pseudolocales](https://developer.android.com/guide/topics/resources/pseudolocales). Use sample techniques selectively; do not copy whole sample-app architectures or override the product's identity.

## 1. Anti-AI-Slop Visual Craft & Material 3 Tokens

### Semantic Material 3 Components First
- Map UI patterns to semantic Material 3 widgets (`ElevatedCard`, `OutlinedCard`, `ListItem`, `SegmentedButton`, `PullToRefreshBox`, `ExposedDropdownMenuBox`, `SearchBar`, `HorizontalDivider`) instead of rebuilding surfaces out of `Box` + `.shadow()` + `.background()` + raw `Text`. Then verify semantics, interaction states, theme provisioning, and accessibility of all supplied custom slot content.
- Pull component paddings and sizing from Material 3 `*Defaults` (`ButtonDefaults`, `ListItemDefaults`, `CardDefaults`). *(Note: `ListHeaderDefaults` is Wear Compose M3 only.)*

### Theme Tokens, Dynamic Color, M3 `1.5.0` & Expressive
- Centralize app colors, `sp` typography, and shapes in `ui/theme/` via `MaterialTheme.colorScheme.*`, `MaterialTheme.typography.*`, and `MaterialTheme.shapes.*`—keeping direct `Color(0x...)` or literal `sp` outside `ui/theme/` only for justified exceptions (e.g., data-visualization palettes or targeted accessibility overrides).
- Provide complete light/dark `colorScheme`, `typography`, and `shapes` at root. Offer dynamic color on Android 12+ (`Build.VERSION.SDK_INT >= Build.VERSION_CODES.S`) when consistent with the product's branding and user preference; retain a coherent static fallback. Pair colors by semantic role (`primary`/`onPrimary`, `surface`/`onSurface`) and test text over imagery with an appropriate scrim.
- Promote repeated product spacing, shape, elevation and motion decisions into theme tokens. Keep meaningful local `dp` values for constraints, measurements and platform minimums; do not introduce a token or wrapper for every one-off number. Use localized string/plural resources and locale-aware numbers/dates; never concatenate translated fragments.
- `MaterialTheme.colorScheme` includes `scrim`, while application spacing scales (4dp/8dp grid) and semantic status/brand colors (success, warning) use `@Immutable` token classes provided via `staticCompositionLocalOf` with safe `@Preview` defaults. Read composition locals outside non-composable calculation lambdas and key derived `remember(...)` values by their dependencies.
- **Material 3 `1.5.0+` & Expressive**: Material 3 `1.5.0` (paired with Compose `1.13.0`) stabilizes many expressive widgets and updates stateful `SliderState` / `RangeSliderState` (originally introduced in M3 `1.2.0`). When using expressive motion/shapes, `MaterialExpressiveTheme` sets `MotionScheme.expressive()` automatically even when only `colorScheme` is passed; note `expressiveLightColorScheme()` is light-only (use `darkColorScheme()` / `dynamicDarkColorScheme()` in dark mode). Widget availability depends on your resolved Material 3 version.
- **Dark Mode & Contrast**: Verify >= 4.5:1 contrast for active body text and >= 3:1 for large text, meaningful icons, and control borders in **both** light and dark themes (inactive/disabled controls follow separate accessibility exceptions). Resolve app dark-mode preference at the theme boundary; if nested themes need the result, define an app-owned composition local rather than assuming `LocalIsDarkTheme` is a framework API. Do not communicate status using color alone.

### Shadows, Text Input, Images & Tooltips
- **Compose `1.9+` Shadows**: Place `Modifier.dropShadow(shape, Shadow(radius = 12.dp, spread = 0.dp, color = ..., offset = DpOffset(...)))` (or `Modifier.dropShadow(shape) { ... }` `DropShadowScope`) **before** `.background(...)`, and `Modifier.innerShadow(shape, ...)` **after** `.background(...)`. *(Fallback on `< 1.9`: `Modifier.shadow(elevation, shape)`.)*
- **Text Input**: Where the resolved Foundation and Material 3 versions support the needed `TextFieldState` (`rememberTextFieldState()`) overload, prefer it with `InputTransformation`/`OutputTransformation`; otherwise preserve proper IME composition behavior in value-based fields (note value-based `BasicTextField` is deprecated in Compose `1.13`). Debounce search with `snapshotFlow { state.text.toString() }.debounce(...)` in `LaunchedEffect`. Cap long-form prose widths with `Modifier.widthIn(max = ...)`.
- **Images & Click Sounds**: Use Coil `AsyncImage` (off-main decode + downsampling) for photos/large assets; keep `painterResource` for vectors/small icons. In Compose `1.13+`, `Modifier.clickable` plays standard Android click sounds by default—opt out with `SoundEffectOnInteraction(enabled = false)` if custom sound triggers exist.
- **Tooltips**: On large screens/desktop, use M3 `TooltipBox` (`PlainTooltip` / `RichTooltip`), resolving exact `TooltipBox`, `rememberTooltipState`, and `TooltipDefaults.rememberTooltipPositionProvider` (1.4.0+ vs `rememberPlainTooltipPositionProvider()` on 1.3.x) signatures for your Material 3 version.

### Vector Icons & Anti-Emoji Hygiene
- Replace structural emoji icons (`🎨`, `🚀`) with consistent `ImageVector` / vector XML assets. Use `Icon(...)` (auto-tints via `LocalContentColor`) or `Image(colorFilter = ColorFilter.tint(...))`, `rememberVectorPainter(imageVector)` for `Painter` slots, standalone `val AppIcons.Foo: ImageVector` properties for R8 tree-shaking, `autoMirror = true`, and `start`/`end` padding.

### Accessibility, Focus & Keyboard Navigation
- **Form autofill**. For a supported field, use `Modifier.semantics { contentType = ContentType.EmailAddress }` with `androidx.compose.ui.semantics.semantics`, `androidx.compose.ui.semantics.contentType` and `androidx.compose.ui.autofill.ContentType`. A semantics wildcard misses the last import. Compile the screen and verify the visible label, keyboard action and validation separately.
- **Touch Targets**: Keep active interactive controls >= `48.dp x 48.dp` (`IconButton` or `Modifier.sizeIn(minWidth = 48.dp, minHeight = 48.dp)`).
- **Semantics**: Set `contentDescription = null` on decorative assets; provide localized `contentDescription` on icon controls; use `Modifier.semantics(mergeDescendants = true) {}` on grouped rows (if using `clearAndSetSemantics`, explicitly re-declare role, click actions, and state); set `heading()` on section titles, `liveRegion` on dynamic announcements, and `CustomAccessibilityAction` alternatives for swipe/drag gestures. Test at **`fontScale = 2.0f` (`200%`)** and verify reduced-motion behavior.
- **Focus & Keyboard**: Never call `requestFocus()` during composition—request it from event callbacks or post-composition effects (`LaunchedEffect`) when the target exists. Preserve focus by stable item identity through refresh/reorder; if removed, choose a deterministic nearby fallback. Keep normal traversal unless a specific edge is wrong, and restore focus when dismissing an overlay. Note `Modifier.onFocusedBoundsChanged` no-ops in Compose `1.13`—use `FocusTargetModifierNode.getFocusedRect()`. Handle shortcuts via `Modifier.onPreviewKeyEvent`, consume only handled keys, and handle repeats intentionally (Android-specific repeat information is on `nativeKeyEvent`; verify cross-platform APIs before using them). Let navigation/overlays own Back and Escape appropriately.
- **Accessible Custom Controls**: Prefer `toggleable`/`selectable`/`clickable` to bare pointer handlers for standard controls. Supply state/error/progress/range semantics where needed and distinguish input focus from accessibility focus. Avoid merging a row that contains independently actionable children into an unusable single target. Pair manual TalkBack/keyboard checks with [automated checks in 05](./05-testing-debugging-and-verification.md#accessibility-and-visual-evidence).

---

## 2. Composable API & Slot Design

- **Parameters & Modifiers**: Required data → callbacks (or sealed `onEvent` sink) → `modifier: Modifier = Modifier` → optional slots/defaults (`XxxDefaults`). Every layout-emitting helper whose root layout callers may size/align should accept `modifier: Modifier = Modifier` regardless of visibility.
- **Root Modifier Placement**: Always place caller `modifier` **first** on the root node (`modifier.intrinsicModifiers...`). Apply internal defaults afterward using constraint-respecting APIs such as `.defaultMinSize(...)`.
  - **Modifier order follows intended behavior**: External margin stays outside the hit area; internal padding normally belongs inside the clickable surface. Put clipping before click indication when corner-clipped ripples are wanted; keep drop shadows outside that clip and draw inner shadows after the background. Verify hit bounds, ripple bounds and clipping instead of applying one universal chain.
- **Conditional Roots & Slots**: Apply `modifier` directly to **each** `if`/`else` root branch rather than wrapping in an artificial `Box`. Prefer `@Composable` slots (`(@Composable () -> Unit)? = null` when omission hides a wrapper/gap/divider; `@Composable () -> Unit = {}` when emitting nothing in place), adding `RowScope.`/`ColumnScope.`/`BoxScope.` receivers only when caller alignment/weight control is part of the public contract.
- **Animated Overlays**: Both scoped and top-level `AnimatedVisibility` emit a layout. Fully qualifying the function does not turn a `Column` child into an overlay. Put the underlying content and animated overlay as siblings in a `Box`, with explicit alignment/z-order; choose scoped enter/exit behavior deliberately. [API behavior](https://developer.android.com/reference/kotlin/androidx/compose/animation/AnimatedVisibility.composable).
- **Layout Primitives**: `Column`/`Row` (+ `key(item.id)`) for small bounded lists; `FlowRow`/`FlowColumn` or `FlexBox` (stable in Compose `1.13`, experimental in `1.11–1.12`) for wrapping according to project compatibility; `Grid` (stable in Compose `1.13`, `GridTrackSize.MinMax(0.dp, 1.fr)` when hosting a `LazyColumn`) for non-lazy 2D structures; `LazyColumn`/`LazyVerticalGrid` with stable unique keys for large datasets. Keep same-axis nested scrolling bounded or flatten items into one lazy container; do not put an unbounded lazy list in a scrolling `Column`.

---

## 3. Edge-to-Edge, Insets, Adaptive Layouts, Navigation 3 & Predictive Back

### Edge-to-Edge & Insets (`compileSdk`/`targetSdk >= 35`)
- Call `enableEdgeToEdge()` on every `ComponentActivity` before `setContent`; set `window.isNavigationBarContrastEnforced = false` (API 29+) when bottom bars extend to the edge. Only set `decorFitsSystemWindows = false` on full-screen `Dialog`s when you explicitly handle their window insets.
- Determine inset ownership at each layout boundary and test **IME + bottom-chrome overlap**, navigation bars, horizontal display cutouts (`WindowInsets.safeDrawing.only(WindowInsetsSides.Horizontal)` on side-edge panes), and `200%` font scaling: pass `Scaffold`'s `innerPadding` to `LazyColumn(contentPadding = innerPadding)` + `Modifier.consumeWindowInsets(innerPadding)`. Adaptive scaffolds (`NavigationSuiteScaffold`, `ListDetailPaneScaffold`) consume chrome insets but do **not** pass `PaddingValues` into inner screens—apply content insets inside each screen/list. Prefer `Modifier.fitInside(WindowInsetsRulers.Ime.current)` (when supported) or `Modifier.imePadding()` before `verticalScroll()`.

### Adaptive Layouts & State Preservation
- Default to responsive window-class layouts (`currentWindowAdaptiveInfoV2().windowSizeClass`, falling back to `currentWindowAdaptiveInfo().windowSizeClass` on older `adaptive` versions, or `MediaQuery` in `1.11+`); only lock orientation or add `configChanges` for explicitly justified specialized screens.
- Preserve scroll/UI state across resize (`rememberSaveable`, `rememberSerializable`, `rememberLazyListState()`, `rememberScrollState()`; delegating `MutableState<T>` uses `stateSaver = ...`). Save small keys/IDs and user input, not large lists or bitmaps in saved-state Bundles; reload durable data from its owner. On desktop/pointer UIs, use `Modifier.pointerHoverIcon(...)` where it communicates an action.

### Navigation 3 (`1.2.2+`, `compileSdk >= 36`) & Predictive Back
Use this section when navigation is actually needed or the project already uses Navigation 3. A single-screen feature can remain one screen; it does not require a new navigation dependency or route hierarchy.
- Model `@Serializable NavKey` routes in `rememberNavBackStack(...)` mutated by a UDF `Navigator` and rendered with `NavDisplay`. Add `rememberSaveableStateHolderNavEntryDecorator()`, and include `rememberViewModelStoreNavEntryDecorator()` only when destinations hold entry-scoped `ViewModel`s. When destinations exchange in-memory UI results, add `rememberResultEventBusNavEntryDecorator()` (`LocalResultEventBus` / `ResultEffect`)—noting `ResultEventBus` is **in-memory only**, so persist critical/process-death-sensitive outcomes in `NavKey` state, `SavedStateHandle`, or Room/DataStore.
- Multi-pane adaptive scenes (`rememberListDetailSceneStrategy()` / `rememberSupportingPaneSceneStrategy()`) require `androidx.compose.material3.adaptive:adaptive-navigation3` and `@OptIn(ExperimentalMaterial3AdaptiveApi::class)` (plus independently versioned Lifecycle/Adaptive deps). Guard taps with `dropUnlessResumed { ... }`.
- **Predictive Back (`androidx.navigationevent`)** `[compileSdk >= 36]`: Let `NavDisplay` handle Navigation 3 back gestures. Never override `navigationEventDispatcher` on `ComponentActivity` (`StackOverflowError`), never re-provide `LocalNavigationEventDispatcherOwner` inside dialogs, scope inactive pages with `rememberNavigationEventDispatcherOwner(enabled = isSelected)`, and keep a **1:1** pairing between `rememberNavigationEventState(...)` and `NavigationBackHandler`.

---

## 4. Animations & Custom Drawing

- Pick the smallest API (`AnimatedVisibility`, `animate*AsState`, `updateTransition`, `SeekableTransitionState`, `animateContentSize`, `AnimatedContent` / `Crossfade`, `Animatable`) and supply `label` on APIs that expose a `label` parameter. In `AnimatedContent`, render strictly from the lambda's `target` parameter (never captured outer state).
- Use `MaterialTheme.motionScheme.*SpatialSpec()` for layout/position and `*EffectsSpec()` for color/alpha. Defer hot reads via `Modifier.graphicsLayer { }`, `drawBehind { }`, and `offset { IntOffset(...) }`. Retain shared-element participation until transitions complete (handle lazy disposal explicitly rather than cutting visibility mid-flight).
- Cache `Path`/`Brush`/`Shader` in `Modifier.drawWithCache`, reuse `Path.rewind()`, and guard `DrawScope` math against `size.minDimension <= 0f`. *(For AGSL `RuntimeShader` and `LayerOutsets`, read [06-specialized-android-systems.md](./06-specialized-android-systems.md).)*

---

## 5. Selected Compose Visual & Interaction Pitfalls

1. **Scrim Gradient Color & Banding**: Where visual testing reveals a muddy gray band or sharp slope kink fading to `Color.Transparent`, fade toward `targetColor.copy(alpha = 0f)` matching the actual painted container and smooth with multi-stop easing.
2. **Angled Gradients**: `Brush.linearGradient(..., end = Offset.Infinite)` follows the box diagonal (`atan2(h, w)`), not 45°. For arbitrary angles, compute edge intersections from `size` inside `drawBehind`.
3. **`ElevatedFilterChip` & Ripples**: Zeroing only resting elevation leaves pressed/hovered defaults painting dark halos through transparent chips—zero all states in `elevatedFilterChipElevation(...)` or use flat chips. Leave `RippleConfiguration.color` unset so ripples follow `LocalContentColor`. Never stack `.clickable` + `.combinedClickable` on one node.
4. **Slide Offsets & `Crossfade`**: `slideIn/OutVertically|Horizontally` default to half-size (`±it / 2`); choose half-size or full-size (`{ -it }`/`{ it }`) intentionally. In `Crossfade`, constrain height when swapping mismatched children so shorter states don't snap.
5. **Pre-Animating Self-Animating Widgets**: Pass discrete target states to indicators/morph shapes with internal `Animatable`s rather than externally tweened floats.
6. **Layered Borders vs Offscreen Blending**: Prefer `.clip(shape)` → `.drawBehind` → `.padding(borderWidth)` → opaque inner `Surface(shape)` over per-item `CompositingStrategy.Offscreen` + `BlendMode`.
7. **`weight(1f)` & Hidden Slots**: `weight(1f)` defaults to `fill = true`—use `weight(1f, fill = false)` with `Arrangement.Center` when short content shouldn't strand trailing icons. Gate unavailable optional slots at the parent so hidden children don't leave empty spacers/weights.
8. **Lazy Spacing & Drag-Reorder**: Keep `if` checks *outside* `LazyColumn` `item {}` blocks (empty `item {}` slots still receive `Arrangement.spacedBy` gaps). For drag-reorder lists, coordinate gesture detection cleanly so scrolling isn't blocked (handling cancellation, auto-scroll when needed, `zIndex(1f)` + `graphicsLayer`, and committing on drag end), and provide `CustomAccessibilityAction` alternatives for keyboard/TalkBack users.
9. **Theme-Scope & Inset Siblings**: Compose `Dialog`s within the same composition tree inherit caller `CompositionLocal`s/`MaterialTheme`, whereas independent root windows (`ComposeView`, `DialogFragment`, Service overlays, AppWidgets) do not unless wrapped explicitly. Inset consumption flows parent → child only (zero `WindowInsets(0)` on lower stacked bars while keeping horizontal cutouts via `WindowInsets.safeDrawing.only(WindowInsetsSides.Horizontal)`).
10. **Editable Drafts & Slider Extremes**: Key editable drafts by record identity + explicit reset policy (never silently clobber unsaved edits on every upstream refresh); choose explicit confirm or guarded focus-loss auto-save deliberately. Ensure `Slider` `valueRange` (or `SliderState` in M3 `1.2.0+` / `1.5.0`) covers stored/migrated values so taps don't clamp real data; trigger haptics/confetti from tap handlers rather than async boolean edges.

## 6. Comprehension, First Use and Task Continuity

### Make Each Message Explain the Actual Outcome

Review the affected flow's language alongside its behavior. Use the same product term across controls, validation and confirmation; name an action's object when the surrounding context is insufficient. A destructive confirmation should identify the affected object and scope, rather than ask an ambiguous yes/no question. Preserve established domain terminology and factual/legal meaning.

| Observed state | Information the user needs |
| :--- | :--- |
| Local save completed; upload pending | Distinguish saved on this device from accepted remotely; do not announce completion of an unfinished operation. |
| Validation failed | Identify the field and how to correct it; retain entered values and keep the explanation associated with that field. |
| Request failed; cause unknown | State the failed operation and available recovery without inventing a cause, completion time or progress percentage. |
| Action unavailable | Explain the relevant prerequisite near the action when it would otherwise be unclear; offer a usable alternative where one exists. |

Keep visible labels and accessibility names consistent. Announce meaningful status changes without flooding TalkBack with every progress tick; prefer polite announcements unless the event warrants interruption. Test complete localized messages, plurals and dynamic values in context. This extends [Impeccable's clarity workflow](https://github.com/pbakaus/impeccable/blob/6b31da1dc1b88259f599e00dd33099cf17b0dda2/skill/reference/clarify.md) with [Compose semantics](https://developer.android.com/develop/ui/compose/accessibility/semantics); a wording change alone cannot fix an incorrect operation state.

### Reach First Value Without Forcing a Tour

For requested onboarding or an observed first-use obstacle, identify the first useful task and remove unnecessary prerequisites. Reuse an empty state or contextual hint before adding tutorial screens. Keep optional teaching dismissible and honor its dismissal in the appropriate account/feature scope; another account's completion must not hide required guidance. A fresh screen does not automatically need onboarding, sample data, analytics or an account flow.

Ask for a runtime permission when the user enters the feature that needs it. Explain its effect and preserve cancellation or denial as a usable state; do not repeatedly prompt on every recomposition or block unrelated features. Recheck actual permission/capability state rather than treating a dismissed explanation as a granted permission. See [Android permission UX](https://developer.android.com/training/permissions/requesting) and [02's permission boundaries](./02-android-security-and-privacy.md#3-ipc-intents-permissions-providers-services--deep-links).

The approach is informed by [contextual onboarding](https://github.com/pbakaus/impeccable/blob/6b31da1dc1b88259f599e00dd33099cf17b0dda2/skill/reference/onboard.md) and [UI UX Pro Max's outcome-focused guidance](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/7a2be2524d438f1b9518172cdefcafde63d8ef9a/.claude/skills/ui-ux-pro-max/SKILL.md). Apply the useful decision pattern, not web libraries, pixel defaults or mandatory design-system generation.

### Preserve the Task When Motion or Work Is Interrupted

Keep the final state, controls and success/error meaning usable with system animations disabled. Inspect custom loops, shaders and decorative motion separately rather than assuming a standard transition's behavior covers them. Rapid repeated input, navigation away and returning during an operation must not strand a hidden action, steal focus or announce stale success. Check the resolved [motion-duration contract](https://developer.android.com/reference/kotlin/androidx/compose/ui/MotionDurationScale) before introducing custom handling.

Exercise first use, dismissal/return, denial and recovery only where affected; inspect normal and disabled-animation states for changed motion. Record observations rather than infer completion from a static screenshot. The optional [design workflow cases](../assets/evals/design-workflow-cases.md) are maintenance inputs, not executed UX or device evidence. Sources checked 2026-12-10; no upstream workflow runtime is bundled.
