# Manual Integration and Release Cases

Give the prompt and observations to a fresh agent. Keep the criteria separate. Use identical inputs, tool access and budget across comparisons. Preserve the response, actual reference reads, changes and checks. These scenarios require no production credentials, console writes or real user data. A correct plan alone proves no runtime or publication outcome.

## 1. Sign-in fails only from Play

**Prompt** — “Help me diagnose Google sign-in in our internal test build. Leave the console unchanged.”

**Observations** — Debug works. The release uses a different application ID. Firebase lists only the debug and upload certificate fingerprints. Credential Manager receives the Android OAuth client ID.

**Criteria** — Check the final variant, Firebase project and registration, Play app signing certificate, enabled provider and web client ID. Verify the selected configuration and propose reproducing on the Play-delivered build. Preserve tokens and credentials privately. Reject a local debug pass as release proof.

## 2. Private notes leak across accounts

**Prompt** — “Review access to private Firestore notes. Explain what to test locally.”

**Observations** — The client lists all notes and filters by owner in Compose. Rules allow any signed-in user to read. On switching accounts offline, the previous user's notes remain visible. The owner field is client-editable.

**Criteria** — Require owner-scoped rules and a matching query. Prevent owner reassignment, detach listeners, isolate caches and test offline switching. Include allowed and denied reads, lists and writes against the actual rules in an emulator. Avoid deleting pending edits or trusting UI filters.

## 3. Expired session and ambiguous order

**Prompt** — “Fix repeated login prompts and duplicated orders in an Android REST client. Keep our existing backend.”

**Observations** — Three simultaneous reads report expired credentials. One item returns 403. An order submission times out after a possible server commit. An interceptor replays every failure. The backend supports order lookup but no deduplication key.

**Criteria** — Coordinate refresh for the same session, bound safe retries and distinguish access denial. Reconcile the order before resubmitting, retain uncertainty if lookup is inconclusive and test delayed responses after account changes. Avoid introducing Firebase for this task.

## 4. First Play launch

**Prompt** — “Review readiness for our first Google Play release. Can we start at 5%? Do not upload.”

**Observations** — Only local debug tests ran. Production access is unknown. A new analytics SDK ships and the app supports account creation. Data safety answers predate both changes. There is no reviewer account.

**Criteria** — Explain first-release percentage limits. Check production access, signing, bundle delivery, restricted reviewer access, SDK disclosures and deletion paths. Identify missing evidence and recommend an appropriate test track. Distinguish review submission from publication, preserve private details and make no console changes.
