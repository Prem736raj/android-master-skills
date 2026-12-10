---
name: android-master
license: Apache-2.0
description: >-
  Build, polish, debug, review, and verify Android apps with Kotlin, Jetpack
  Compose, Material 3, AndroidX, AGP, R8, and Android-targeted KMP. Use for Android
  UI/UX, architecture, lifecycle, security, storage, performance, and releases.
  Skip pure JVM/server Kotlin, non-Android KMP, and prose-only summarization.
---

# Android Master

Build useful Android apps with deliberate visual design, simple architecture, and evidence of working behavior. Match the existing product and the user's requested scope.

## Working loop

1. **Ground the change.** Inspect the project instructions, existing screen/theme patterns, relevant callers, and actual build configuration. For a new feature, identify the user outcome and representative content. Ask only when a missing decision materially affects the result; otherwise state a reasonable assumption and proceed.
2. **Choose a coherent UI.** For UI work, load reference **01**. Establish hierarchy, primary action, layout and visual direction before coding; preserve an existing design system. Represent relevant populated/loading/empty/error states for the affected flows. Avoid generic card grids, decorative gradients, emoji controls, arbitrary colors and wrapper bloat.
3. **Implement a working slice.** Use UDF and lifecycle-owned state at the appropriate scope. Keep behavior in its natural owner, add layers/dependencies only for a concrete need, and check changed behavior through a meaningful seam. Start with reference **04** for architecture and **05** for tests/debugging.
4. **Inspect and verify.** For visual changes, render/capture the affected UI, inspect it against the design intent, and correct visible defects. For substantial work, map each acceptance criterion to a proving check and observed result; one check can cover a small edit. Run fresh checks proportional to the change. State exactly what passed and what could not run; compilation, screenshots, benchmarks, and security tools prove different things.

## Essential constraints

- **Scale to the request.** Build the requested features with the simplest adequate UI and architecture. Keep a simple app simple: introduce extra screens, abstractions, modules or services only for a demonstrated need. Preserve accessibility, error handling and lifecycle correctness at every size.
- **Match resolved APIs.** Read the version catalog/build files first. Before adding a version-gated API, confirm the owning artifact, opt-ins, SDK/toolchain requirements and exact signature from official docs/source or the resolved artifact, then compile the changed target. Use `dependencyInsight` when resolution is uncertain. A Compose BOM governs only its listed artifacts; it does not select AGP, the Kotlin compiler, Navigation 3 or ConstraintLayout. Do not upgrade a project merely to imitate examples here.
- **Keep boundaries safe.** Keep private credentials off clients/logs, validate external input at trust boundaries, preserve coroutine cancellation, keep blocking work off Main, and mutate attached Views on Main. Read **02** for changes involving auth, IPC, networking, WebViews, sensitive data or release security.
- **Keep evidence honest.** Do not call a UI polished or "AI-slop-free" without inspecting its rendered output. If rendering/device access is unavailable, complete the code checks and describe the unverified visual behavior. `android_audit.py` is a bounded heuristic pre-screen, never a compiler, taint analyzer or security certification gate.

## Read only the matching reference

| Task | Reference |
| :--- | :--- |
| Setup, dependency/API evidence, AGP/KMP/Gradle failure triage, Room configuration, Android CLI and fast device/build loop | [00 — Setup and build](./references/00-project-setup-and-build-triage.md) |
| Design brief, visual craft, tokens, M3/Expressive, accessibility, insets/IME, adaptive UI, Nav3, motion, UX writing and first-use flows | [01 — Compose UI/UX](./references/01-compose-design-and-polish.md) |
| Credentials, Keystore/DataStore, TLS, IPC/intents, permissions, WebView, privacy | [02 — Security](./references/02-android-security-and-privacy.md) |
| Compose phases/stability, lazy lists, controlled benchmark comparisons, R8/retrace, ANRs and production diagnostics | [03 — Performance and R8](./references/03-compose-performance-r8-anr.md) |
| Kotlin APIs, Compose state/effect ownership, Flow/coroutines, domain invariants, Android/KMP boundaries, Room migrations | [04 — Kotlin and architecture](./references/04-kotlin-architecture-and-footguns.md) |
| Behavioral/a11y/screenshot tests, debugging, impact analysis, concrete review findings, test value, verification and skill evaluations | [05 — Tests and verification](./references/05-testing-debugging-and-verification.md) |
| **Only the matching section when needed:** AGSL, JNI/16 KB native releases, Passkeys/restore/email, widgets, WorkManager/UIDT/FGS/Media3, on-device AI selection/fallbacks, Perfetto | [06 — Specialized systems](./references/06-specialized-android-systems.md) |
| Multi-step agentic Android work, optional Gravitas integration, specialist selection, delegation or interrupted-task recovery | [07 — Agentic workflows and companions](./references/07-agentic-workflows-and-companions.md) |
| Offline edits/uploads, durable pending work, idempotent retry, account/version reconciliation and upgrades with unsent data | [08 — Offline sync and delivery](./references/08-offline-sync-and-delivery.md) |

Find the matching heading in a reference and read that section with its relevant constraints; follow related sections only when the change needs them. Do not load every reference, scan the entire repository, install tooling, or run a full device suite for an unrelated small change. Discover optional Android CLI, lint, device, or hot-reload tools before using them; absence of a companion plugin does not block ordinary development. Use the existing Gradle wrapper and platform-appropriate shell syntax.

For multi-step Android work, use **07** to coordinate available companions. Keep one task owner and one existing evidence system; select specialists for concrete decisions. A small self-contained edit stays in the direct workflow. Installing Android Master does not install companion skills or enable runtime hooks.

## Helpers on demand

Python **3.10+**; resolve script paths relative to this installed skill, pass the target repository separately, and write output into a fresh temporary directory. Read [helper contracts in 05](./references/05-testing-debugging-and-verification.md#5-helper-script-contracts) before running audit/export helpers, or [03](./references/03-compose-performance-r8-anr.md) for R8 analysis. Treat every reported candidate according to its confidence and coverage status.
