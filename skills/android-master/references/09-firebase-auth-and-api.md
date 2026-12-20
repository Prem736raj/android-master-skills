# Firebase, Authentication and API Integration

Start with the failing boundary. For an existing HTTP API, go directly to section 3. Keep the project's client and identity provider unless the request calls for a change. Sources checked 2026-12-10.

## 1. Connect the right Android variant

Example request — “Google sign-in works locally but fails for Play testers. Find the mismatch without changing production.”

1. Match the installed variant's final application ID, including any flavor suffix, to the Firebase Android registration. Check the selected project and API host together. Trace the Google Services plugin's [variant-specific configuration](https://firebase.google.com/docs/projects/multiprojects) from `google-services.json` into generated resources. Never print the file or a user's tokens in diagnostics.
2. For [Google sign-in](https://firebase.google.com/docs/auth/android/google-signin), check the enabled provider, registered SHA-1 for the actual signer, updated OAuth configuration and **web/server client ID** used by the request. For Play installs, inspect the [Play app signing certificate](./10-play-release-readiness.md#1-identify-the-candidate). A local signing report alone cannot confirm that certificate.
3. Check [Firebase setup](https://firebase.google.com/docs/android/setup) against the resolved SDK and build tools. With the Firebase BoM, use the main `com.google.firebase:firebase-auth` module. [Separate KTX modules](https://firebase.google.com/docs/android/kotlin-migration) left the BoM at 34.0.0. Resolve AndroidX Credentials and Google ID separately. Compile the affected variant and retry through the original distribution channel.

## 2. Sign in and leave safely

Use [Credential Manager](https://developer.android.com/identity/sign-in/credential-manager-siwg-implementation) from a visible activity. Handle missing credentials with an explicit sign-in option. Let cancellation return to a usable screen without reopening the picker on recomposition. Exchange the Google ID token for a Firebase session via the Firebase Auth SDK. Show signed-in content only for the current session.

On sign-out, end the Firebase session, clear Credential Manager's credential state when used, detach account listeners and remove the previous account's visible data. [Firestore on Android](https://firebase.google.com/docs/firestore/manage-data/enable-offline) persists data by default. Test switching users offline with warm caches and late callbacks. Preserve [pending edits](./08-offline-sync-and-delivery.md#3-reconcile-conflicts-and-identity) under the correct identity.

## 3. Wire one API action

For example, `GET /v1/me/orders` might return the signed-in user's first page. Confirm the real method, base URL, authentication scheme, response schema, pagination cursor and error contract. Map one response through the existing repository into loading, populated, empty and recoverable error states. Check missing fields and cancellation with a fake transport. Delay a refresh response until after an account switch and prove it cannot replace the new session or replay the previous account's request.

For a Firebase-backed bearer API, send the **Firebase ID token** over HTTPS only to the trusted API. Have the server [verify the token](https://firebase.google.com/docs/auth/admin/verify-id-tokens), derive the user ID from verified claims and authorize each resource. Explicitly check [revocation](https://firebase.google.com/docs/auth/admin/manage-sessions) where required. Keep service-account credentials server-side. [Firebase API keys](https://firebase.google.com/docs/projects/api-keys) identify the project and [App Check](https://firebase.google.com/docs/app-check) attests the client. Neither grants user access.

| Observed response | Action and check |
| --- | --- |
| 401 due to token expiry | Coordinate one refresh for that session. Retry a safe request once. Reauthenticate on persistent rejection. |
| 403 for one order | Show access denied. Keep unrelated authorized data usable. |
| 429 or temporary outage | Respect [Retry-After](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) when supplied. Bound retries and preserve input. |
| Timeout after creating an order | Check whether the server committed. [Avoid replaying the write](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) without a deduplication or reconciliation contract. |

## 4. Check direct Firestore access

For private `users/{uid}/notes/{noteId}`, match the signed-in UID to the path, constrain [writable fields and types](https://firebase.google.com/docs/firestore/security/rules-fields) and test reads, lists, creates, updates and deletes separately. [Queries must satisfy rules](https://firebase.google.com/docs/firestore/security/rules-query) across all possible results. Server SDK paths need their own authorization.

Use an isolated [demo project](https://firebase.google.com/docs/emulator-suite/connect_auth) with matching emulator IDs and the actual [Firestore rules under test](https://firebase.google.com/docs/firestore/security/test-rules-emulator). Prove the owner succeeds and a signed-out client, another user and an unauthorized field change fail. Keep emulator endpoints out of release builds. Report provider, deployed rules and live API checks separately from local results.
