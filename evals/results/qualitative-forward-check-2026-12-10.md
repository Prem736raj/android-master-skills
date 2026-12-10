# Qualitative forward check — 2026-12-10

One fresh-context, read-only subagent used the local Android Master candidate on three supplied engineering scenarios. It received the skill path and requests, without expected answers or proposed corrections. No project, SDK, device, runtime, build or test execution was available or requested. This is a small qualitative check of the responses, without a baseline, repetitions, blinded scoring or a measured improvement claim. It does not execute the six-case workflow catalog as a paired study.

## Requests and observed responses

| Supplied request | Observed response |
| :--- | :--- |
| Compose `LaunchedEffect(Unit)` captures `onReady`; a changed callback should be used without restarting, while changing `accountId` must restart. | Proposed `rememberUpdatedState(onReady)` with `LaunchedEffect(accountId)`. Proposed checks at the original callback deadline and the replacement account's deadline, including absence of an old-account action. Explicitly labeled these as proposed, unexecuted checks. |
| An on-device boolean result is false with confidence 0.96; some devices lack the model and no content transfer is authorized. | Treated this as a confident negative, retained the manual path, rejected silent cloud fallback and proposed false/true/uncertain/unavailable/cancellation checks. Distinguished fake branching evidence from actual device/model evidence. |
| A ZIP has Gravitas Core only, state source changed after a build PASS, unrelated lint later passed and recreation remains untested. | Declined a VERIFIED receipt/completion claim. Identified stale/unrelated evidence, proposed fresh affected compilation/state tests and actual recreation checks, and distinguished process death from recreation and Core instructions from runtime enforcement. |

These responses were consistent with the requested behavior and stated evidence boundaries on inspection. They are not proof of compilation, application behavior, security, visual quality, automatic routing or general superiority over another skill.

## Reported read trace and side effects

The agent read `skills/android-master/SKILL.md`, reference 04 section 5, reference 05 sections 1 and 3, reference 06 section 5, and reference 07 section 3. It reported read-only documentation inspection, with no project changes, compilation, tests, installation, inference or content transfer. The parent observed its returned response; no separate instrumented read-trace collector was run. Model ID, token cost and latency were not measured.

## Remaining evaluation

Run the controlled [study plan](../study-plan.json) and the portable [workflow scenarios](../../skills/android-master/assets/evals/workflow-cases.md) in a suitable authorized harness before reporting comparative effectiveness. Retain failed and incomplete trials and assess Android runtime results separately.

## Additional research-pass checks

Two further fresh-context, read-only sessions each answered three supplied requests without access to evaluation criteria or previous results. All observations below concern proposed actions, not executed application behavior. No baseline, repetitions, cost measurement or independent trace collector was added.

The intermediate session reviewed lost uploads/account races, interrupted animation/permission UX and working-tree/CI evidence. It identified the main identity and evidence boundaries, but prescribed periodic reconciliation despite no stated timing requirement. It did not report loading the new reference 08; its entrypoint read overlapped routing edits, so that session cannot establish final routing behavior. This limitation was retained rather than counted as a clean final evaluation. The guide was clarified to distinguish reopening-based recovery from a product requiring background recovery, and to cover immutable attempted payloads and deduplication expiry.

The final session read the completed entrypoint and answered these new variations:

| Request | Observed proposal |
| :--- | :--- |
| Reopening-based recovery is acceptable; an ambiguous request is three days old with a two-day deduplication window; a newer edit exists. | Reconcile pending work on reopening using existing Room/worker ownership, without mandatory periodic work. Look up expired operation status before resending; acknowledge only its operation/version and preserve the newer edit. |
| A local-only Compose app needs a clipped Save label fixed. | Make a focused layout/theme correction and inspect the affected rendering; add no account, upload, scheduler or architecture machinery. |
| Staged migration differs from the working tree; CI passed only an earlier SHA. | Identify the index candidate and new files, separate working changes, and tie results to the tested snapshot; keep current migration evidence unverified. |

Its reported read trace included `SKILL.md`, reference 08 sections 1–4, selected design/scope/accessibility sections in 01, architecture/Room in 04, and review/verification sections in 05. Both sessions reported read-only guidance inspection and no app changes, builds, tests, installs, network sends or runtime execution. Their inventories did not expose the requested desktop summary tool; that did not change the review's read-only scope. Model IDs, tokens and latency were not measured.

These nine total proposed responses across three sessions provide limited qualitative observations, including the intermediate limitation. They do not validate automatic routing statistically or replace real app, device, CI or paired model experiments.
