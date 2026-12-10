# Android Master notices

Copyright 2026 Prem raj (Prem736raj). Original plugin instructions, helper code and evaluation fixtures are distributed under Apache-2.0; see [LICENSE.txt](LICENSE.txt).

This standalone distribution includes unmodified Apache-2.0 R8 analyzer artifacts from [android/skills at 7f7b21730a605d112ca9f79b6e40105ce7b670ee](https://github.com/android/skills/tree/7f7b21730a605d112ca9f79b6e40105ce7b670ee/performance/r8-analyzer/scripts):

| Artifact | SHA-256 |
| :--- | :--- |
| `scripts/analyze.py` | `59b55ac94cc1509e244792edeef26111b048d130eb74b6eb4f14ad5f1f30473b` |
| `scripts/convert_pb_to_json.py` | `06397052c96d80cc0ffd7077faf197555c2e9c9363a7fff59ae84f28169998e2` |
| `scripts/keep_radius_pb2.py` | `37f0f038d7870c71b8d3cdd5b9b9361d79bde265e2754e3ffd511f53107a2e1a` |

The bundled license is byte-identical to upstream `LICENSE.txt`: SHA-256 `58d1e17ffe5109a7ae296caafcadfdbe6a7d176f0bc4ab01e12a689b0499d8bd`.

Other referenced tools and skills are not installed or vendored by this skill. Concepts are independently expressed; no GPL-3.0 implementation or verbatim GPL prose is bundled. The full source repository maintains additional provenance in [UPSTREAM-SOURCES.md](https://github.com/Prem736raj/android-master-skills/blob/main/UPSTREAM-SOURCES.md). License notices and source attribution do not certify an app or prove skill effectiveness.

Reference 07 adds original optional companion-integration guidance. Gravitas and the linked Android/Compose/design providers retain their own upstream licenses; none of their runtimes, hooks or skill implementations are bundled here.

The v1.9.0 candidate adds independently worded build, state/effects, benchmark, review, AI-selection and reliability guidance plus manual workflow evaluation cases. Pinned source revisions and inclusion decisions are recorded in the repository provenance manifest linked above. External skill authors retain their original licenses; no additional third-party code or skill text is included.

Further original adaptations cover UX comprehension/first use, offline synchronization, change impact, test value and CI evidence. The repository's [broader research review](https://github.com/Prem736raj/android-master-skills/blob/main/RESEARCH-REVIEW.md) records the additional pinned sources and external-feedback limits; none of their implementations or runtime machinery is included in this standalone skill.
