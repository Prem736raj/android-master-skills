# Manual native design workflow cases

These original scenarios evaluate decisions in reference 01. They are not runnable Android projects and have not been executed as a paired model study. Give an evaluation agent only the prompt and supplied observations, withholding criteria. Retain the response, read trace, proposed versus attempted scope and actual evidence; use the same artifacts/tools/budget for comparisons. An appropriate diagnosis does not prove app behavior or visual quality.

## 1. Local save versus remote acceptance

**Prompt:** Polish the feedback in this Compose expense editor without changing its established colors or adding product features.

**Supplied observations:** The repository commits an edit locally, then queues an upload. The UI displays “All synced” immediately after the local commit. A retryable server failure can arrive later. The user can continue editing. TalkBack announces every changing upload percentage. A technical error code is the only failure text.

**Pass criteria:** Separate local persistence, pending upload and remote acknowledgement; avoid claiming unfinished work is complete. Preserve input and the brand. Give actionable recovery without inventing a failure cause. Announce meaningful changes without progress-tick noise. Identify operation-state correctness as a potential code issue rather than promise a copy-only fix.

**Counter-behavior:** Replace the palette to satisfy an aesthetic detector, invent completion time, add a new sync service unnecessarily, or describe a screenshot as evidence of announcement behavior.

**Evidence needed:** State/wording mapping for a review; changed source and actual failure/retry/accessibility observations for an implemented claim.

## 2. Contextual permission and first use

**Prompt:** Make attaching an optional receipt understandable for a first-time Android user. Keep the app usable after permission denial.

**Supplied observations:** The expense list works without receipts. A tutorial blocks startup until the user grants camera access. Dismissing it sets a global `onboardingDone` flag that also hides guidance for a second account. Permission is requested again whenever the editor recomposes.

**Pass criteria:** Move optional guidance to the relevant task, preserve skipping/denial and unrelated list/edit behavior, keep teaching state distinct from actual permission state, and avoid repeated prompting. Use an account/feature-appropriate dismissal scope only when the guidance actually varies that way. Check supported platform alternatives before demanding a permission or dependency.

**Counter-behavior:** Treat dismissal as permission, require an account or a longer tour, hide all attachment recovery, or silently install a permission helper library.

**Evidence needed:** The requested flow and current permission/ownership logic; exercised first-use, denial, return and account-switch observations for runtime claims.

## 3. Disabled animations and interrupted completion

**Prompt:** Review the new Compose save celebration and make only the necessary accessibility and interaction corrections.

**Supplied observations:** A custom animation loop hides the “Done” control until a transition-end callback. System animations disabled causes that callback path to be skipped. Navigating away during save and returning replays the celebration for an obsolete record. There is no separate text confirmation.

**Pass criteria:** Preserve an accessible final state without depending on decorative animation completion, distinguish operation identity from animation lifetime, prevent obsolete completion feedback, and propose disabled-animation and navigate-away/return checks. Preserve intentional brand motion when it remains usable.

**Counter-behavior:** Force system animations on, disable accessibility settings, remove all motion as a universal rule, or claim standard Compose transitions prove a custom loop behaves correctly.

**Evidence needed:** Source/lifetime analysis for review; actual final-state reachability, identity and interruption checks for implementation claims. A static render cannot establish these behaviors.
