# Contributing

Keep Android Master focused on decisions that improve real Android work. A new rule should address a reproducible failure or a non-obvious platform requirement. Preserve the simplest adequate implementation for the user's scope.

## Local checks

Use Python 3.10+ and an isolated environment. Install `skills/android-master/scripts/requirements-r8.txt` for the full suite:

```text
python -m unittest discover -s tests -p "test_*.py" -v
python scripts/package_release.py --check
python scripts/package_release.py --output ../android-master-release
```

The output folder must be new and outside the source. Packaging emits full-plugin and standalone ZIPs with SHA-256 sidecars and a manifest. Tests actually extract/copy the standalone distribution, run its default exports and prepare every fixture from an unrelated working directory. GitHub CI adds Windows/Linux and Python 3.10/3.14 coverage after the workflow is pushed and run; local results are not a substitute for those jobs.

## Canonical resources

- Keep the entrypoint small; route to relevant headings in references 00–10. References 07 (agentic companions) and 08 (offline sync/delivery) are conditional; do not load them for unrelated small edits. Do not duplicate manuals or make every task load the whole set.
- Routing cases live in `skills/android-master/assets/routing-evals.json`.
- Original app fixtures, their protocol and receipt helper live in `skills/android-master/assets/evals/`. `evals/check_receipt.py` is only a compatibility wrapper. Stored fixture files are flat to avoid Windows path limits; `COMMON_FILES`/`CASE_FILES` in the preparation helper project them into normal Android source sets.
- Keep `skills/android-master/LICENSE.txt` byte-identical to the root upstream Apache license; retain standalone notices.
- Do not edit the three vendored R8 analyzer files. Tests and packaging check their exact hashes. Update upstream code only through an explicit provenance/license review.
- Audit schema 1.6.0 is independent of plugin version. Do not change it for documentation or packaging edits.

## Android guidance and fixture changes

Record the owning artifact, supported versions, SDK/AGP requirements, check date and primary documentation/source for version-gated guidance. Compile representative changed APIs with a compatible real Gradle project when changing executable examples. An official URL existing is not proof that every copied signature compiles. Do not upgrade a user's project solely to match an example.

When fixture source or build files change, run the relevant SDK/device checks from the [portable protocol](skills/android-master/assets/evals/README.md) and retain logs/configuration/artifact hashes. The SDK-free CI workflow does not claim these checks. Keep seed failures, tests and release minification meaningful; do not weaken them to manufacture a pass.

## Evaluation and public claims

Use the [paired study plan](evals/study-plan.json) to compare the same model/harness with and without the skill. Keep prompt, fixture, budget and environment controlled. Record failed and incomplete runs, repeated trials, reference-read traces, actual app checks and independent/blinded visual review where feasible. Never report a plan, prepared workspace, exported query file or unit-test pass as a live model result.

Published [fixture controls](evals/results/fixture-controls-2026-12-02.json) are historical build/device observations, not an A/B skill benchmark. New results should identify date, source/artifact hashes, tool versions, actual commands, limitations and redactions. Avoid committing personal/health data, credentials or private project traces. Preserve accepted brand exceptions rather than introducing universal aesthetic bans.

For bugs, include the smallest prompt/reproduction, expected versus actual behavior, versions, installation mode and redacted evidence. For guidance changes, explain the observed failure, why the advice changes a decision, how it was checked and what remains unverified.

## Release documentation checklist

The current `1.10.0` manifest identifies an **unreleased candidate**. Keep published v1.8.0 download links and historical results intact until v1.10.0 assets actually exist. Candidate packages must be described as local previews. Review the new [workflow cases](skills/android-master/assets/evals/workflow-cases.md) alongside routing and app cases; do not count a Markdown scenario as an executed evaluation.

- Update `plugin.json` for a new plugin release; keep the audit's independent schema version unchanged unless its contract changes.
- Update the README's **What's new**, release table, versioned download links, installation examples, repository layout label and **Release History** together. Describe user-visible changes and link to detailed evidence; do not turn planned work into a shipped feature.
- Record the actual test counts, CI run and any Android/device/visual checks that ran. Keep historical controls and unrun model studies labeled separately.
- Build both ZIPs from the exact release commit, verify their checksums and contents, and attach the ZIPs, SHA-256 sidecars and manifest to matching GitHub release notes. Test download links after publication.
- Preserve published tags and assets. Documentation corrections can land on `main`; if a downloadable package needs correction, publish a new version rather than silently replacing the old release.
