# Catalogue discovery corpus v2

**Status:** Frozen user-adjudicated revision of v1, not a measured discovery
result. The user selected four changes to meaning-group labels after a blind
comparison. All definitions and the other 32 label records remain assistant-
authored; they have not each received independent human semantic review. No real
PMM history was copied or annotated. No model or discovery mechanism has been
selected or evaluated.

The exact decisions and reasons are in the
[human adjudication record](../review-v1/HUMAN-ADJUDICATION.md). Frozen v1 and
its manifest remain unchanged. V2 changes `q-001`, `q-002`, `q-017`, and
`q-018` meaning groups only. Two zero-overlap checks on the now-unselected probe
meaning were removed from q-001/q-002 as dependent oracle metadata. The probe
source and relationship fixture remain intact. All 36 statuses, all other label
rows, and all catalogue/query/profile/graph inputs are unchanged.

The purpose is to evaluate discovery **given a supplied semantic catalogue**.
Constructing that catalogue from cognitive history remains a separate
annotation/coverage evaluation. This corpus cannot prove that PMM can construct
or maintain its own catalogue, or that its current live ledger has these meanings.

The [frozen PMM architecture](../../../docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md)
and [selection record](../../../docs/CATALOGUE-DISCOVERY-SELECTION.md) govern the
experiment. These fixtures select no production schema, relation policy or
deployment. Local and remote implementations face the same inputs and labels.

## Contents and exposure boundaries

| File | Role | Visible to candidate discovery? |
|---|---|---|
| `inputs/catalogue.json` | 52 authored definition versions across 48 opaque concept handles, including four revisions. | Only the definitions admitted by the query's profile. |
| `inputs/queries.json` | 36 natural queries, profile references, and declared referent inputs. | One query at a time; no oracle fields. |
| `inputs/profiles.json` | Small (16 versions), crowded (52 versions), and empty catalogues. | The selected profile, its watermark and membership. |
| `oracle/labels.json` | Expected meaning groups, known distractors, statuses, splits and zero-overlap assertions. | **No.** Scorer/reviewer only. |
| `oracle/graph.json` | 48 fictional source thoughts, bindings, four typed relationships and three graph controls. | **No** in this discovery-only track. |
| `manifest.json` | SHA-256 of each frozen artifact plus counts and authorship metadata. | Corpus identity may be recorded; no need to send the manifest to a model. |
| `verify.py` | Read-only structural and freeze verification. | Evaluation tooling only; not a discovery mechanism. |

Do not hand a candidate the repository directory, README, oracle, verifier or
labels. Construct its inputs from the admitted catalogue and current query only.
In particular, a small-profile run must not receive the entire catalogue and a
request to ignore the extra definitions. Referent fields are empty in the
unresolved-reference controls; do not add an upstream guessed referent.

Relationships belong to the shared authored semantic universe, but graph
expansion is assessed separately from catalogue discovery. The graph controls
have their own complete fixture view, independent of the small-profile
watermark. A future graph-aware discovery variant needs a separately versioned,
declared input track; it cannot quietly gain oracle access in this one.

## Meaning of the labels

`required_groups` is a list of obligations. At least one member of **each** group
must be exposed for full group coverage. Members within a group are acceptable
alternatives, not multiple mandatory selections. Examples:

- `[ [A, B] ]`: either concept can supply an appropriate meaning.
- `[ [A], [B] ]`: both meanings must remain available, including explicit
  ambiguity or questions about a change between definition versions.

The labels identify intended relevance for this authored universe; they are not
proof of semantic truth or an exhaustive ontology. A plausible unlisted meaning
requires semantic review, not an automatic declaration that the model is wrong.
Known distractors are explicit negative judgments, also subject to that review.

The evaluation statuses (`candidates`, `ambiguous`, `no_match`,
`unresolved_reference`, `incomplete_catalogue`) are **fixture labels**, not
adopted PMM runtime enums. Ambiguous inputs retain multiple meanings for later
interpretation; discovery must not pretend to have resolved them. A no-match
label concerns this finite catalogue only. Empty catalogue and unresolved
referent cases must not be reported as proof that no relevant memory exists.

## Coverage and limits

The corpus spans instrumentation, memory/commitments, collaboration, data
handling, workshop reasoning, plants, travel and music. It includes literal
word-disjoint query/definition/source pairs, lexical positive controls, the
zirconium/poster distractor, nearby meanings, older definitions, revisions,
ambiguity, multiple required meanings, no-match and unresolved-referent cases.

Queries q-001 and q-002 have the same wording and target meanings under small
and crowded profiles. Their candidate budgets must be identical when comparing
crowding. The four revisions preserve earlier meanings, so a latest-version-only
catalogue cannot satisfy all version-specific cases.

Age is represented by fictional sequence positions, not copied timestamps or
thousands of filler ledger events. The crowded profile adds individually
authored meanings rather than duplicated padding. Its 52 definitions test a
bounded increase in competing meanings, **not production-scale index capacity**
or the runtime's old-history cutoff. Larger-scale evaluation needs another
frozen, reviewed corpus or a separately declared scale study.

Nine query/definition/source pairs remain declared as literal word-disjoint.
Word disjointness uses Unicode case folding and runs of alphanumeric characters
(`[^\W_]+`), without stop-word removal, stemming, synonym expansion or subword
tokenization. It is verified only for declared pairs; it does not assert that
the strings have no shared model tokens or morphological similarity.

The graph fixture admits only forward, one-hop `requires` traversal. Its three
controls check the forward route, removal of the connecting edge and refusal to
infer the reverse. An additional unapproved association points to the poster
distractor and must not be traversed. This is a **fixture-only rule**, not a
selection of PMM's relation contract. Verifying these expected sets does not test
the production graph executor.

## Comparison procedure

Use the same version, profile, query and candidate budget for competing
implementations. Record model/configuration, representation inputs, catalogue
coverage, actual ordered candidate outputs, failure/ambiguity reporting, runtime
conditions and operational measurements. Keep deployment variables separate
from semantic conformance.

There are three calibration queries and 33 evaluation queries. Use calibration
only for initial configuration. Do not tune on the evaluation labels. The files
are physically inspectable; this is a procedural holdout, not a secret or an
independently administered benchmark. Freeze any implementation configuration
before evaluation. Repeated adaptation to evaluation outcomes requires a new
independently authored evaluation set, not relabeling this one until it passes.

Report at candidate budgets 1, 3, 5 and 10:

- Group coverage: fraction of required groups with at least one exposed member.
- Complete coverage: fraction of positive queries with every group exposed.
- Known-distractor exposure and positive/distractor rank when both are admitted.
- Version-specific, ambiguity and no-match results separately.
- Empty-catalogue and unresolved-reference behavior separately from relevance.
- Latency, resource use and any provider cost under the declared implementation
  profile, including catalogue preparation separately from per-query work.

No-match/empty/unresolved cases have no positive groups: their recall is **not
100% by vacuous truth**. Report their behavior separately. Multi-group cases at
a candidate budget smaller than the number of necessary meanings are
budget-infeasible and must be identified, not scored as unexpected failures.
Unknown/duplicate definition references and candidates outside the selected
profile are invalid outputs, not additional recall.

Metric definitions do not set a quality acceptance threshold. No winner or
benchmark pass/fail may be claimed until thresholds are agreed. The four
adjudicated labels do not make all 36 labels independently human-validated.
A complete-catalogue exposure control can test downstream input coverage, but
passing it is not discovery-quality evidence.

## Freeze and verification

Run from the repository root:

```bash
.venv/bin/python experiments/catalogue_discovery_corpus/v2/verify.py
```

The command reads fixture files only. It does not import PMM, open a ledger,
invoke a model, write outputs or regenerate the manifest. `--root` supports
checking an isolated copy. Capture outputs outside the version directory.

All files except `manifest.json` are covered by its hashes, including this
README and the verifier. Record the manifest's own SHA-256 alongside evaluation
results. Hashes detect change relative to that identity; they are not a signature
or a claim that file permissions prevent editing. Corrections require a new
corpus version and a documented reason; do not refresh v2 hashes after seeing a
candidate's performance. Further semantic review may require v3.

Passing verification establishes internal consistency and unchanged bytes only.
It does not establish correctness of semantic labels, production integration,
annotation capability, model performance or the frozen PMM guarantee.
