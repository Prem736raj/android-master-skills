# Android Master Skills (`android-master`)

<!-- project-tour -->
![Android Master Skills · Python · Kotlin · GitHub Actions](docs/showcase/header.svg)

Give a coding agent a repeatable way to check an Android project before proposing changes.

[Releases](https://github.com/Prem736raj/android-master-skills/releases) · [Package checks](https://github.com/Prem736raj/android-master-skills/blob/main/.github/workflows/ci.yml) · [Portfolio](https://prem736raj.github.io/#android-master-skills) · [Report a security concern](SECURITY.md)

## Try it

Start with a disposable sample project. Ask the agent to identify the Android modules and build variants, then run a targeted verification task. Review the diff before accepting changes.

## How it works

**Project context → relevant skill guidance → local checks → evidence for review**

The development branch and published builds have separate lifecycles. CI exercises the tooling and checks the release packages.

<!-- /project-tour -->

Android Master steers an AI coding agent through deliberate UI/UX design, grounded API resolution, clean architecture, security hardening, measured performance, and evidence-backed verification. It does **not** generate or certify an app on its own — design intent, inspected UI renders, and executed checks make claims reviewable.

> **Scope:** Built for Android app engineering, Jetpack Compose, Android-targeted KMP, and Android Gradle Plugin work. It intentionally skips pure JVM/server Kotlin, non-Android KMP targets, and prose-only summarization.

---

## Start here

**[Try v1.10.0 RC 1](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.10.0-rc.1)** for Android doctor and the offline example. The [stable release](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.8.0) remains v1.8.0. See the [installation guide](#how-to-download--install) for setup.

Open your Android project in a skill-compatible coding agent. Start with one outcome. If the agent does not select the skill automatically, include `Use android-master` in your request.

| I want to… | Try this prompt |
| --- | --- |
| Understand an unfamiliar project | Use android-master to inspect this project without editing it. Explain which module builds the app, what's installed and the first check to run. |
| Repair a screen | Use android-master to keep Save reachable on a small phone at 200% text with the keyboard open. Preserve my theme. Show what changed and which checks ran. |
| Fix missing uploads | Use android-master to trace what happens if the app closes after saving. Preserve my newest edit when an older upload finishes. |
| Diagnose Google sign-in | Use android-master to compare the debug and Play signers for this Firebase variant. Explain any mismatch without displaying credentials. |
| Prepare for Play | Use android-master to review this bundle for internal testing. List blockers and draft release notes. Leave Play Console unchanged. |

<details>
<summary>Development and release notes</summary>

## What's new in v1.10.0

- [Android doctor](skills/android-master/references/00-project-setup-and-build-triage.md#read-only-project-diagnostics) inspects conventional projects, wrapper files, declared versions and local SDK availability without running build scripts.
- [Offline notes](examples/offline-notes/README.md) is a small Kotlin, Compose and Room app. Save, lose a simulated acknowledgement, restart and retry. Its test suite covers interrupted delivery and account changes.
- [Screenshot walkthrough](evals/visual-review.md) shows how to connect a visual observation to an interaction check and a specific correction.
- [Firebase, authentication and API integration](skills/android-master/references/09-firebase-auth-and-api.md) and [Play release readiness](skills/android-master/references/10-play-release-readiness.md) cover identity, error recovery, signing, release checks and rollout scope.
- The [entrypoint](skills/android-master/SKILL.md) is shorter. [Section lookup](#read-only-project-and-guide-helpers) returns a single heading and its subsections. Corrected the visibility callback example, Perfetto table, external R8 command and offline guide expectation.
- See [evaluation results and limits](evals/results/v1.10-review.md) for the scope of model, build and device checks. The full plugin and source checkout include examples and evaluation reports. A standalone installation includes all guides, helpers and portable fixtures.

## What's new in v1.8.0

- **Portable standalone skill:** routing cases, app-evaluation fixtures and legal files now travel with the skill folder. Its default helpers work without the parent repository.
- **More focused UI reviews:** intent-aware Compose critique helps an agent review, polish, simplify or redesign a screen while preserving the product's branding and requested scope.
- **Clearer proof of completion:** substantial changes map acceptance criteria to checks and observed results. Relevant reference sections load on demand to keep context focused.
- **Verified distributions:** full-plugin and standalone ZIPs include checksums. Copied-install and archive regressions run in Windows/Linux CI on Python 3.10 and 3.14.
- **Transparent evaluation evidence:** historical Android build/device controls are published separately from the planned, still-unrun with/without-skill study.

[Full version history](#release-history) · [v1.8.0 release and downloads](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.8.0) · [Passing v1.8.0 CI run](https://github.com/Prem736raj/android-master-skills/actions/runs/47006509669)

These changes improve the agent's workflow; they do not guarantee an app's visual quality, security or correctness. Render inspection and checks in the app's own environment remain necessary.

</details>

## Quick start

With the Antigravity CLI installed, run from outside an existing managed plugin folder:

```text
agy plugin install https://github.com/Prem736raj/android-master-skills
```

Then ask: **Use android-master to build or improve this Android feature.** For manual Git installations, use the update command below instead of reinstalling over the working folder.

## Releases & Download Links

| Version | Release Date | Release Notes & Tag | Direct Download |
| :--- | :--- | :--- | :--- |
| **v1.10.0 RC 1** *(Pre-release)* | 2026-12-20 | [Release notes and checksums](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.10.0-rc.1) | [Plugin ZIP](https://github.com/Prem736raj/android-master-skills/releases/download/v1.10.0-rc.1/android-master-v1.10.0-plugin.zip) · [Standalone ZIP](https://github.com/Prem736raj/android-master-skills/releases/download/v1.10.0-rc.1/android-master-v1.10.0-standalone.zip) |
| **v1.8.0** *(Latest stable)* | **2026-12-03** | [Release v1.8.0](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.8.0) | [Plugin ZIP](https://github.com/Prem736raj/android-master-skills/releases/download/v1.8.0/android-master-v1.8.0-plugin.zip) · [Standalone ZIP](https://github.com/Prem736raj/android-master-skills/releases/download/v1.8.0/android-master-v1.8.0-standalone.zip) |
| **v1.7.0** | **2026-12-02** | [Release v1.7.0](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.7.0) | [v1.7.0 Source ZIP](https://github.com/Prem736raj/android-master-skills/archive/refs/tags/v1.7.0.zip) |
| **v1.6.0** | **2026-12-02** | [v1.6.0 Maintenance Notes](#v160-changes--2026-12-02) | — |
| **`main` branch** | Updated continuously | [Prem736raj/android-master-skills](https://github.com/Prem736raj/android-master-skills) | [main.zip](https://github.com/Prem736raj/android-master-skills/archive/refs/heads/main.zip) |

---

## How to Download & Install

### Option 1: Install as an Antigravity Plugin (Recommended)

Installing the full repository as an Antigravity plugin gives you **both**:

1. The **skill** (`skills/android-master/SKILL.md` + on-demand reference playbooks + helper scripts).
2. The **auto-routing rule** (`rules/android-engineering.md`) so Antigravity can discover `android-master` for relevant Android tasks. Its `model_decision` trigger loads the rule on demand; activation is not guaranteed by file presence alone.

#### A. Clone with Git (easiest to keep updated)

**Windows (PowerShell):**
```powershell
git clone https://github.com/Prem736raj/android-master-skills.git "$HOME\.gemini\config\plugins\android-master"
```

**macOS / Linux:**
```bash
git clone https://github.com/Prem736raj/android-master-skills.git ~/.gemini/config/plugins/android-master
```

To update later:
```bash
git -C ~/.gemini/config/plugins/android-master pull
```

#### B. Download ZIP (without Git)

1. Download the **[v1.8.0 plugin ZIP](https://github.com/Prem736raj/android-master-skills/releases/download/v1.8.0/android-master-v1.8.0-plugin.zip)** (released **2026-12-03**).
2. Extract the archive and rename/place the extracted folder so `plugin.json` sits directly inside `android-master`:
   - **Windows:** `%USERPROFILE%\.gemini\config\plugins\android-master\plugin.json`
   - **macOS / Linux:** `~/.gemini/config/plugins/android-master/plugin.json`
   *(Avoid nesting an extra folder like `android-master/android-master/plugin.json`.)*

For a fixed release, use its versioned ZIP. Git clones and `git pull` follow `main`, which may contain documentation or development changes made after that release. A GitHub source ZIP contains repository sources; the two release assets above are the packaged distributions.

#### Verify a downloaded ZIP

Download its adjacent `.zip.sha256` file from the [release assets](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.8.0), or use the [release manifest](https://github.com/Prem736raj/android-master-skills/releases/download/v1.8.0/release-manifest.json). Compare the expected SHA-256 with:

```powershell
# Windows, in your downloads folder
Get-FileHash .\android-master-v1.8.0-plugin.zip -Algorithm SHA256
```

```bash
# Linux; on macOS use: shasum -a 256 <file>
sha256sum android-master-v1.8.0-plugin.zip
```

Use the standalone filename when checking that ZIP. Checksums detect changed bytes; they do not authenticate the publisher.

#### Verify the Plugin Installation

If you have the Antigravity CLI (`agy`) installed:

```powershell
# Windows (PowerShell)
agy plugin validate "$HOME\.gemini\config\plugins\android-master"
```

```bash
# macOS / Linux
agy plugin validate ~/.gemini/config/plugins/android-master
```

Expected output shows `[ok]` with `skills : 1 processed`. Antigravity picks up installed plugins automatically on the next turn, and you can toggle the plugin in the **Customizations** panel.

---

### Option 2: Install as a Standalone Skill (Other Agents / Skill-Only Setup)

If your agent loads standalone skills instead of Antigravity plugins:

1. Download the [standalone v1.8.0 ZIP](https://github.com/Prem736raj/android-master-skills/releases/download/v1.8.0/android-master-v1.8.0-standalone.zip), or clone the repository. The standalone archive already contains the complete installable `android-master/` folder.
2. Copy the **entire** extracted `android-master/` folder (or `skills/android-master/` from a repository clone), including `LICENSE.txt`, `NOTICE.md` and `assets/`, into your agent's skills directory:
   - Antigravity standalone skill: `~/.gemini/config/skills/android-master/`
   - Generic `.agents` skills directory: `~/.agents/skills/android-master/`

   The copied folder contains the same routing cases and app-evaluation assets as the full plugin. No parent repository files are required by its default helper commands. Confirm that `SKILL.md` sits directly inside the installed `android-master/` folder.

3. *(Optional, from a repository clone or full-plugin ZIP)* Copy `rules/android-engineering.md` into your agent's rules directory if your tool supports model-decision rules. The standalone ZIP contains the skill only; host-specific plugin routing is not bundled.

> **Important:** Avoid installing **both** the plugin (`~/.gemini/config/plugins/android-master`) and a duplicate standalone copy (`~/.gemini/config/skills/android-master`) at the same time, as duplicate `android-master` names collide.

---

### Option 3: Optional Dependencies & External Companion Tools

- **Python 3.10+**: Required for helper scripts (`android_audit.py`, `prepare_app_eval.py`, `export_skill_reach.py`, `assets/evals/check_receipt.py`). Uses the Python standard library only.
- **R8 protobuf analyzer dependency (optional)**: Only needed if you run `r8_report_guard.py` / `analyze.py` or the full test suite. Install inside an isolated virtual environment:
  ```bash
  python -m venv .venv
  # Activate .venv, then:
  pip install -r skills/android-master/scripts/requirements-r8.txt
  ```
  (`requirements-r8.txt` constrains `protobuf>=6.33.4,<7.0.0`.)
  The command above assumes the full repository root. In a standalone installation, use `<installed-skill>/scripts/requirements-r8.txt` instead. Standalone helper paths similarly start at `<installed-skill>/scripts/`; repository-level tests and packaging commands require the full repository.
- **Optional external Android tools (not bundled):**
  - [Android CLI (`android`)](https://developer.android.com/tools/agents/android-cli) / Antigravity `android-cli` plugin (project creation, SDKs, emulators, layout inspection, screenshots, Compose previews)
  - [Google Android Security Lints](https://github.com/google/android-security-lints) (`Apache-2.0`)
  - [Slack Compose Lints](https://github.com/slackhq/compose-lints) (`Apache-2.0`)
  - [Detekt](https://github.com/detekt/detekt) (`Apache-2.0`)
  - [Gitleaks](https://github.com/gitleaks/gitleaks) (`MIT`, e.g. with `--redact=100`)

Their absence does not block normal Android development with this skill.

**Which CLI does what?** `agy` installs and validates Antigravity plugins. The separate `android` CLI operates Android projects, SDKs, emulators and app inspection. Android Master supplies guidance and bounded Python helpers; it does not bundle either CLI, the Android SDK, a JDK or an emulator. An installed `android-cli` skill supplies instructions, so discover the actual executable with `android --help` before relying on it.

### Optional Agentic Companions (Development Checkout)

Android Master can coordinate skills already available in the host:

| Provider | Use it for |
| :--- | :--- |
| [Gravitas](https://github.com/udaysharmadev/Gravitas) | Scoped tasks, acceptance criteria and fresh validator evidence; Native enforcement depends on an active, supported host integration. Core supplies instructions only. |
| [Official Android skills](https://github.com/android/skills) | Focused CLI, adaptive/insets, navigation, testing, security and release workflows. |
| [Chris Banes' skills](https://github.com/chrisbanes/skills) | Compose component/state/focus and Kotlin API/Flow decisions. |
| [Skydoves' performance skills](https://github.com/skydoves/compose-performance-skills) | Diagnose an evidenced Compose performance problem. |
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Optional visual exploration using Compose guidance, translated into native theme tokens and semantics. |

Choose a companion for a concrete need; do not install or load every provider. Existing Superpowers or other project workflows can remain the process owner. A small edit stays direct, and a missing optional companion does not block ordinary Android work.

If you choose to install Gravitas Core separately, its upstream instructions use:

```text
npx skills add udaysharmadev/Gravitas --skill gravitas
```

Review the provider and the skills CLI's installation targets first. Core installation does not activate Native hooks. Use the upstream [installation guide](https://github.com/udaysharmadev/Gravitas/blob/main/docs/install.md) for host-specific setup; this repository does not modify host permissions or configuration. Official Android skills are managed separately through the installed Android CLI; inspect `android --help` and its skills commands before installing.

Example with an installed companion:

> Use android-master with the installed Gravitas workflow to add offline expense editing. Keep the existing UI and architecture, map acceptance criteria to real checks, and use an Android specialist only for a concrete gap. Report which runtime capabilities and checks actually ran.

---

## How to Use the Skills

### 1. Automatic Activation vs. Explicit Prompting

- **On-demand discovery (plugin enabled):** [`rules/android-engineering.md`](rules/android-engineering.md) describes when the agent should load `android-master` for Android apps, Jetpack Compose, Android-targeted KMP, or Android Gradle Plugin tasks.
- **Explicit:** Mention `Use android-master` in your prompt (helpful when working outside a standard Android workspace or when you want to ensure strict adherence to the workflow).

### 2. Example Prompts You Can Copy & Use

**Build a new feature / screen with real UI states:**
> Use android-master to build a personal expense tracker. Give it a calm, compact editorial design. Start with the transaction list and add flow, include empty/error/offline states, keep drafts across recreation, inspect light/dark screenshots and verify the changed behavior.

**Polish an existing Compose UI & fix accessibility / IME:**
> Use android-master to polish this Compose screen while preserving our branding. Fix hierarchy, excessive cards, theme tokens, IME overlap, TalkBack order and long text. Show the inspected result and report checks that actually ran.

**Diagnose a minified R8 release crash:**
> Use android-master to diagnose this minified-release crash. Inspect resolved versions and R8 evidence, reproduce the failure, fix its cause and verify the affected release path.

**Run an engineering & security audit:**
> Use android-master to audit this Android codebase using android-security-lints, Detekt, Compose lints, and `android_audit.py`.

**Implement a feature with vertical-slice TDD:**
> Use android-master to design and implement this Android feature using vertical-slice TDD and verified Gradle checks.

### 3. How the Skill Works (4-Step Loop)

1. **Ground the change:** Inspect project instructions, existing screen/theme patterns, relevant callers, version catalogs (`libs.versions.toml`), and resolved build configuration before inventing APIs or upgrading dependencies.
2. **Choose a coherent UI:** Load Reference `01` for UI work. Define hierarchy, primary action, visual direction, and populated/loading/empty/error states before writing code. Avoid repetitive card grids, decorative gradients, emoji controls, and wrapper bloat.
3. **Implement a working slice:** Use UDF and lifecycle-owned state at the simplest adequate scope (Reference `04`). Add layers, modules, or DI only for a concrete need, and verify changed behavior through meaningful seams (Reference `05`).
4. **Inspect and verify honestly:** Render or capture the affected UI, inspect light/dark, dynamic color, 200% font scale, RTL, cutouts, and IME behavior when relevant, and run proportional Gradle/lint/test checks. Never claim visual polish or passing behavior without observed output.

---

## What's Inside: Progressive Disclosure & Architecture

To avoid flooding the model's context window, `SKILL.md` stays compact and instructs the agent to load **only the reference file needed for the task**:

| Ref | File | Read When Working On |
| :--- | :--- | :--- |
| **Entry** | [`skills/android-master/SKILL.md`](skills/android-master/SKILL.md) | Always loaded when `android-master` activates (4-step loop + core constraints) |
| **Rule** | [`rules/android-engineering.md`](rules/android-engineering.md) | On-demand plugin rule: routing, untrusted data boundaries, secret hygiene, honest verification |
| **00** | [`00-project-setup-and-build-triage.md`](skills/android-master/references/00-project-setup-and-build-triage.md) | Version/compatibility triage, AGP/KMP/Gradle setup, debug network security config, `BuildConfig` vs secrets, fast build loop, `android` CLI |
| **01** | [`01-compose-design-and-polish.md`](skills/android-master/references/01-compose-design-and-polish.md) | Design-to-render review loop, visual craft, Material 3 / Expressive tokens, slot APIs, edge-to-edge/insets/IME, adaptive layouts, Nav3, predictive back, animations, custom drawing |
| **02** | [`02-android-security-and-privacy.md`](skills/android-master/references/02-android-security-and-privacy.md) | Cryptography, Keystore/DataStore, TLS/network hardening, IPC/intents/permissions/deep links, WebView, biometrics, release & supply chain |
| **03** | [`03-compose-performance-r8-anr.md`](skills/android-master/references/03-compose-performance-r8-anr.md) | Compose frame phases & state deferral, stability & strong skipping, `Modifier.Node`, lazy lists, R8 keep-radius analysis, ANRs, Baseline Profiles, production diagnostics |
| **04** | [`04-kotlin-architecture-and-footguns.md`](skills/android-master/references/04-kotlin-architecture-and-footguns.md) | Kotlin APIs & value classes, structured concurrency & Flow, pragmatic Android/KMP architecture, Room/SQLite migrations & Gradle traps |
| **05** | [`05-testing-debugging-and-verification.md`](skills/android-master/references/05-testing-debugging-and-verification.md) | Vertical-slice TDD, 4-tier fakes matrix, Compose v2 test APIs, accessibility & screenshot tests, root-cause tracing, 3-strike escalation, helper script contracts |
| **06** | [`06-specialized-android-systems.md`](skills/android-master/references/06-specialized-android-systems.md) | On-demand subsystems only: AGSL shaders (API 33+), JNI/NDK, Passkeys & Restore Credentials, WorkManager/FGS/Media3, Glance AppWidgets, Perfetto SQL, **16 KB page-size compatibility** |
| **07** *(preview)* | [`07-agentic-workflows-and-companions.md`](skills/android-master/references/07-agentic-workflows-and-companions.md) | Multi-step Android work, optional Gravitas/specialists, delegation ownership, integrated verification and recovery; skip for small self-contained edits |
| **08** *(preview)* | [`08-offline-sync-and-delivery.md`](skills/android-master/references/08-offline-sync-and-delivery.md) | Offline user contracts, durable intent, recoverable scheduling, retries, conflicts, account/version isolation and upgrade/recovery checks |

---

| **09** | [Firebase and APIs](skills/android-master/references/09-firebase-auth-and-api.md) | Sign-in, API sessions, Firestore authorization and recovery |
| **10** | [Play release](skills/android-master/references/10-play-release-readiness.md) | Signing, bundle tests, Data safety, tracks and staged updates |

## Bundled Helper Scripts

### Read-only project and guide helpers

Run from the source checkout with Python 3.10+. Replace the project path. For a standalone install, replace `skills/android-master` with the absolute path of the installed folder.

```text
python -I skills/android-master/scripts/android_doctor.py "/path/to/gradle-root"
python -I skills/android-master/scripts/read_section.py 01 --list
python -I skills/android-master/scripts/read_section.py 01 --section "Render, Inspect"
```

Add `--json` to the doctor for structured output. It reads literal declarations and checks for tool files. Confirm versions with the project's trusted wrapper. A section selector must match one heading. Neither helper requires an Android device or modifies the project.


Core helper scripts live in [`skills/android-master/scripts/`](skills/android-master/scripts/); the receipt smoke helper ships in [`assets/evals/`](skills/android-master/assets/evals/README.md). Helpers take explicit target inputs; write generated outputs to a fresh directory outside the plugin.

### 1. `android_audit.py` — Bounded Heuristic Pre-Screen
Performs deterministic, stdlib-only lexical/XML/Gradle/.properties pre-screening against [`audit_rules.json`](skills/android-master/scripts/audit_rules.json).

```bash
# Scan working-tree diff + untracked files strictly against HEAD
python skills/android-master/scripts/android_audit.py /path/to/android-repo --diff --strict-diff --fail-on-high --fail-unresolved --json

# Scan exact staged Git index blobs
python skills/android-master/scripts/android_audit.py /path/to/android-repo --staged --fail-on-high --fail-unresolved
```

- **Exit codes:** `0` (threshold not reached), `1` (findings reached `--fail-on-high` / `--fail-on-medium`), `2` (invalid CLI args, symlink/reparse root, git conflict/error, DTD/XML/properties parse error, unresolved Java Unicode escape, or incomplete coverage). **Never treat exit `2` as clean.**
- **Scope:** Heuristic pre-screen only — it is not a Kotlin/Java compiler, taint analyzer, or security certification gate. Pair it with Android Lint, `google/android-security-lints`, `slackhq/compose-lints`, Detekt, and Gitleaks.

### 2. `r8_report_guard.py` — Validated R8 Blast-Radius Wrapper
Validates `.pb` or `.json` R8 keep-radius reports against `keep_radius_pb2.py` and project file ownership before delegating to the byte-preserved upstream Apache-2.0 `analyze.py`.

```bash
python skills/android-master/scripts/r8_report_guard.py /path/to/report.pb --out-dir /tmp/r8-out --project-root /path/to/android-repo
```

- Requires `protobuf>=6.33.4,<7.0.0` (from [`requirements-r8.txt`](skills/android-master/scripts/requirements-r8.txt)).
- Rejects empty inputs, malformed counts, dangling IDs, and schema mismatches with `NO_DATA` and exit `2`.

### 3. `export_skill_reach.py` — Skill Reach Fixture Exporter
Converts [`skills/android-master/assets/routing-evals.json`](skills/android-master/assets/routing-evals.json) into JSONL query records compatible with [`google/skill-reach`](https://github.com/google/skill-reach).

```bash
python skills/android-master/scripts/export_skill_reach.py --output /tmp/queries.jsonl
```

### 4. `prepare_app_eval.py` & `assets/evals/check_receipt.py` — App-Building Evaluations
Prepares isolated, non-overwriting evaluation workspaces from three intentionally incomplete/broken Compose fixtures (`expense-screen`, `ime-accessibility`, `release-r8`) and runs an external minified-release smoke check via Android CLI + ADB.

See **[evals/README.md](evals/README.md)** for the full experiment protocol. *(Evaluation fixture code is excluded from normal skill loading and must not be copied as production guidance.)*

---

## Testing & Repository Structure

### Run the Plugin Test Suite

From the plugin root:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

*(Note: `test_manifest_integrity.py` and `test_review_regressions.py` import `google.protobuf` via `r8_report_guard.py`, so install `skills/android-master/scripts/requirements-r8.txt` first.)*

### Repository Layout

```text
android-master/
├── LICENSE                            # Apache License 2.0 (repository license)
├── APACHE-2.0-LICENSE.txt             # Apache License 2.0 (exact upstream bytes)
├── plugin.json                        # Antigravity plugin manifest (v1.10.0 candidate)
├── README.md                          # Documentation, installation & usage guide
├── CONTRIBUTING.md                    # Change, verification & release checklist
├── NOTICE.md                          # Attribution & raw SHA-256 verification ledger
├── UPSTREAM-SOURCES.md                # Pinned upstream Git SHAs & research records
├── assets/
│   └── logo.svg                       # Plugin icon
├── rules/
│   └── android-engineering.md         # On-demand routing & safety guardrails
├── skills/
│   └── android-master/
│       ├── SKILL.md                   # Core skill entrypoint
│       ├── LICENSE.txt / NOTICE.md    # Legal files retained by standalone installs
│       ├── assets/                    # Canonical evaluation fixtures and routing cases
│       ├── references/                # 11 on-demand guides, 00–10
│       └── scripts/                   # Diagnostics, section lookup, audit, R8 and evaluation helpers
├── examples/offline-notes/            # Compose, Room and a local delivery simulator
├── evals/                             # Study plan, historical results and compatibility entrypoint
├── scripts/                           # Structural validation and release packaging
├── .github/                           # CI, dependency updates and bug-report form
└── tests/                             # Manifest integrity, audit & regression tests
```

---

## Release History

### v1.10.0 candidate

See [the current changes](#whats-new-in-v1100). The [first release candidate](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.10.0-rc.1) packages the 1.10.0 manifest from commit 7c622a0. Both ZIPs passed integrity checks. No separate v1.9.0 release was published.

### v1.9.0 development notes

These v1.9.0 changes are included in the v1.10.0 candidate.

| Improvement | What the agent can do better |
| :--- | :--- |
| [Gravitas reliability methods](skills/android-master/references/07-agentic-workflows-and-companions.md#3-work-with-gravitas) | Track actual Android acceptance criteria, authorized scope, evidence freshness and recovery; adapt to installed Core/Native capabilities. The portable workflow also works without Gravitas. |
| [Gradle failure triage](skills/android-master/references/00-project-setup-and-build-triage.md) | Inspect recurring diagnostics before rebuilding, choose a narrow task, and distinguish a successful build from executed tests. |
| [Compose state and effects](skills/android-master/references/04-kotlin-architecture-and-footguns.md) | Choose the owner, lifetime, restart key and cleanup for each effect; preserve current callbacks without unnecessary restarts. |
| [Controlled performance comparisons](skills/android-master/references/03-compose-performance-r8-anr.md) | Compare matching workloads with balanced run order, complete run counts and variability before choosing a faster configuration. |
| [Review and evaluation discipline](skills/android-master/references/05-testing-debugging-and-verification.md) | Verify reviewer suggestions against the actual project and evaluate skill changes on held-out scenarios. |
| [On-device AI selection](skills/android-master/references/06-specialized-android-systems.md#choose-an-on-device-ai-path) | Choose generation, decisions, tool orchestration or custom-model inference and handle unsupported/download-failed devices. |
| [User comprehension and first-use UX](skills/android-master/references/01-compose-design-and-polish.md#6-comprehension-first-use-and-task-continuity) | Match success copy to actual outcomes, explain permissions in context, and keep tasks usable when motion or work is interrupted. |
| [Offline sync and delivery](skills/android-master/references/08-offline-sync-and-delivery.md) | Recover unsent edits, retry under the backend's identity contract, isolate account/revision races, and test upgrades containing pending work. |
| [Impact, test value and CI](skills/android-master/references/05-testing-debugging-and-verification.md#trace-impact-and-make-findings-reproducible) | Trace affected consumers, require concrete failure findings, protect real contracts and tie CI results to the candidate commit/job. |

Research includes **Gravitas, official Android skills, Chris Banes, Matt Pocock, Superpowers, Addy Osmani and Anthropic**. See the [pinned research and inclusion decisions](UPSTREAM-SOURCES.md#v190-candidate-research--2026-12-10). Useful methods are synthesized into Android-specific guidance; external runtimes and wrappers are not bundled or automatically installed. Popularity is a discovery signal, not proof of quality.

A broader second pass reviewed popular design and engineering packs including **ECC, Ponytail, Impeccable, UI UX Pro Max, Taste, gstack, OpenAI Skills, Awesome Copilot, Vercel, Graphify and Planning with Files**, plus the official Now in Android sample. The [research and user-feedback review](RESEARCH-REVIEW.md) records stars, source revisions, review limitations and exactly which ideas were included or excluded. New methods remain on demand; installing Android Master does not install those catalogs.

The [workflow evaluation scenarios](skills/android-master/assets/evals/workflow-cases.md) were evaluation inputs at this milestone. See the [v1.10 comparison](evals/results/v1.10-review.md) for later observations.

### v1.8.0 changes — 2026-12-03

- Self-contained standalone installation: legal files, routing cases and evaluation assets travel with the skill. Existing repository-level receipt commands retain a compatibility wrapper.
- Added copied-install/archive regressions, deterministic full-plugin and standalone ZIP packaging, and an SDK-free Windows/Linux Python CI matrix.
- Added intent-aware native UI critique, requirement-to-evidence mapping and section-level disclosure; corrected conditional-routing and optional-starter wording.
- Published historical fixture controls separately from an explicitly unrun paired model study.
- Verification: 38 Python tests passed on each of four Windows/Linux Python 3.10/3.14 [CI jobs](https://github.com/Prem736raj/android-master-skills/actions/runs/47006509669). Both published ZIPs were downloaded and verified against their build checksums. Android device controls remain historical; no new visual or model A/B result is claimed.

### v1.7.0 changes — 2026-12-02

- **[Release v1.7.0](https://github.com/Prem736raj/android-master-skills/releases/tag/v1.7.0)** · **[Download ZIP](https://github.com/Prem736raj/android-master-skills/archive/refs/tags/v1.7.0.zip)**
- Added three on-demand, runnable Compose evaluation fixtures (`expense-screen`, `ime-accessibility`, `release-r8`) with acceptance tests and separate compilation, behavior, visual review, and reference-loading evidence tracking.
- Added the non-overwriting `prepare_app_eval.py` workspace preparation helper and `evals/check_receipt.py` minified-release smoke helper.
- Added Android CLI (`android`) guidance, 16 KB page-size native release compatibility, and production R8 mapping/retrace and Android vitals provenance.
- Kept `android_audit.py` JSON output at schema `1.6.0` (unchanged contract).

### v1.6.0 changes — 2026-12-02

- Added the design-to-render review loop, complete screen-state guidance, adaptive/localization/accessibility checks, and leaner progressive-disclosure routing.
- Corrected Compose 1.13 SDK and Room3 configuration guidance, `AnimatedVisibility` overlay advice, and three upstream source commit pins.
- Fixed unmerged-diff coverage, Java Unicode preprocessing detection, staged binary reads, token confidence, R8 report validation, and Skill Reach routing export semantics, plus regression tests.

---

## Design Philosophy

The **simplicity guard** applies to product features and visual complexity just as much as to code: keep simple requests small, prefer standard Material/Compose components and clear hierarchy, and introduce extra abstractions, modules, or services only for a demonstrated need. Accessibility, error recovery, and lifecycle correctness still apply at every size.

---

## License & Provenance

- **License:** Apache License, Version 2.0 — see [LICENSE](LICENSE) and [APACHE-2.0-LICENSE.txt](APACHE-2.0-LICENSE.txt).
- **Copyright:** Copyright 2026 Prem raj (`Prem736raj`) for original plugin code and documentation; bundled upstream files retain their original Apache-2.0 licensing.
- **Attributions & SHA-256 checksums:** See [NOTICE.md](NOTICE.md).
- **Upstream Git commit pins & primary official docs:** See [UPSTREAM-SOURCES.md](UPSTREAM-SOURCES.md).
- **Trademarks:** Android and Jetpack Compose are trademarks of Google LLC. This is an independent community plugin and is not affiliated with, sponsored by, or endorsed by Google LLC.

## Maintainer checks and distributions

```text
python scripts/package_release.py --check
python scripts/package_release.py --output ../android-master-release
```

The output directory must be new and outside the plugin. Both ZIPs preserve source bytes and include SHA-256 sidecars; digests check integrity, not publisher identity. Run the test suite after final edits. CI tests Python 3.10/3.14 on Windows/Linux and validates copied/archived installs. Local Windows results do not establish unrun Linux jobs as passed.

See [CONTRIBUTING.md](CONTRIBUTING.md) for API-update, fixture and release checks; [evals/README.md](evals/README.md) for the study and observed controls. Structural tests, Android compilation, device behavior, inspected visuals and live-agent comparisons are separate evidence.
