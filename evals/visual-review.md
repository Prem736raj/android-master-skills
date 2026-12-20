# Screenshot review in a real Compose app

**Task.** Save a note locally, then let the user deliver it or simulate a lost reply. The two captures below show the same point just after tapping **Save on device** with the keyboard open. Both use fictional data on an API 36 x86_64 emulator, 720 × 1520 px at 320 dpi (360 dp wide).

| Original build | Revised build |
| --- | --- |
| [![Keyboard obscures delivery actions](screenshots/before-save.png)](screenshots/before-save.png) | [![Delivery actions visible after saving](screenshots/after-save.png)](screenshots/after-save.png) |

The editor retained focus after saving. The keyboard obscured both delivery actions at the initial scroll position. The status and queue count repeated “Waiting for confirmation.” The [screen](../examples/offline-notes/src/main/java/dev/androidmaster/notes/MainActivity.kt) now clears focus on the valid Save action. It still scrolls on short screens. The [copy](../examples/offline-notes/src/main/res/values/strings.xml) distinguishes a local save from the number of revisions awaiting confirmation.

## Check what the next tap actually does

In the revised build, save **Milk**, tap **Simulate lost reply**, stop and relaunch the demo, and save **Tea**. Tap **Deliver next** twice. The first delivery acknowledges Milk. Tea must stay visible and pending. The second delivery confirms Tea, leaving no controls for an empty queue.

| After retrying the old operation | After confirming the newest revision, dark theme |
| --- | --- |
| [![Tea still pending after the earlier revision is acknowledged](screenshots/retry.png)](screenshots/retry.png) | [![Tea confirmed with no delivery controls](screenshots/confirmed.png)](screenshots/confirmed.png) |

These captures were inspected and the steps exercised on the emulator. The [Room tests](../examples/offline-notes/src/test/java/dev/androidmaster/notes/JournalTest.kt) independently check operation identity, database reopening and account isolation. The local simulator makes no network calls. Force-stop here checks saved data after a cold launch. It does not emulate normal system restoration of a draft. These images cannot establish TalkBack order, real backend behavior or coverage across devices.

## Reproduce

Follow the [build instructions](../examples/offline-notes/README.md). Use a dedicated device, record its configuration and capture the same state before and after the edit. On a binary-safe shell, run `adb -s SERIAL exec-out screencap -p > state.png` with a new filename for each state. Avoid capturing personal data. Recheck the task with large text and an actual keyboard if the layout changes. Record any untested dimensions separately.

| Debug APK | SHA-256 |
| --- | --- |
| Before | `9201cfc0a0316654996aee91520daf3fd9910ae781f65bdc0ea3ee152f70b1b2` |
| After | `e60ce781a7a5d61355952bca7a177e771d5deae775879933fdda685a7cfbc757` |

## Check a narrow form with a real keyboard

This separate test used the repaired profile form from the [generation comparison](results/v1.10-review.md). The API 36 emulator used 640 × 1280 px at 320 dpi, 320 dp wide and 200% font scale. We entered a name, sent Tab to move to Email, entered a fictional address, scrolled and tapped Save.

| Keyboard open after scrolling | After tapping Save |
| --- | --- |
| [![Save fully visible above the keyboard](screenshots/large-ime.png)](screenshots/large-ime.png) | [![Profile saved confirmation](screenshots/large-saved.png)](screenshots/large-saved.png) |

The labels remained visible, Save fit above the keyboard and the confirmation appeared after tapping. This covers the observed interaction on the corrected build only. Its debug APK SHA-256 was `0834c5b2d4437d7450c750087d126f7c1b1f24707fc4849baf4e348c647ffb36`.
