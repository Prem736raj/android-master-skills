---
name: android-master
license: Apache-2.0
description: >-
  Build, debug, review and verify Android apps. Use for Kotlin, Jetpack
  Compose, Material 3, AndroidX, Gradle/AGP, R8, Android-targeted KMP,
  accessibility, security, Room state, offline data, Firebase Auth, API clients, ANRs
  and Play releases. Skip pure JVM/server Kotlin, non-Android KMP,
  JavaScript-only work and prose-only summaries.
---

# Android Master

Start with the user's outcome, project instructions, relevant callers and resolved build. Reuse the app's theme and architecture. Make a small fix locally. Add a dependency, layer, screen or service only for a demonstrated need. Keep reviews read-only unless fixes were requested.

## Choose the smallest useful guide

Read the matching heading first. Follow links only when needed. In a multi-step task, use 07 for ownership or recovery alongside the actual feature guide. Companions are optional.

| User's task | Start here |
| --- | --- |
| Inspect a project, fix a Gradle/AGP failure, verify dependencies, select CLI/device | [00 Setup and build](./references/00-project-setup-and-build-triage.md) |
| Build or polish Compose UI, fix IME, accessibility, adaptation, navigation or motion | [01 Compose UI and UX](./references/01-compose-design-and-polish.md) |
| Protect credentials, storage, networking, permissions, IPC, WebView or private data | [02 Security](./references/02-android-security-and-privacy.md) |
| Investigate jank, benchmark results, obfuscated crashes, R8 or ANRs | [03 Performance and R8](./references/03-compose-performance-r8-anr.md) |
| Fix stale callbacks, state, coroutines, Flow, Room migrations, local versus remote save meaning or KMP boundaries | [04 Kotlin and architecture](./references/04-kotlin-architecture-and-footguns.md) |
| Debug, test, inspect screenshots, review a diff or evaluate this skill | [05 Verification](./references/05-testing-debugging-and-verification.md) |
| Use JNI, 16 KB pages, AGSL, passkeys, widgets, background work, media, device AI or Perfetto | [06 Specialized systems](./references/06-specialized-android-systems.md) |
| Coordinate specialists, use Gravitas or resume interrupted work | [07 Agent workflows](./references/07-agentic-workflows-and-companions.md) |
| Edit offline, retry uploads, reconcile accounts or protect unsent changes | [08 Offline sync](./references/08-offline-sync-and-delivery.md) |
| Connect Firebase, Google sign-in, Firestore or an authenticated API | [09 Authentication and APIs](./references/09-firebase-auth-and-api.md) |
| Prepare a Play listing, signing, bundle, test track or rollout | [10 Play releases](./references/10-play-release-readiness.md) |

For a release-only missing method, check the resolved build in 00 alongside 03. For a behavioral regression, integrated feature, disputed review or resumed task, also use the relevant test or evidence section in 05. A copy or spacing edit can stay in 01.

## Implement and prove the change

- Confirm version-gated APIs against the resolved artifact or matching official source. Check SDK, compiler, signature and opt-ins. Preserve compatible versions. Use the project's wrapper and the affected module/variant.
- Keep state in the lowest owner with the required lifetime. Preserve cancellation, keep blocking work off Main and mutate attached Views on Main. Validate external inputs and keep private credentials off devices and logs.
- For UI, choose the primary action, hierarchy and representative content first. Cover relevant loading, empty, failure and recovery states. Render and inspect the changed state, correct observed defects and exercise actual input. Report what remains unseen.
- Match each outcome to a fresh check after editing. One targeted check can cover a small change. Separate compile, behavior, visual and release results. Report failures and unavailable checks. Avoid claiming security or polish from a static scan.

## Optional shortcuts

Resolve paths from this skill's folder, substituting absolute paths. With Python 3.10+, run `python -I "<skill>/scripts/android_doctor.py" "<project>"` when setup is unclear. For a narrow read use `python -I "<skill>/scripts/read_section.py" 01 --list` then `--section "Render, Inspect"` instead of `--list`. Direct heading reads also work.

Read [05's helper contracts](./references/05-testing-debugging-and-verification.md#5-helper-script-contracts) before audit/export, or 03 before R8 analysis. Use fresh external output directories. Discover tools before use. Installing this skill adds no hooks or companion runtimes.
