# Evaluate Android Master

The self-contained [evaluation protocol and fixtures](../skills/android-master/assets/evals/README.md) ship inside the installable skill. Both full-plugin and standalone installs can prepare the same cases without a source checkout.

`check_receipt.py` here remains a compatibility entrypoint for existing repository-level commands. The canonical helper is `skills/android-master/assets/evals/check_receipt.py`.

For comparisons, use [study-plan.json](study-plan.json). [Published controls](results/fixture-controls-2026-12-02.json) retain historical compilation/device evidence and explicitly separate it from unrun live-agent and visual evaluations. An expected broken seed is a negative control, not a successful app.
