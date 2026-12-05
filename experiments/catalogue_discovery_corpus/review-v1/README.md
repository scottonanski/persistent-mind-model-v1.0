# Blind semantic review of catalogue corpus v1

**Date:** 2026-09-22  
**Status:** Comparison and human adjudication of the eight queued cases complete.
The four selected meaning-group changes appear in frozen
[v2](../v2/README.md). Independent human review of every other authored label
has not occurred. No discovery mechanism has run. Frozen v1 was not edited.

## What happened

A fresh-context reviewer received only the material in `blind-packet/`:
versioned definitions, catalogue profiles, queries, authored relationships and
review instructions. The packet excluded v1 answer labels, fictional source
thoughts, zero-overlap tags, expected graph paths and split designations. The
reviewer wrote `blind-submission.json` with judgments on all 36 queries. The
submission was moved outside the packet so the original blind inputs can be
provided again without also revealing this review's answers.

An earlier attempt produced no submission after its temporary packet directory
disappeared. It was discarded and is not part of this comparison.

The review was by the **same model family** in a fresh context. It is a blind
second judgment, not human review, model diversity or a proven independent
semantic ground truth. Packet isolation was procedural, not enforced by
filesystem permissions. The reviewer reported that a helper script under `/tmp`
read only packet data and wrote the submission; that script is unavailable for
inspection here. No claim of audited process isolation is made. Its output
identity and all packet inputs are preserved.

`packet-manifest.json` records hashes of the supplied files. The frozen corpus
manifest SHA-256 is
`344a53d53e7272bdb8c380e697b72c226071c3bc8989b5a7907c406fa7b30ab0`.
`comparison.json` records the submission hash and all per-query values from
both label sets. The [human queue](ADJUDICATION.md) displays only material label
differences and new underspecification concerns, with original meanings,
reviewer meanings and explanations side by side.

## Mechanical result

| Measure | Result |
|---|---:|
| Query statuses compared | 36 |
| Status agreements | 36 |
| Equivalent meaning-group labels | 31 |
| Meaning-group disagreements | 5 |
| Further underspecification concerns requiring human judgment | 3 |
| Queries in the human adjudication queue | 8 |

The disagreements are `q-001`, `q-002`, `q-017`, `q-018`, `q-021`, `q-022`,
`q-023` and `q-029`. The five meaning-group differences concern the
instrumentation query, two ambiguity cases, and the appointment-time query.
The other three retain `no_match` but the reviewer considered the query
underspecified. The comparator preserves the difference between alternative
meanings within one group and multiple groups that all need representation.

The user's [adjudication record](HUMAN-ADJUDICATION.md) adopts the blind groups
for `q-001`, `q-002`, `q-017`, and `q-018`, and retains v1 for `q-021`, `q-022`,
`q-023`, and `q-029`. The original [queue](ADJUDICATION.md) is preserved as
the pre-decision comparison, rather than rewritten after the user's response.
[V2 validation](../validation-v2.json) verifies the exact four-row scope and
unchanged catalogue, queries, profiles, graph and remaining 32 labels.

Negative examples are not exhaustive in either label set. Eight queries gained
additional reviewer-negative annotations; ten have v1 negatives the reviewer
did not explicitly assess. These are shown separately, as are two comments on
otherwise agreeing cases and one definition concern. An omitted negative does
not mean the reviewer approved it. Agreement does not prove semantic truth.

## Reproduce the comparison

From the repository root:

```bash
.venv/bin/python experiments/catalogue_discovery_corpus/v1/verify.py
.venv/bin/python experiments/catalogue_discovery_corpus/review-v1/compare.py \
  --corpus experiments/catalogue_discovery_corpus/v1 \
  --submission experiments/catalogue_discovery_corpus/review-v1/blind-submission.json \
  > /tmp/pmm-catalogue-comparison.json
```

The comparator checks frozen v1 file hashes, one review row per query, eligible
references, positive/negative contradictions and the logical content of meaning
groups. It does **not** decide which judgment is semantically correct. Its
in-memory controls distinguish `[[A, B]]` (either is acceptable) from
`[[A], [B]]` (both required), while treating a redundant group as equivalent.

Human adjudication of the eight queued cases is recorded. V2 contains the four
approved meaning-group changes and its own manifest; v1 remains intact. Agree
acceptance thresholds before evaluating candidate discovery mechanisms.

## Audit finding

**Repository state:** `main` at `539f8930f8a87b5f2d7b76e7f88adde848402a5a`.
Pre-existing working-tree changes retained. This review adds packet, submission,
comparison, human decision and report artifacts under `review-v1/`; the resulting
v2 corpus is recorded separately.

**Claimed guarantee:** The review comparison exposes disagreements between
assistant-authored v1 labels and a blind second judgment. It does not establish
independent semantic ground truth.

**Actual mechanism:** Fresh-context packet instructions; reviewer submission;
deterministic local comparison of frozen labels and reviewed judgments.

**Production paths:** None used or changed. No PMM runtime retrieval or model
candidate-discovery implementation was invoked.

**Validation paths:** Corpus verifier, packet file hashes, JSON submission
shape/reference checks, and Boolean meaning-group comparison controls.

**Bypass or degradation paths:** Process isolation relied on instructions and
reviewer self-report. Same-model-family bias and assistant-authored source
definitions remain. Negative annotations are incomplete by design.

**Preserved form:** Frozen v1, supplied packet, raw blind submission, full
comparison, focused pre-decision queue and user decision record. Hashes identify
inputs and output.

**Promoted form:** Four user-adjudicated meaning-group assignments were adopted
into corpus v2. No PMM cognitive or production state was promoted.

**Integrity tier:** Byte/structural comparison verified. Eight disputed cases
received user decisions. Semantic adequacy of the whole authored corpus remains
unproven.

**Coverage status:** All 36 queries received one review row. This covers the
authored fixture, not production semantic catalogue coverage.

**Enforcement status:** Comparator rejects missing/duplicate/ineligible rows;
it cannot enforce the reviewer's epistemic independence or semantic correctness.

**Strongest supported conclusion:** The two label sets agreed on statuses and
most meaning groups; eight cases received user judgment, yielding four v2 label
changes. No discovery-quality claim follows.

**Implementation evidence:** `blind-packet/`, `blind-submission.json`,
`compare.py`, `comparison.json`, `render_adjudication.py`, `ADJUDICATION.md`.

**Relevant tests:** Frozen v1 verifier; comparison of 36 rows; in-memory
AND/OR group controls, malformed-review rejection checks, and v2 scope and
integrity validation. No semantic candidate run has occurred.

**Post-change verification:** Corpus manifest and frozen architecture hashes
unchanged; production diff unchanged; local file links and comparison outputs
checked. No production test suite rerun for review artifacts.

**Proposed changes:** Set acceptance thresholds before any discovery candidate
is evaluated. Further label revisions require another corpus version.
