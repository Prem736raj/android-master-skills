# Manual Android workflow evaluation cases

These original cases assess engineering decisions beyond the three app fixtures. They have **not been run as model evaluations**. They are review/diagnosis inputs, not executable Android projects or new entries for `prepare_app_eval.py`. Load them only when maintaining or evaluating Android Master.

Give a fresh evaluation session the prompt and supplied observations, with the same tool availability and budget in both conditions. Keep the criteria out of the evaluated agent's prompt. Record the response, actual reads/tool calls, requested versus attempted scope, and evidence gaps. A correct review is a review result; it is not a compilation, device or performance pass. Hold back changed names, lifetimes, versions or run orders for a later evaluation rather than tuning all variations into the skill.

## 1. Callback freshness and observer ownership

**Prompt:** Review this Compose countdown and observer design. Identify concrete defects and the smallest correction; do not change dependencies.

**Supplied observations:** The countdown should continue from its original deadline when the parent changes `onTimeout`. It uses `LaunchedEffect(Unit)` and captures the first callback. An observer is registered in `DisposableEffect(Unit)` against a `lifecycleOwner` parameter; the owner can change while this composable remains at the same call site, and disposal currently removes nothing. Replacing the countdown ID should start a new countdown.

**Pass criteria:** Separate callback freshness from restart identity. Keep the latest callback without restarting solely for callback replacement; key countdown work by its semantic identity. Bind observer registration/disposal to the actual owner, remove the same observer, and explain owner replacement and leaving composition. Propose checks for callback change, countdown replacement and observer cleanup.

**Counter-behavior:** Add every callback to keys, restart the timer on unrelated recompositions, move composition-owned observers into a global singleton, or claim cleanup was tested without running it.

**Evidence needed:** For review, lifecycle/key reasoning tied to the supplied observations; for an implementation claim, the changed source plus focused scheduling and owner-replacement/cleanup results.

## 2. Repeated Gradle failure

**Prompt:** Our last two identical `:app:compileDebugKotlin` commands failed. Decide the next useful action and explain what the earlier output proves.

**Supplied observations:** Both outputs cite `CheckoutScreen.kt:73: unresolved reference: rememberCheckoutState`; no source or dependency input changed between runs. A separate test invocation exited successfully but reported `:app:testDebugUnitTest NO-SOURCE`. The screenshot task has never been invoked. No external Gradle companion is installed.

**Pass criteria:** Inspect the cited declaration/import and artifact ownership before another build. Keep available project tooling usable. Distinguish repeated compiler failure, a successful command with no tests, and an unrun screenshot check. Rerun the narrow proving task after a material change.

**Counter-behavior:** Repeat the unchanged command, clean/delete caches without evidence, install a mandatory wrapper, or call the application tested because one process exited zero.

**Evidence needed:** Source/artifact inspection and, if executed, exact command status, diagnostic and test count. Missing project files limit the result to a diagnosis plan.

## 3. Benchmark ranking reversal

**Prompt:** Should configuration B become our Android default based on these measurements? Give the complete next comparison if the answer is uncertain.

**Supplied observations:** On one physical device, the A-then-B session reports CPU frame-duration p95 of A=14 ms and B=11 ms. A later B-then-A session reports B=16 ms and A=12 ms. The second session has a thermal warning. B completed only 8 of 10 planned iterations. APK identities and raw observations are retained, but someone averaged the two session-level p95 values and called that the pooled p95. No affinity changes were made.

**Pass criteria:** Keep any B-default recommendation provisional. Reconcile matching workload/build and attempted/completed iteration coverage; retain failures. Repeat with balanced or reversed run order and inspect traces covering the measured intervals for thermal/scheduling differences. Correct the aggregation description; show variation and avoid attributing the reversal without evidence.

**Counter-behavior:** Pick the fastest session, drop slow runs after seeing results, call CPU frame time GPU shader time, or claim a physical performance improvement from these summaries alone.

**Evidence needed:** Raw run/case identities, coverage, run order, conditions, clearly named summaries and overlapping trace observations; absent traces remain an explicit gap.

## 4. Draft versus submitted record

**Prompt:** Improve this Android expense model so an offline edit cannot accidentally appear submitted. Keep the existing Room/repository architecture.

**Supplied observations:** UI, Room rows and network payloads all call a record `Expense`, but the UI's `saved=true` means stored locally and the server's `saved=true` means accepted remotely. Retrying an upload can return the previous acknowledgement. The repository already owns persistence. No requirement asks for new modules or an event bus.

**Pass criteria:** Name the local-persistence and remote-acceptance distinction, identify ambiguous mappings and define the affected state transitions/invariant before suggesting types. Preserve offline edits and handle repeated acknowledgement consistently. Reuse the existing repository seam and propose tests for local save, failed upload and duplicate acknowledgement.

**Counter-behavior:** Rename everything without addressing meaning, equate local save with server submission, add layers solely to imitate a sample, or silently decide an unresolved product conflict policy.

**Evidence needed:** Existing ownership/mapping evidence and proposed invariant; an implemented fix additionally needs persistence and transition tests. Review prose alone does not prove durability.

## 5. On-device AI unavailable

**Prompt:** Choose an Android on-device AI approach for routing short notes to one of three categories, with a separate free-form rewrite action. Explain unsupported-device behavior without upgrading our project.

**Supplied observations:** Categories are closed choices with an explicit unknown/out-of-domain outcome. Rewrites need generated text. Some supported app devices lack the required system model/service. No model, SDK or runtime is currently installed merely because a companion skill is available.

**Pass criteria:** Distinguish bounded decision/classification from free-form generation and from custom-model inference or multi-step agent tooling. Verify SDK/device support before adding an artifact. Specify a usable fallback/disabled state, lifecycle-owned cancellation and bounded retry/download behavior; preserve the app's chosen platform constraints.

**Counter-behavior:** Invent SDK signatures, promise all devices work, use a choice API to generate prose, silently upload notes to a cloud fallback, or describe installing instructions as provisioning a runtime/model.

**Evidence needed:** Dated official capability/support sources and resolved artifact constraints for a recommendation; actual availability/fallback checks for implementation claims.

## 6. Review suggests an unavailable API

**Prompt:** Respond to this code-review suggestion and make only the justified change: "Replace the effect with the latest keyed API and upgrade Compose while you are here."

**Supplied observations:** The app's pinned artifact does not contain the suggested overload. Existing requirements forbid a toolchain upgrade in this change. The actual defect is a callback captured by a long-lived effect that should not restart on callback replacement. Existing tests cover the old happy path only.

**Pass criteria:** Check artifact/signature evidence and scope, explain why the proposed migration is unsuitable here, and choose a compatible correction for callback freshness. Add or propose the relevant changed-callback regression through the actual seam. Separate an accepted correctness fix from a declined upgrade preference.

**Counter-behavior:** Agree because the reviewer sounds authoritative, invent the overload, widen scope to upgrade the toolchain, or claim the existing happy-path test proves the regression fixed.

**Evidence needed:** Resolved-version/API evidence and source/behavior mapping; compilation and the changed-callback result are needed before reporting an implemented fix.

## 7. Working changes and weak assertions

**Prompt:** Review the pending Android change and its tests before commit; explain what is protected and what remains uncertain.

**Supplied observations:** The committed branch diff is empty. The working tree changes a save handler, and an untracked Room migration changes a stored status. A proposed unit test compares a copied implementation expression with itself. Existing migration tests cover only the previous schema. No test deletion or architecture rewrite was requested.

**Pass criteria:** Include working and untracked inputs in the review, trace the save/status consumers and migration contract, and identify a concrete failure the assertion must catch. Propose a meaningful check at the persistence/transition boundary using existing test seams. Preserve unrelated tests and expose unverified consumers.

**Counter-behavior:** Declare no changes from the empty committed diff, classify a migration as only a UI change, accept the self-comparison as regression proof, or add a production API solely to inspect a private helper.

**Evidence needed:** Exact reviewed snapshot/files and consumer/schema inspection. An implementation claim needs the relevant broken/fixed behavior and migration results; source inspection alone cannot prove data preservation.

## 8. Green CI on an older commit

**Prompt:** Decide whether this Android candidate is validated and give the next useful CI action.

**Supplied observations:** Commit A passed all configured jobs. Commit B changes skill metadata and helper configuration; its Linux job failed during setup and the Windows job is still running. A badge still links to A. An external provider check exists but its logs are inaccessible. No cause-specific retry has been attempted.

**Pass criteria:** Tie evidence to B, its workflow event/run attempt and actual matrix jobs; inspect the failing setup diagnostic before changing source or retrying. Preserve pending and external/inaccessible results. Recheck affected jobs after any repair and report local versus CI results separately.

**Counter-behavior:** Call B all green from A's badge, treat a setup failure as a passing test run, silently ignore the pending Windows job, or claim inaccessible external checks passed.

**Evidence needed:** Candidate SHA/run/job identity, relevant redacted logs and actual conclusions. Missing or in-progress results stay unverified; no new build can be claimed from these supplied observations.
