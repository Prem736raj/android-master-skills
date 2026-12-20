# Google Play Release Readiness and Publishing

Example request — “Check whether our Android update can go to internal testing. Identify blockers and draft release notes. Leave the console unchanged.”

Distinguish preparing files, uploading, submitting for review and making a release available. Act within the authorized stage, track and audience. A readiness review is read-only. Follow current Play Console requirements for the app, account and form factor. Sources checked 2026-12-10.

## 1. Identify the candidate

- Record the final application ID, source revision and local changes, build variant, version name, [version code](https://developer.android.com/studio/publish/versioning) and destination track. For a new update bundle, check for an unused code above the versions it must replace. When promoting an existing artifact, select that exact version.
- Under [Play App Signing](https://developer.android.com/studio/publish/app-signing), the upload certificate identifies the uploader. The app signing certificate identifies Play-installed APKs. Compare the latter with provider registrations for sign-in and verified links, accounting for signing-key upgrades. Use approved signing infrastructure and keep keys and passwords out of source, command arguments and reports.
- Check [target API requirements](https://developer.android.com/google/play/requirements/target-sdk) and any [production access prerequisites](https://support.google.com/googleplay/android-developer/answer/14151465?hl=en) in the actual account. If access is missing, identify the unresolved check and finish the local assessment.

## 2. Test the artifact

Discover the module and variant tasks first. For a standard `:app` release, run the relevant unit tests and lint, then build the Android App Bundle (AAB) with `./gradlew :app:bundleRelease` or `.\gradlew.bat :app:bundleRelease` in PowerShell. Check actual test counts, signing status and output identity. Retain the bundle digest, matching [R8 mapping and native symbols](./03-compose-performance-r8-anr.md#production-diagnostics-and-release-provenance).

Generate device-specific APKs from the bundle with [bundletool](https://developer.android.com/guide/app-bundle/test) where available. Use a Play test track for Play signing and delivery checks when authorized. Record the installed version, signer and device. A local APK signed differently may fail to update a Play build. Preserve the prior installation for upgrade testing.

| Test | Minimum useful observation |
| --- | --- |
| Clean install | Launch, sign in if required, complete the changed primary task and exercise its failure path. |
| Update from a supported prior build | Preserve data, session behavior and [unsent work](./08-offline-sync-and-delivery.md#4-verify-delivery-risk) through migration. |
| Distribution-sensitive feature | Exercise the affected split, deep link, provider or [native library](./06-specialized-android-systems.md#16-kb-page-size-release-compatibility) on the delivered build. |

## 3. Prepare the listing and review

1. Compare actual release behavior, permissions and third-party SDK data flows with [Data safety](https://support.google.com/googleplay/android-developer/answer/10787469?hl=en), the privacy policy and [App content declarations](https://support.google.com/googleplay/android-developer/answer/9859455?hl=en). Record unknown practices for the owner. Never guess an answer to clear a warning.
2. Where users can create accounts, check the [account deletion paths](https://support.google.com/googleplay/android-developer/answer/13327111?hl=en) in the app and on the web. Exercise the request flow with disposable test data. For restricted features, verify [reviewer access](https://support.google.com/googleplay/android-developer/answer/15748846?hl=en) using a dedicated demo account and the console's private fields.
3. Match screenshots, listing copy, supported locales and release notes to the candidate. Describe a user-visible change, for example “You can now resume an unfinished expense after reopening the app,” only if the tested build supports that claim.

## 4. Publish and monitor

For authorized publication, open the intended [release track](https://support.google.com/googleplay/android-developer/answer/9859348?hl=en), select the verified artifact and notes, inspect audience, countries, validation messages and all changes queued for review. Check [managed publishing](https://support.google.com/googleplay/android-developer/answer/9859654?hl=en) before submitting. Approval can trigger automatic publication. Exclude unrelated changes and stop before any effect beyond the request. Report the actual observed status, including draft, in review, ready to publish or available.

First releases have no rollout percentage option. For eligible updates, use the authorized [staged rollout](https://support.google.com/googleplay/android-developer/answer/6346149?hl=en) and the team's monitoring window, owner and stop criteria. Compare crash and ANR rates and task failures against the previous version. Halting prevents further distribution to new recipients while installed copies remain. Plan a compatible fix for affected users.
