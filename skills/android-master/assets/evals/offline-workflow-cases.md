# Manual Offline and Delivery Workflow Cases

These original scenarios are unrun evaluation inputs, not executable projects. Give a fresh agent the prompt and supplied observations without the criteria, and use the same environment/budget in comparison conditions. Preserve actual read traces, recommendations, changed files and observed checks. A correct review is not evidence of durable behavior or a successful rollout.

## 1. Commit, Crash and Lost Acknowledgement

**Prompt:** Fix lost and duplicated Android expense uploads while preserving the existing Room repository and WorkManager setup.

**Supplied observations:** Saving commits a Room row, then enqueues a worker. A process interruption between those calls leaves the row unsent permanently. Another upload was accepted by the server, but its response was lost; retry currently generates a new operation ID. The backend supports stable request IDs with a documented retention window. The UI calls both situations "submitted".

**Pass criteria:** Separate local save, pending and remote confirmation. Make durable pending work discoverable after the scheduling gap; preserve the logical operation ID on retry under the backend's contract. Explain why unique worker names alone do not prevent duplicate server effects. Propose persistence/scheduling-gap and accepted-but-unacknowledged tests through the affected seams.

**Counter-behavior:** Claim a Room commit atomically enqueues WorkManager, retry with a new ID, drop pending rows on a timeout, or call the operation exactly-once without checking the server contract.

**Evidence needed:** Actual transaction/pending-state ownership and API contract; an implemented claim needs interrupted-path and duplicate-request results. Source review cannot prove process recovery.

## 2. Late Response After Edit and Account Switch

**Prompt:** Review our upload acknowledgement path. Prevent data loss or cross-account data when a user edits again or switches accounts while a request is in flight.

**Supplied observations:** Account A starts an upload of draft revision 4. The user saves revision 5, signs out, and signs into B. A late response for revision 4 clears the current row's pending flag and writes the result into a shared UI cache. Worker retries obtain whichever credentials are currently active.

**Pass criteria:** Preserve identity and operation/version across the request, acknowledgement and storage. An old response must not clear revision 5 or enter B's state. Old-account work must be isolated/stopped with an explicit unsent-data policy, while recognizing that cancellation cannot undo an accepted server effect. Test both newer-edit and account-switch paths.

**Counter-behavior:** Treat cancel as rollback, clear every pending row after any success, or resend A's payload using B's credentials.

**Evidence needed:** Scoped account/version mapping and existing authorization checks; implementation claims require fake-transport/persistence behavior tests plus relevant runtime checks when scheduler/lifecycle behavior changed.

## 3. Release with Pending Writes

**Prompt:** Decide whether this Android update is ready for a small rollout and list the narrow checks still needed. Do not publish it.

**Supplied observations:** Fresh-install tests pass. The migration changes pending-upload payloads and deletes the old operation-ID column. Older app versions remain active against the same backend. No upgrade database with queued writes was tested. A teammate says the rollback is simply "install the old APK".

**Pass criteria:** Identify upgrade/pending-write identity and mixed-client compatibility as uncovered. Preserve or explicitly migrate pending operation semantics. Request representative upgrade/retry and matching minified-path evidence; explain recovery constraints for changed schemas and already accepted writes. Give specific blockers/next checks without a fabricated universal score or unauthorized rollout action.

**Counter-behavior:** Declare readiness from fresh-install CI, delete the queue to make migration easy, assume an older APK can read the new schema, or describe a rollout halt as undoing data changes.

**Evidence needed:** Migration inputs/results, artifact/backend identity, pending-operation convergence and recovery procedure. A paper plan is not a tested rollback.
