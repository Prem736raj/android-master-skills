# Evaluate Android Master

The self-contained [evaluation protocol and fixtures](../skills/android-master/assets/evals/README.md) ship inside the installable skill. Both full-plugin and standalone installs can prepare the same cases without a source checkout.

`check_receipt.py` here remains a compatibility entrypoint for existing repository-level commands. The canonical helper is `skills/android-master/assets/evals/check_receipt.py`.

For comparisons, use [study-plan.json](study-plan.json). [Published controls](results/fixture-controls-2026-12-02.json) retain historical compilation/device evidence and explicitly separate it from unrun live-agent and visual evaluations. An expected broken seed is a negative control, not a successful app.

The v1.9.0 candidate adds portable [workflow scenarios](../skills/android-master/assets/evals/workflow-cases.md) for decision quality, restraint and recovery. They supplement the three runnable app fixtures; they are manual evaluation inputs and have not been executed as a model benchmark. Keep fresh-case/held-out outcomes, tool traces and unrun checks separate from SDK-free repository tests.

Additional manual catalogs cover [design/first-use UX](../skills/android-master/assets/evals/design-workflow-cases.md) and [offline/delivery](../skills/android-master/assets/evals/offline-workflow-cases.md). Commit-specific CI and working-snapshot review cases are in the workflow catalog. The broader [source and feedback review](../RESEARCH-REVIEW.md) explains selection; external reviews are not local evaluation results.

## v1.10

See the [trial report](results/v1.10-review.md), [visual review](visual-review.md), [runnable offline sample](../examples/offline-notes/README.md) and [manual Firebase and release scenarios](../skills/android-master/assets/evals/integration-release-cases.md). Keep the constrained generation comparison separate from the full end-to-end study.

To rescore the recorded reads from the repository root, run `python evals/score_routing.py evals/results/v1.10-assisted.json`. Supply the matching catalog with `--catalog` if its cases have changed. For another host, export a JSON array with one object per completed prompt, for example `{"id":"compose-ime-insets","reads":["SKILL.md","01"]}`. Use an empty array only for a recorded run with no reads. Missing traces are unknown. The scorer rejects incomplete catalogs and duplicate records. Exit 0 means the comparison ran, including any reported mismatches. It never invokes an agent.
