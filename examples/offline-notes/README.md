# Offline notes

Save a revision, simulate a lost reply, then retry without duplicating the operation. This standalone Compose app uses Room for both the journal and a **local delivery simulator**. It needs no account, network service, API key or background worker.

## Build and try it

Use JDK 21, Android SDK 36 and Gradle 9.3.1. Set `ANDROID_HOME` to the SDK directory. Run these commands **inside this directory** using that Gradle distribution or the absolute path to a trusted matching wrapper. No wrapper binary is bundled. The first build and Robolectric run need network access for dependencies.

```sh
gradle assembleDebug testDebugUnitTest
adb devices -l
adb -s SERIAL install -r build/outputs/apk/debug/OfflineNotes-debug.apk
```

Replace `SERIAL` with a dedicated emulator's serial. Open **Offline notes** from the launcher. Use fictional data.

1. Enter **Milk** and tap **Save on device**. Close and reopen the app. The latest revision should still show one pending confirmation.
2. Tap **Simulate lost reply**. The simulator accepts Milk, but the journal still lists it as pending.
3. Save **Tea**. There should be two pending confirmations. Tap **Deliver next** once. Tea stays visible and pending while the simulator recognizes the original Milk operation.
4. Tap **Deliver next** again. Tea should now show **Confirmed by simulator** and the delivery controls should disappear.

See [the screenshot walkthrough](../../evals/visual-review.md) for the keyboard and pending-state checks.

## What to check in the code

- [Journal.kt](src/main/java/dev/androidmaster/notes/Journal.kt) stores the edit and pending status in one row. The simulator commits separately. An acknowledgement matches the account, operation and revision before changing the row.
- [MainActivity.kt](src/main/java/dev/androidmaster/notes/MainActivity.kt) observes Room with lifecycle-aware collection. Only saved revisions survive process death. An unsaved draft stays in the ViewModel across recreation.
- [JournalTest.kt](src/test/java/dev/androidmaster/notes/JournalTest.kt) reopens a file-backed database, retries after a lost reply, switches accounts during delivery and checks stale acknowledgements. Inspect `build/reports/tests/testDebugUnitTest/index.html` after running.

The app uses one demo account, keeps all revisions and retries on request. The tests exercise additional accounts with simulated session changes. This example does not implement authentication, automatic background delivery, server retention limits, conflict resolution or retention policies. Reopening a database in a JVM test cannot establish device process-death behavior or remote delivery.
