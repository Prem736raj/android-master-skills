# Offline Writes, Synchronization and Safe Delivery

> **Read selectively:** 1. Choose the user contract · 2. Make pending work recoverable · 3. Reconcile conflicts and identity · 4. Verify delivery risk. Use for offline edits, deferred uploads, account-bound synchronization or release changes touching persisted work. An online-only form or local-only app need not acquire a sync engine.

## 1. Choose the User Contract

Decide what success means for the affected operation before changing storage or scheduling. Follow one user action through its existing repository; keep [04's domain distinctions](./04-kotlin-architecture-and-footguns.md#preserve-domain-meaning-across-boundaries).

| Needed behavior | Suitable starting point |
| :--- | :--- |
| Browse previously fetched content without connectivity | Read persisted local data; refresh separately and retain useful content on refresh failure. |
| An action is valid only after remote acceptance | Online write with explicit failure/pending outcome; never imply acceptance merely because the tap was recorded. |
| User edits must survive disconnection and later upload | Persist the edit and its pending synchronization state before claiming local save. |
| Noncritical telemetry may be delayed or dropped | Use the product's bounded queue policy; do not promise durable user-record guarantees. |

Show meaningful local/pending/confirmed/failed states where they affect the user's next action. Distinguish stale cached content from an empty result. Preserve entered data and offer the relevant recovery action. A connectivity signal is permission to attempt a request, not proof that the service accepted it. [Android offline-first strategies](https://developer.android.com/topic/architecture/data-layer/offline-first).

## 2. Make Pending Work Recoverable

For critical deferred writes, define these invariants at the existing persistence/network boundary:

- **Durable intent:** commit the changed record and the information needed to retry together when they share a database. If recording pending work is separate, define recovery for a crash between the two writes. Do not put the only copy in a ViewModel, callback or in-memory event channel.
- **Recoverable scheduling:** a Room transaction and WorkManager enqueue are different operations. A process can die after the durable commit and before enqueue. Reconcile persisted pending work on an appropriate later entry point; scheduling must be safe to repeat. Define the required recovery timing: scanning on return may satisfy the product, while work that must resume before reopening needs an independently durable wake-up/reconciliation path. Do not add periodic work without that requirement or hold a database transaction open across a network call.
- **Stable operation identity:** retry the same logical operation with the same identifier and attempted payload under the server's documented contract. A timeout can mean the server committed and the response was lost. A new request ID on each retry defeats deduplication; changing the attempted payload under the old ID can violate the same contract. Track the server's retention window. After an ambiguous operation outlives deduplication, reconcile remote state/status or retain an explicit unresolved outcome before blindly resending. If the backend offers no such contract, expose that limitation instead of promising exactly-once delivery. [Request identification](https://google.aip.dev/155).
- **Separate scheduling from effects:** unique work can reduce duplicate workers; it does not make a remote write idempotent. Select KEEP/replace/chain semantics from the actual workload, preserve pending records until reconciled, and avoid an unbounded chain. Discover the resolved API before coding. [WorkManager management](https://developer.android.com/develop/background-work/background-tasks/persistent/how-to/manage-work).
- **Classify failure:** retry transient failures with supported backoff and constraints; authentication needs re-authentication, validation needs correction, and conflicts need reconciliation. Bound attempts according to the operation and show a recovery state when automatic progress stops. Preserve coroutine cancellation rather than converting it into an ordinary retry.

Use the existing database/scheduler where it already supplies these guarantees. An explicit pending field can be sufficient; add an outbox or separate queue only when operation history, ordering or recovery needs it.

## 3. Reconcile Conflicts and Identity

Do not let an old acknowledgement erase a newer local edit. Match the operation/version being acknowledged before clearing its pending state. For competing updates, use the backend's version/precondition contract when available; a failed precondition is a conflict to resolve, not the same write to retry indefinitely. Choose server-wins, client-wins, merge or user resolution from actual product requirements. Device wall clocks and a generic last-write-wins example are insufficient justification for discarding valuable edits. [Resource freshness](https://google.aip.dev/154).

Bind pending operations, cached rows, credentials and worker identity to the correct account/tenant. Recheck identity before sending and before applying a late response. On account switch/logout, stop or isolate the old account's work and decide what happens to its unsent edits. Cancelling a worker cannot undo a request the server already accepted; server authorization remains authoritative. Do not upload account A's rows with account B's credentials or display A's response in B's screen. Use [02's trust-boundary guidance](./02-android-security-and-privacy.md) for authentication and sensitive storage.

## 4. Verify Delivery Risk

Prove the changed guarantees through the actual persistence and transport seams; examples are review prompts, not executed results:

| Failure point | Required observation |
| :--- | :--- |
| Process ends after local commit, before scheduling | Edit remains; a later reconciliation schedules it without losing or duplicating the logical operation. |
| Remote commit succeeds but response is lost | Retry follows the same operation contract; remote effect and local acknowledgement converge. |
| New edit/account switch occurs while upload is in flight | Late response neither clears the newer edit nor crosses identity boundaries. |
| Reconnect, auth expiry, permanent validation failure | Correct retry/re-auth/correction state; user content stays recoverable. |
| Upgrade with pending records and older backend/client peers | Migration preserves pending identity/payload semantics; compatible peers can still reconcile or a documented recovery path applies. |

Before a release affecting these paths, test an upgrade from a representative installed database, exercise the relevant minified build and preserve artifact provenance. Check server compatibility, owner and recovery plan for the changed operation. Halting a rollout or disabling a feature does not reverse an already committed write or schema migration; do not assume installing an older APK is a viable data rollback. Report specific blockers and missing evidence instead of inventing a readiness percentage. Use [05's verification gate](./05-testing-debugging-and-verification.md#3-proportional-verification-gate) and [03's release provenance](./03-compose-performance-r8-anr.md#production-diagnostics-and-release-provenance). Publish or change rollout state only within existing release authorization.

For skill maintenance, use the [offline workflow cases](../assets/evals/offline-workflow-cases.md); these manual inputs do not replace app/device checks.

## Sources and Adaptation

Checked 2026-12-10. [Now in Android architecture](https://github.com/android/nowinandroid/blob/2982e63cb691ad49cd009aab43dc206fee6699c2/docs/ArchitectureLearningJourney.md), its [repository synchronization](https://github.com/android/nowinandroid/blob/2982e63cb691ad49cd009aab43dc206fee6699c2/core/data/src/main/kotlin/com/google/samples/apps/nowinandroid/core/data/repository/OfflineFirstNewsRepository.kt) and [worker](https://github.com/android/nowinandroid/blob/2982e63cb691ad49cd009aab43dc206fee6699c2/sync/work/src/main/kotlin/com/google/samples/apps/nowinandroid/sync/workers/SyncWorker.kt) inform local-read/repository ownership. That sample's news synchronization is not a complete implementation of arbitrary user-write conflict resolution.

[ECC production-audit](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/production-audit/SKILL.md) informs release-risk and retry review; [deployment-patterns](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/deployment-patterns/SKILL.md) contributes compatibility/recovery considerations. Web deployment commands, numerical readiness grades and mandatory architecture layers are not imported. This original guidance adds no scheduler, runtime, database or backend implementation.
