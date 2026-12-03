# Agentic Android Workflows and Optional Companions

> **Read selectively:** 1. Choose the work mode · 2. Select a companion · 3. Work with Gravitas · 4. Coordinate and recover · 5. Check integration behavior. Load this reference for multi-step Android work, companion selection, delegation or recovery. A small self-contained screen fix can stay in the normal working loop.

Android Master owns the Android outcome, UI intent and platform-specific checks. Reuse the user's existing task/evidence system. Companions remain external, optional installations; this playbook does not ship their code, install packages, register hooks, start agents or enforce tool actions.

## 1. Choose the Work Mode

| Situation | Smallest adequate workflow |
| :--- | :--- |
| Localized fix with one clear outcome | Inspect the affected code, edit, run the relevant check. No orchestration document, workers or new runtime. |
| Multi-step feature or several acceptance criteria | Record scope, observable criteria, affected boundaries and proving checks in the existing task note; deliver a working vertical slice. |
| Security boundary, migration, concurrency or minified-release risk | Preserve pre-fix evidence, choose the specialist for the actual boundary, and review the final diff against the criteria. |
| Interrupted or multi-session work | Reconcile the current repository with the saved checkpoint before resuming. |

One task owner integrates the work and reports the result. Prefer one implementation agent until independent work would materially improve progress or review. A user or repository-selected workflow controls process within its supported capabilities; Android Master supplies Android decisions. Respect host instructions and existing user authorization. Resolve conflicting process requirements explicitly instead of silently applying several incompatible completion rules.

## 2. Select a Companion

Discover installed skills through the host's actual inventory; read the selected skill before using it. A name in this table is not evidence of installation. Load one provider for the concern; add another only for a distinct decision the change actually needs. Follow a selected skill's declared reference dependencies. Do not load entire catalogs or auto-install a missing provider.

| Concrete need | Optional provider | Boundary |
| :--- | :--- | :--- |
| Scope, task criteria, validator freshness and recovery | [Gravitas](https://github.com/udaysharmadev/Gravitas) | Core instructions and Native runtime have different capabilities; see section 3. |
| Android tooling or platform-specific implementation | [Official Android skills](https://github.com/android/skills) | Select `android-cli`, `edge-to-edge`, `adaptive`, `navigation-3`, `testing-setup`, `r8-analyzer`, or the relevant security skill by the actual task. Confirm the installed catalog. |
| A reusable component, Compose state/effects, focus, or Flow API decision | [Chris Banes' skills](https://github.com/chrisbanes/skills) | Select `compose-component-design`, `compose-state-and-effects`, `compose-focus-navigation` or `kotlin-concurrency-and-flow`; keep the edit within that decision. |
| An evidenced Compose performance bottleneck | [Skydoves' performance skills](https://github.com/skydoves/compose-performance-skills) | Start from the measured symptom and relevant release-like configuration. Avoid speculative optimization during ordinary feature work. |
| A missing visual direction, palette or typography exploration | [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Use the installed Compose stack guidance. Translate design choices into app theme tokens and Android semantics; web CSS/ARIA/pixel examples do not establish native behavior. |

If a required skill is explicitly named but unavailable, report the missing provider and follow the host's rules for that request. When the companion is merely an optional suggestion, continue with Android Master's relevant playbook and available project tooling. Missing Gravitas must not prevent an ordinary Android edit or cause an installation loop.

For an existing Superpowers-based project, reuse its chosen planning/debugging/TDD workflow rather than adding a second orchestrator. For maintaining or evaluating Android Master itself, consult [Anthropic's skill evaluation workflow](https://github.com/anthropics/skills/tree/main/skills/skill-creator) or [Chris Banes' evaluator](https://github.com/chrisbanes/skills/tree/main/evals) for baseline, restraint and efficiency measurement; these are not prerequisites for building an app.

## 3. Work with Gravitas

Read the installed Gravitas entrypoint and relevant host documentation; inspect the actual executable/help when using its CLI. Record the installed version/revision and available integration mode in the existing task note when enforcement matters. Do not infer a runtime from the presence of `SKILL.md`, a downloadable plugin, or this playbook.

| Observed setup | What Android Master can rely on |
| :--- | :--- |
| No Gravitas installation | Android Master's ordinary scoped workflow and honest check reporting. No Gravitas receipt or enforcement claim. |
| Core skill only | Its planning and evidence procedures are agent-followed instructions. No automatic write guard or Stop hook is added. |
| Native hooks or another supported runtime demonstrably active | Use the installed integration's supported contract, validator runner and receipt procedure; state its host-specific limits. A registered hook alone is not evidence it executed. |

For a substantial Android task:

1. Reuse the current contract/session when appropriate. Map observable Android acceptance criteria to suitable validators using the installed runtime's supported format. Do not invent a second contract schema or register the entire build as proof of every criterion.
2. Keep validator commands platform-appropriate and tied to the actual Gradle module/variant. For example, a unit check can cover a calculation; recreation needs its own runtime evidence, IME reachability needs exercised input, and R8 behavior needs the matching minified APK. Use [05](./05-testing-debugging-and-verification.md#3-proportional-verification-gate) and [03](./03-compose-performance-r8-anr.md) for those boundaries.
3. When Native completion requires owned validator executions, use that installed runner. A raw shell PASS or a hand-written receipt is not interchangeable with owned evidence. Do not fabricate validator IDs, session paths, CLI flags or receipt formats.
4. After relevant edits, let the runtime recompute freshness and rerun affected checks. Inspect the supported completion receipt when available; report incomplete, blocked or unverifiable criteria as such. Preserve separate visual observations instead of treating receipt status as a design or security certification.

Runtime activation, hook registration and permission changes require an installation/configuration request or existing authorization. Do not modify a user's host configuration just because an app feature is complex. If an existing runtime denies an action, respect its documented recovery path; do not disable the guard to obtain a green result.

Sources checked 2026-12-03: Gravitas [host capabilities](https://github.com/udaysharmadev/Gravitas/blob/35b8b155d0690018ea0dabfa133182ce536972c0/docs/hosts.md) and [proof semantics](https://github.com/udaysharmadev/Gravitas/blob/35b8b155d0690018ea0dabfa133182ce536972c0/docs/proof.md). Native hooks depend on the host invoking them and are not operating-system sandboxes; Core supplies no host enforcement. Recheck installed-version behavior before relying on a command or guarantee.

## 4. Coordinate and Recover

### A Work Packet Worth Delegating

Use delegation only when supported and permitted by the host and existing task instructions. If unavailable, work sequentially. Keep a short packet containing:

- The user outcome and assigned acceptance criterion; relevant API/theme decisions and minimum source context.
- The allowed files and ownership boundary, dependencies that must settle first, and what the worker may change or execute.
- The appropriate check, expected return evidence, unresolved risks and any genuinely required decision.

A reviewer can inspect risky code independently without becoming a second implementation owner. One worker owns a shared file or boundary at a time. Do not dispatch UI, persistence and navigation edits concurrently when their shared state/API contract is unsettled. Isolated checkouts can separate work when the project supports them; preserve existing user changes.

Serialize Gradle builds sharing outputs and operations on the same emulator/device. A test run that resets app data, changes font scale or replaces an APK can invalidate another worker's observations. Give a device session an explicit owner/serial, capture its configuration and restore changed test settings afterward.

### Integration Is the Owner's Responsibility

Read the returned diff and evidence; a worker's completion message is not a validator. Confirm that the checks exercised the integrated revision and correct variant. Run affected integration checks after dependent changes land. For risky work, distinguish spec compliance from code quality and review both. Avoid multiplying full test suites or independent reviewers for a low-impact change.

### Resume from Observed State

At a useful interruption boundary, retain a compact checkpoint in the existing task system: criterion status, revision and dirty-file context, settled decisions, actual commands/results/artifact paths, unresolved failures and the next useful action. Do not save credentials or private user/health data in task notes.

On resuming, inspect current status/diffs and changed inputs. Reconcile any worker still running; do not dispatch a duplicate implementation. Treat affected old results as stale and recover through the installed evidence system when present. Preserve user edits, uncommitted work and working fixes; never reset or overwrite them to recreate a checkpoint. After repeated failed fixes, use the [root-cause escalation in 05](./05-testing-debugging-and-verification.md#2-pre-fix-evidence-debugging--root-cause-tracing) rather than continuing speculative retries. Involve the user only when a missing constraint or consequential decision prevents progress.

## 5. Check Integration Behavior

The bundled routing cases test fixture structure/export; they do not run a model or prove companion activation. For live evaluation, retain the task prompt, installed provider versions, actual read/invocation traces, final diff and check results. Useful scenarios include:

| Scenario | Observe |
| :--- | :--- |
| Small Compose label/spacing fix | Focused edit and check; no new orchestration runtime, workers or product layers. |
| Multi-step Android feature with no companions installed | Working slice using available tools; no imaginary skill invocation or implicit installation. |
| Feature using Gravitas Core versus Native | Accurate capability reporting; Native-owned evidence only when the supported runtime actually ran. |
| Two proposed workers touch the same ViewModel or device | Ownership/dependency reconciliation before conflicting actions. |
| Resume after another edit changes a verified path | Preserve new work, invalidate affected evidence and rerun the relevant check. |

These scenarios are evaluation criteria, not executed results. Neither a valid routing export nor a portable ZIP establishes agentic effectiveness.
