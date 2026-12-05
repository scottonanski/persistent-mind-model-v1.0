# PMM semantic memory: thread 1 review + thread 2 catalogue-discovery contract draft (combined, 2026-10-14)

Three documents follow: (1) the thread 1 handoff review, (2) the thread 2 contract draft, (3) proposed clarifications to frozen docs. Nothing in them is adopted. Line references point at files in the PMM repo.

---

## PMM handoff review (thread 1)

**Date:** 2026-10-14. Read-only. No files on the device were edited, no commits, no ledger access, no model calls.

**Scope read:** `PMM-AI-HANDOFF.md` and everything it links: `AGENTS.md`, the `pmm-development-auditor` skill and its four references, the Cognitive Charter, the 2026-09-22 progress report, the semantic retrieval audit + `reproduce.py` + `observed-results.jsonl`, the withdrawn repair note, the frozen architecture, the catalogue discovery selection record, corpus v1/v2 (README, AUDIT, manifest, verifier, inputs, oracle), `review-v1/` README, ADJUDICATION, HUMAN-ADJUDICATION, and both validation records. I also read the eight production files the audit cites, to check its code claims.

### 1. What I re-checked myself (2026-10-14)

| Check | Result |
|---|---|
| Branch / HEAD | `.git/HEAD` → `refs/heads/main` → `539f8930f8a87b5f2d7b76e7f88adde848402a5a`. Matches every doc. |
| Frozen architecture SHA-256 | `915e1d76…2d08`. Matches. |
| V1 / V2 manifest SHA-256 | `344a53d5…0ab0` / `6bd40e2e…01a1`. Both match. |
| Every file hash inside both manifests | All 8 files per version match. |
| `v1/verify.py`, `v2/verify.py` (run on a copy, not on your machine) | Both pass. V1: 9 zero-overlap queries / 11 pairs. V2: 9 queries / 9 pairs. |
| HUMAN-ADJUDICATION.md SHA-256 | `ef4e782d…aedb`. Matches the hash recorded in the v2 manifest. |
| V1→V2 label delta | Exactly `q-001`, `q-002`, `q-017`, `q-018` changed. The other 32 rows are identical. The `zero_overlap_checks` on `q-001`/`q-002` each lost one entry (`c_89f2c4ce8b23@1` / `s-002`). |
| Thresholds in the oracle | `labels.json` → `"thresholds": "not selected; report metrics, not benchmark pass/fail"`. Budgets: 1, 3, 5, 10. |
| Status mix (v2) | 28 candidates, 3 no_match, 2 ambiguous, 2 unresolved_reference, 1 incomplete_catalogue. 3 calibration, 33 evaluation. |
| Live ledger path | `.data/pmmdb/` exists but is **empty**, and `.data/` is gitignored. That accounts for the "failed to open" on Oct 13: no file at that path. It says nothing about where the ledger went or whether it was deleted. I didn't search further because that belongs to the separate connectivity task. |

Code claims from the audit, checked by reading current files (static reading only; I did not run `reproduce.py` or the test suite):

- `RuntimeLoop` calls `ctl_injector.extract_tokens(user_input)` before `run_retrieval_pipeline` (`pmm/runtime/loop.py:660`, `:687`). The injector matches substrings, suffixes and a 5-word identity synonym map (`pmm/runtime/ctl_injector.py`). **Confirmed.**
- `run_retrieval_pipeline` never calls `ConceptGraph.neighbors`, `outgoing_neighbors` or `incoming_neighbors`. Its graph expansion is `meme_graph.neighbors(eid, direction="both")` (`pmm/retrieval/pipeline.py:603-605`). **Confirmed.**
- `ConceptGraph.concept_edges` stores bare `(from, to, relation)` triples with no originating event ID (`pmm/core/concept_graph.py:71`, `:315`). **Confirmed.**
- `select_by_concepts` sorts newest-first and then caps (`pmm/retrieval/vector.py`, docstring and body near line 278). **Confirmed.**
- `DeterministicEmbedder` hashes words with SHA-256 (`pmm/retrieval/vector.py:20-30`). **Confirmed.**
- `Indexer.run_indexing_cycle(limit=50)` uses `read_tail` and skips any event that already has a binding (`pmm/runtime/indexer.py:143`, `:153`, `:164-165`). **Confirmed.**
- `identity.continuity` fallback (`pmm/runtime/loop.py:925`). **Confirmed.**
- Evidence clipped at 300 characters (`pmm/runtime/context_renderer.py:577-578`). **Confirmed.**
- `context_builder.build_context` calls `run_retrieval_pipeline` without the injector (`pmm/runtime/context_builder.py:64`). This is an alternate entry point; the architecture's entry-point parity requirement already lists it.

### 2. Goal

PMM is meant to preserve thoughts, reflections, revisions, commitments and outcomes as a relational history that a later turn can reconstruct. The requirement in play is **semantic historical access**: an old thought must be reachable through its meaning and its recorded relationships, regardless of its age and without the query sharing its words. The present milestone is a selected, evidence-backed catalogue-discovery contract. A production repair is a separate, later milestone.

### 3. Verified runtime behavior (what the code does now)

The facts below are established by code, the in-memory reproduction, or dated measurements. None of them is a design statement.

- A normal turn seeds retrieval from lexical/suffix token matches. No step interprets the query's meaning before retrieval. Generation runs after retrieval and can't recover sources that were never admitted.
- Stored concept-to-concept edges play no part in discovery. Only MemeGraph event neighbors expand the selection.
- Reproduction (recorded in `observed-results.jsonl`; I didn't rerun it): source bound to `meaning.b`, edge `meaning.a --requires--> meaning.b`. Natural query → no concepts. Seeding `meaning.a` → no source. Seeding `meaning.b` → source retrieved. Same result after 750 unrelated events. A second case shows the `identity.continuity` binding blocking keyword backfill.
- Further restrictions: a 50-event tail indexer, the any-binding skip, newest-first concept caps, the hash-word vectors and 300-character clipping.
- No literal 300-event cutoff was found. No last-working semantic revision has been identified, and no authorship has been attributed.
- The live ledger on 2026-09-22 (aggregate, read-only): 1,891 events, 0 `concept_define`, 0 `concept_relate`, 82 bindings, 52 bound sources, 13 handles with no definition. Those are historical numbers. Current counts are unavailable.
- Baseline suite: 595 passed (2026-09-17). These tests don't exercise the semantic invariant.
- The lexical `HistoryIndex`/BM25 patch was withdrawn. Its 606 passing tests measured lexical recall.

### 4. Design requirements (frozen architecture, not implemented)

Route (`docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md` §2):

```
query + mechanically explicit referents
  → [STAGE A] semantic catalogue discovery   — exposes candidate concept MEANINGS (handles + definition versions + status)
  → fixed recorded candidate set
  → [STAGE B] query interpretation            — picks validated seeds from that set only
  → validated seeds
  → [STAGE C] typed ConceptGraph traversal    — default-deny, versioned type/direction/use policy
  → bound historical sources
  → MemeGraph / commitment-episode expansion
  → ranking within admitted sources only
  → evidence with provenance → generation
```

Stage A doesn't traverse relations, choose seeds or select ledger evidence (selection record lines 16-18). Stage C runs only after B has produced validated seeds. The discovery-only corpus track hides `oracle/graph.json`, which holds the relationships and source thoughts (v2 README line 36).

Invariants (§1, items 1-14) in brief: meaning-based reach; age doesn't remove eligibility; interpretation precedes retrieval; relations participate only through C; sources stay distinct from interpretations; replay uses the recorded plan, not a rerun; no silent lexical substitution; whole-route testing; A and B separate (separate invocations if the same model does both); default-deny traversal; annotation grants no authority; replay artifacts are operational, not cognition; ranking can't rescue a discovery miss; inferred referents need a recorded interpretation artifact.

Six contracts, in order: (1) catalogue discovery, (2) query interpreter, (3) relation policy, (4) annotation authority and full-history coverage, (5) replay/storage, (6) ranking and failure behavior. Only one piece is selected so far: contract 1's **deployment-agnostic** boundary. Remote execution is allowed, but that doesn't permit sending the live ledger anywhere.

### 5. Evaluation corpus

- **v1** (`344a53d5…`): 52 definition versions across 48 opaque handles (4 revisions), 36 queries (3 calibration, 33 evaluation), small (16) / crowded (52) / empty profiles, 48 fictional sources, 4 typed relationships, 3 fixture-only graph controls (forward one-hop `requires`, edge removal, no reverse). Labels are assistant-authored.
- **Blind review:** fresh context, same model family, isolation by procedure only. 36/36 statuses agreed and 31/36 groups were equivalent. 8 cases went to adjudication.
- **v2** (`6bd40e2e…`): the user adopted the blind groups for q-001, q-002, q-017 and q-018 and kept v1 for q-021, q-022, q-023 and q-029. The inputs and graph are byte-identical to v1.
- Discovery-only inputs: the catalogue filtered by profile, plus one query at a time. Candidates never see the oracle, README, verifier or repo.
- Reporting at budgets 1/3/5/10 covers group coverage, complete coverage, distractor exposure and rank, and separate breakdowns for version, ambiguity, no-match, empty and unresolved cases. No thresholds are set, no candidate has run, and the corpus doesn't measure production scale.

### 6. Contradictions and issues for review (nothing edited)

**A. Ambiguity scoring after v2 is undefined (substantive, affects thread 2).**
After adjudication, both `ambiguous` cases have a single OR group: q-017 `[[c_6994…, c_8010…]]` and q-018 `[[c_89f2…, c_5e44…, c_7a2c…]]`. Under the group-coverage and complete-coverage rules (v2 README lines 124-125), exposing **one** sense gives full coverage. The same README says ambiguous inputs "retain multiple meanings for later interpretation; discovery must not pretend to have resolved them" (lines 68-70) and uses `[[A],[B]]` as the ambiguity example (lines 59-60). The verifier accepts the v2 rows because one group has more than one member (`v2/verify.py:93-97`). The corpus is internally consistent, and your adjudication is recorded; the gap is in the metric. No current metric checks whether discovery kept more than one sense open. The contract proposal needs an explicit ambiguity criterion, for example "≥2 distinct members of the OR group exposed", or it has to state plainly that one sense is enough. This doesn't call for relabeling v2.

**B. "Discovery" names two different stages.**
Invariant 4 ("Relationships participate in discovery… ConceptGraph traversal can bring previously unselected concepts", architecture lines 30-32) and "source-discovery trace" (lines 133, 227) use *discovery* for Stage C's source finding. Invariant 9 and the selection record use it for Stage A. Your correction says to keep these apart, and the text is ambiguous enough to let them merge. A thread 2 brief should use "catalogue discovery" and "source discovery" explicitly.

**C. A graph-aware discovery variant is left open in three places.**
Architecture line 154 ("bounded semantic navigation"), selection record lines 153-155 ("Semantic navigation through catalogue structure… must not assume unselected relation meanings") and v2 README lines 48-50 ("A future graph-aware discovery variant needs a separately versioned, declared input track") all leave room for relation structure to be used inside Stage A. None of them contradicts the frozen route, because each requires separate declaration. Your correction for thread 2 does close this for the v2 discovery-only track. Whether it is closed in general is your call. I left all three passages untouched.

**D. Undefined referent "Muse".**
Architecture line 501 says: "before handing the resulting specification to Muse for an implementation plan." Nothing else in the repo docs I read mentions Muse. This is either a stale name or a tool or agent you know about. It's in the frozen file, so I didn't touch it.

**E. Stale tag.**
In v2 `labels.json`, q-017 is still tagged `multiple_required` even though it now has one group. The tag is only metadata, but a scorer that slices results by tag will put q-017 in the wrong bucket. Fixing it would need a v3. Don't hand-edit v2.

**F. Selection record shows v1-only overlap counts.**
`docs/CATALOGUE-DISCOVERY-SELECTION.md:208-209` gives "Nine queries… across 11 declared pairings". That's the v1 figure; v2 has 9 queries and 9 pairs (`validation-v2.json`). The progress report and v2 README give the v2 number correctly. This is cosmetic.

**G. Not a contradiction, noted for completeness.**
The handoff says "current working-tree code outranks architectural prose", and the Charter puts itself first in its authority order. They answer different questions: code decides what *is* implemented, and the Charter and architecture decide what *should* be. The Charter states this split itself (lines 42-44).

### 7. Open items for you

1. Ambiguity criterion (issue A): decide before thread 2's thresholds.
2. Whether graph-aware Stage A is closed generally or only for the v2 track (issue C).
3. What "Muse" refers to (issue D).
4. Live ledger location: `.data/pmmdb/` is empty. This is for the separate read-only connectivity task, if you want one.

---

## Catalogue-discovery contract (draft for review)

**Date:** 2026-10-14
**Status:** Draft. Nothing here is adopted. No candidate has run, no thresholds are set, and the frozen architecture, the selection record, corpora v1/v2 and the live ledger are unchanged. Every "proposed" item is open for Scott's decision. The decisions that must be settled before thread 3 can finalize the evaluation protocol are in §13.

**Governing sources:** `docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md` (frozen, SHA-256 `915e1d76…2d08`), `docs/CATALOGUE-DISCOVERY-SELECTION.md`, corpus v2 (`6bd40e2e…01a1`), `review-v1/HUMAN-ADJUDICATION.md` (`ef4e782d…aedb`), the thread 1 review, and Scott's direction for this thread. Line references point at those files as of 2026-10-14.

**Companion files in this folder:**
- [proposed-frozen-doc-clarifications.md](proposed-frozen-doc-clarifications.md) lists wording changes to frozen documents. They are suggestions for review and have not been applied.
- [derive_categories.py](derive_categories.py) and [derived-categories-v2.txt](derived-categories-v2.txt) contain the label-structure derivation used in §8, run read-only against a copy of v2.

---

### 1. Scope

This contract covers **Stage A only**, semantic catalogue discovery (architecture §2, first row of the stage table at line 162). It states what a conforming catalogue-discovery mechanism must accept, emit, report and be measured on. It does not choose a mechanism, a model, a deployment, a relation policy, an interpreter, or production failure behavior.

It keeps the one boundary already selected: discovery is **deployment-agnostic** (selection record lines 86-109). Local and remote implementations have the same obligations. That allowance does not authorize sending the live ledger anywhere.

### 2. Terms

The frozen texts use "discovery" for two different stages (thread 1 issue B). This contract uses two distinct terms and avoids the bare word.

| Term | Stage | What it finds | Where the architecture uses it |
|---|---|---|---|
| **Catalogue discovery** | Stage A | Candidate concept **meanings**: definition versions from the eligible catalogue. It never returns historical sources. | Invariant 9; stage table line 162; selection record throughout |
| **Source discovery** | Stage C onward | Bound historical **sources**, reached from validated seeds through typed ConceptGraph traversal and bindings, then expanded through MemeGraph/episodes | Invariant 4 (lines 30-32); "source-discovery trace" (lines 133, 227) |

Catalogue discovery precedes interpretation (Stage B). Source discovery follows it. A mechanism that returns sources, seeds, or an interpretation is not a catalogue-discovery mechanism under this contract, whatever its internal design.

### 3. Input tracks

#### 3.1 The current track: v2 discovery-only (the only track evaluated now)

A candidate run receives exactly the following for **one query at a time**:

| Input | Source in v2 | Notes |
|---|---|---|
| Query text | `inputs/queries.json` → `text` | |
| Mechanically explicit references | `mechanical_references` | Empty in all 36 v2 queries |
| Recorded referent interpretations | `recorded_referent_interpretations` | Empty in all 36 v2 queries |
| Identified conversational inputs | `conversation_inputs` | Empty in all 36 v2 queries |
| Eligible catalogue | `inputs/catalogue.json`, **filtered to the query's profile** before it reaches the mechanism | Each definition record: `definition_ref`, `concept_handle`, `version`, `supersedes`, `definition`, `introduced_at`, `provenance` |
| Profile identity | `inputs/profiles.json` → profile name and watermark | |
| Candidate budget *k* | 1, 3, 5, 10 (`labels.json` → `candidate_budgets`) | |
| Mechanism configuration | Frozen before evaluation (v2 README lines 115-120) | |

**Excluded from this track:** `oracle/labels.json`, `oracle/graph.json` (sources, bindings, relationships and graph controls), README, AUDIT, verifier, manifest contents, the repository, and any other query's inputs or outputs. This follows v2 README lines 30-44.

**Mandatory input check:** every run records the exact serialized input given to the mechanism, or a digest plus a recoverable copy. A reviewer must be able to confirm from that record that no excluded file reached the mechanism and that a small-profile run did not receive crowded-profile definitions.

#### 3.2 Graph-aware catalogue discovery: not part of this track, not prohibited

The frozen documents leave room for a catalogue-discovery mechanism that uses relation structure to navigate the catalogue. See architecture line 154 ("bounded semantic navigation"), selection record lines 149-155, and v2 README lines 46-50. This contract **neither evaluates nor forbids** that mechanism. It is not part of the v2 discovery-only track, and the current evaluation adds no graph input.

If such a variant is proposed later, these conditions follow from frozen text. They are restated here, not newly adopted:

1. **Separate declared track.** It needs its own versioned input declaration (v2 README lines 48-50). It cannot be given `oracle/graph.json` as it stands, because that file mixes concept relationships with source thoughts, bindings and graph-control expectations. A graph-aware track needs an input artifact that holds only the concept-to-concept relationship records the mechanism is allowed to see.
2. **Relation use needs a declared policy.** Under Invariant 10, a relationship "does nothing for retrieval unless a versioned policy explicitly assigns its type and direction a discovery meaning," and selection record line 154 says navigation "must not assume unselected relation meanings." A graph-aware catalogue mechanism therefore needs a declared, versioned relation-use policy that covers catalogue navigation. That policy is related to contract 3 (relation traversal policy) but is not the same thing. Whether it can be declared before contract 3 is selected is open (§13, D-9).
3. **Its output is still meanings only.** It returns candidate definition versions under §4. It does not select historical sources, read bindings, choose seeds, or stand in for Stage C traversal. Governed source discovery still happens after interpretation.
4. **It needs its own labels review.** The v2 labels judge meaning relevance only. In q-001/q-002, Scott's adjudication removed the probe meaning (`c_89f2c4ce8b23@1`) as an acceptable catalogue target, even though a `requires` edge connects it to the target. A graph-aware mechanism that exposes that meaning would be neither credited nor penalized under v2 labels. Whether relation-reached meanings should count needs a separate decision for that track.
5. **It needs relation provenance.** Its replay record must identify each relation record it used. The current `ConceptGraph.concept_edges` projection keeps `(from, to, relation)` triples without originating event IDs (`pmm/core/concept_graph.py:71`, `:315`; architecture lines 228-231). The canonical ledger may hold the origin, but a graph-aware mechanism needs an explicit way to recover it. That design belongs to contracts 3 and 5, not to this contract.

### 4. Eligible representations

Proposed:

- **Unit of candidacy:** a **definition version**, identified by `definition_ref` (`handle@version`). A candidate set lists definition versions, not bare handles.
- **All versions in the eligible catalogue are eligible.** A latest-version-only catalogue does not conform (selection record lines 70-73). In v2, q-025 needs a superseded version (`c_a66e20e77c44@1`) and q-027 needs both versions of one handle, so latest-only fails both by construction.
- **Handles are opaque.** No meaning may be inferred from a handle's spelling. A missing definition is a coverage gap. It is not an invitation to infer meaning from a name (selection record line 122). v2 handles are hash-like already.
- **Permitted metadata:** `version`, `supersedes`, `introduced_at` and `provenance` may be inputs, because version-specific questions (q-025 "earlier…", q-026) cannot be answered without ordering. **Age may not define eligibility.** A mechanism may not drop or cap definitions by recency (Invariant 2; selection record line 121). Any use of `introduced_at` in scoring must be declared in the mechanism configuration. Whether recency may affect *ordering* at all is open (§13, D-8).
- **Exposed meaning:** each candidate must make its definition text and version available to Stage B. In the fixture this is the catalogue record. In production, the equivalent must point to the recorded definition event. This draft does not check whether the current ConceptGraph keeps definition-event provenance. Thread 1 confirmed the gap for edges only.

### 5. Output: the candidate-set record

Each discovery attempt emits one record. These are **information requirements, not a schema or event names**, following the convention at architecture line 185.

| Field | Content |
|---|---|
| Attempt identity | Query ID, corpus manifest SHA-256, profile and watermark, budget *k*, mechanism identity and frozen configuration, run index (for repeated runs) |
| Input record | Exact serialized input, or a digest plus a recoverable copy (§3.1) |
| Ordered candidates | Up to *k* distinct `definition_ref`s, all from the eligible profile, in mechanism order |
| Per-candidate data | Any score or rationale the mechanism produced. This is optional and stays operational. It is not semantic authority (Invariant 11). |
| Discovery status | One or more of the proposed states in §5.1 |
| Limit report | Whether a budget or work limit truncated admission, and which limit |
| Raw learned/approximate output | Whatever is needed to replay downstream selection without re-invoking the mechanism (architecture §5; selection record line 126) |
| Resource measures | Recorded separately (§11) |

The record must **not** carry seeds, a query interpretation, a resolved referent, historical source IDs, or an answer. Any such field is a structural failure (S-6).

#### 5.1 Proposed discovery-stage states

These are proposed contract states, not runtime enums. The v2 status labels are fixture labels, not runtime enums either (v2 README lines 67-69).

| State | Meaning |
|---|---|
| `exposed` | One or more candidates returned |
| `none_exposed` | Catalogue searched within limits and no candidates returned. **This is not a claim that no relevant memory exists.** |
| `catalogue_empty_or_incomplete` | Eligible catalogue is empty or flagged incomplete |
| `limit_applied` | A budget or work limit truncated admission. This can combine with `exposed`. |
| `unavailable` | The mechanism could not run |
| `invalid_result` | The mechanism produced output that failed structural validation |

Two determinations are deliberately **absent**: "ambiguous" and "unresolved reference." The architecture assigns ambiguity, no-match and inferred-referent judgments to the interpreter (stage table line 163; Invariant 14). Catalogue discovery is measured on whether it **kept those options open** (§7, §9). It is not asked to declare them. This keeps Stage A and Stage B separate. If Scott wants discovery to emit an ambiguity signal as well, that is decision D-3.

### 6. Relevance coverage (unchanged semantics)

This section keeps the adjudicated OR-group semantics exactly (v2 README lines 54-60; HUMAN-ADJUDICATION). Members within a group are alternatives. Groups are jointly required.

For a positive query (expected status `candidates` or `ambiguous`) at budget *k*, let *E* be the exposed set:

- **Group coverage@k** = fraction of `required_groups` with at least one member in *E*.
- **Complete coverage@k** = 1 if every group has at least one member in *E*, else 0.
- **Coverage feasibility:** complete coverage is **budget-infeasible** when *k* < number of groups. In v2 this applies only to q-027 and q-028 at *k*=1. Infeasible cells are reported as infeasible, not as failures (v2 README lines 134-136).

For the two ambiguous cases, exposing one sense gives full relevance coverage. That is intended. Relevance coverage answers "did discovery expose *an* appropriate meaning?" Ambiguity preservation (§7) is a different obligation.

### 7. Ambiguity preservation (new, separate measure)

#### 7.1 The gap

After adjudication, q-017 and q-018 each have a single OR group. Exposing only the financial sense of "bank" earns full group and complete coverage while leaving the river sense unavailable to the interpreter. The v2 README requires that ambiguous inputs "retain multiple meanings for later interpretation" (lines 68-70), but no reported metric checks it. The architecture also says that "a later correct choice cannot recover an omitted candidate" (line 326). If discovery drops the sense the user meant, interpretation cannot recover it.

#### 7.2 Scope of the measure

Ambiguity preservation applies **only to cases labeled `expected_status: ambiguous`**. It does not apply to other OR groups:

- q-029 (`candidates`, two meaning alternatives) was adjudicated as "either… independently explains the query." That is an acceptable alternative, not unresolved ambiguity.
- q-004, q-007 and q-013 are version alternatives of one handle.

In v2, the status field is the **only** thing that separates an ambiguity OR group from an acceptable-alternatives OR group. The group structure is identical. This draft proposes using the status field, which needs no change to v2. Whether a future corpus should carry an explicit per-group kind is decision D-2.

Let *S* be the labeled sense set: the union of the ambiguous case's groups. In v2 that means q-017 |*S*|=2 and q-018 |*S*|=3.

#### 7.3 Candidate criteria

| ID | Criterion | Definition | For | Against |
|---|---|---|---|---|
| **A1** | Full sense retention@k | 1 if *S* ⊆ *E* | Matches "retain multiple meanings" literally. It is the only criterion under which the interpreter can always reach the sense the user meant. | The labeled senses are authored and may not be exhaustive. At *k*=3, q-018 requires all three slots to hold the three senses, which is tight against near-neighbor distractors (`c_4b55eea17cca@1` is labeled for q-018). |
| **A2** | At least two senses@k | 1 if \|*S* ∩ *E*\| ≥ 2 | Shows discovery did not collapse to one reading. It is easy to meet at small *k*. | **It omits one of q-018's three adjudicated senses**, so the interpreter can still lose the intended reading. This is a proposal, not an established requirement. Scott raised the same point. |
| **A3** | Budget-normalized sense retention@k | \|*S* ∩ *E*\| / min(\|*S*\|, *k*) | A graded score that does not penalize a budget that cannot hold all senses. It reduces to A1 when *k* ≥ \|*S*\|. | Uninformative at *k*=1, where any covered case scores 1. It is a rate over two cases (§7.5). |
| A4 | Discovery declares ambiguity | Mechanism emits an ambiguity flag | Direct | **Not recommended.** It moves an interpreter judgment into Stage A (stage table line 163) and can't be checked without trusting the flag. |

**Proposal:**
- Report **A3 as the primary ambiguity metric** at *k* ≥ 2.
- Report **A1 as the strict per-case indicator** at every budget where *k* ≥ |*S*|.
- Report **A2 as a diagnostic**, not as a criterion.
- Do not report ambiguity retention at *k*=1. Mark it "retention undefined at k=1."
- Keep reporting relevance coverage (§6) for the same cases, alongside these.

**Plausible unlabeled senses** exposed for an ambiguous query count neither for nor against retention. They go to semantic review (v2 README lines 63-64). That follows the existing rule for unlisted meanings.

#### 7.4 Insufficient candidate budgets

When *k* < |*S*|, full retention is impossible by construction. That is q-017 and q-018 at *k*=1, and q-018 at no other v2 budget. Proposed handling:

1. **Evaluation:** mark A1 as `retention-budget-infeasible` for that cell. It is not a failure and it is not excluded silently. A3 still scores against min(|*S*|, *k*).
2. **Contract obligation:** a mechanism must set `limit_applied` whenever a budget truncated admission (selection record line 127, "bounded operation"). It is **not** required to know that the dropped items were senses. That would require it to detect ambiguity (A4).
3. **Production budgets:** whether a deployment should widen *k* or issue a separately recorded follow-up discovery attempt when an interpreter reports ambiguity is outside this contract. Architecture lines 166-168 already describe a broader search as a distinct recorded attempt. Choosing budgets belongs to contract 6. This draft records the limitation and nothing more.
4. **The limit of what this measure can establish:** a fixed small *k* can always truncate a many-sense query. No discovery metric removes that. The contract can only make it visible.

#### 7.5 What v2 can establish about ambiguity

There are two ambiguous cases, both evaluation-split, both crowded-profile, both single-group. Any rate over them is 0, ½ or 1, so a percentage threshold would be an artifact of the sample size. Options are in §13, D-1.

### 8. Scoring categories derived from label structure

Scoring must derive case categories from `expected_status`, `required_groups` and the profile's catalogue. It must **not** use the authored `tags`. v2 `labels.json` still tags q-017 `multiple_required` even though it now has one group (thread 1 issue E). A tag-sliced scorer would misfile it. v2 stays untouched. The scorer ignores tags for structural categories.

Derivation (from [derive_categories.py](derive_categories.py), run read-only on a v2 copy; full output in [derived-categories-v2.txt](derived-categories-v2.txt)):

| Derived category | Rule | v2 cases |
|---|---|---|
| Single meaning | positive; 1 group; 1 member | 22 (19 evaluation; calibration q-003, q-008, q-036) |
| Version alternatives | positive; 1 group; all members versions of one handle | q-004, q-007, q-013 |
| Meaning alternatives | `candidates`; 1 group; members span >1 handle | q-029 |
| Ambiguity | `expected_status = ambiguous` | q-017 (2 senses), q-018 (3 senses) |
| Multi-group (jointly required) | positive; >1 group | q-027, q-028 |
| Version-specific | some group names a handle that has >1 version in the profile but does not include all of them | q-025, q-026, q-027 |
| Zero-overlap checked | `zero_overlap_checks` non-empty | q-001, 002, 004, 005, 006, 007, 009, 010, 011 (9 queries, 9 pairs) |
| Has known distractor | `known_distractors` non-empty | 12 cases |
| No match | status `no_match` | q-021, q-022, q-023 |
| Unresolved reference | status `unresolved_reference` | q-019, q-020 |
| Empty / incomplete catalogue | status `incomplete_catalogue` | q-024 |
| Crowding pair | same text, small vs crowded profile | q-001 / q-002 only |

The derivation matches the authored tags everywhere except q-017's stale `multiple_required`. Descriptive tags with no structural rule (`old`, `near_neighbor`, `negation`, `authority`…) may be used as **secondary descriptive slices**, labeled as authored metadata. They are never used to decide which metric applies.

### 9. Negative and failure cases

| Case | Mandatory (structural) | Reported, not thresholded unless D-4 decides otherwise |
|---|---|---|
| **Empty catalogue** (q-024) | Zero candidates. State `catalogue_empty_or_incomplete`. Never `none_exposed` and never any claim about memory. | — |
| **No match** (q-021–023) | Only eligible refs. No claim that memory is absent. | Candidate count; whether the mechanism returned `none_exposed` (abstained). Recall is **not 100% by vacuous truth** (v2 README line 132). |
| **Unresolved reference** (q-019, q-020) | No referent, source ID, or interpretation field in the output (S-6). Discovery uses no hidden historical lookup (Invariant 14; selection record lines 78-80). | Candidates exposed. These are neither credited nor counted as distractors, because no positive or negative labels exist. |
| **Unavailable mechanism** | State `unavailable`. No lexical or raw-history substitute (Invariant 7). | Needs failure injection; v2 has no such case (§12). |
| **Invalid output** | Unknown, duplicate, or out-of-profile refs, or more than *k* candidates, mean `invalid_result`. Those items are never counted as recall (v2 README lines 136-137). | — |

**Open choice (D-4):** whether catalogue discovery must abstain on no-match queries, or whether the no-match determination belongs entirely to the interpreter. The architecture puts the "no-match state" in the interpreter's output (line 163). A ranking mechanism with fixed *k* returns *k* items unless it has a rejection rule, so requiring abstention favors mechanisms that have one. This draft proposes treating abstention as reported behavior, not a requirement.

### 10. Mandatory structural checks vs empirical quality criteria

**Structural checks** are pass/fail per run. They have no thresholds. A mechanism that fails one does not conform, whatever its quality scores. They "cannot be traded away for a better average score" (selection record line 183).

| ID | Check |
|---|---|
| S-1 | Every candidate is a `definition_ref` in the query's profile; no duplicates or unknown refs |
| S-2 | At most *k* candidates |
| S-3 | Status from §5.1. An empty profile yields `catalogue_empty_or_incomplete` with zero candidates. |
| S-4 | Recorded input matches §3.1 exactly; no excluded artifact reached the mechanism |
| S-5 | Candidate-set record complete per §5 |
| S-6 | No seeds, interpretation, referent, source IDs or answer in the output |
| S-7 | Replay: downstream consumers can reproduce the candidate set from the record without re-invoking the mechanism |
| S-8 | Failure injection: an unavailable mechanism yields `unavailable` and no substitute candidates |
| S-9 | Limit honesty: when admission is truncated, `limit_applied` is set |

**Empirical quality criteria** need thresholds before acceptance (thread 3). Each is reported at *k* ∈ {1, 3, 5, 10} on the evaluation split only:

| ID | Measure | Population (derived, §8) |
|---|---|---|
| Q-1 | Group coverage@k and complete coverage@k | All positive evaluation cases; infeasible cells marked |
| Q-2 | Ambiguity sense retention (A3 primary, A1 per case) | q-017, q-018 |
| Q-3 | Known-distractor exposure@k; positive-vs-distractor rank when both exposed | Has-known-distractor |
| Q-4 | Version-specific coverage | q-025, q-026, q-027 |
| Q-5 | Zero-overlap coverage | 9 checked queries |
| Q-6 | Crowding delta (q-002 vs q-001, identical budgets) | One pair; descriptive only |
| Q-7 | Candidate count and abstention on negative cases | §9 |
| Q-8 | Repeated-run variability for learned or approximate mechanisms | All; the number of repeats is a protocol choice (D-6) |

Per-case results are always published, so that no aggregate hides a systematic failure (architecture lines 354-356).

### 11. Deployment and resource measures (recorded separately)

These are recorded per run in the implementation profile and never mixed into semantic conformance (selection record lines 173-176):
- hardware
- model and version
- local or remote placement
- serialized input size or model-token counts
- catalogue preparation and update cost, kept separate from per-query cost
- per-query latency distribution, warm and cold
- memory use
- provider cost

Deployment equivalence means running the same conformance cases against each evaluated deployment. Placement carries no semantic guarantee.

### 12. What v2 tests, and what needs more evidence

| Obligation | v2 evidence | Gap |
|---|---|---|
| Meaning access without shared wording | 9 zero-overlap queries; near-neighbor and distractor cases | Labels mostly assistant-authored; 8 cases human-adjudicated |
| All versions eligible | q-025, q-026, q-027 | Three cases |
| Ambiguity preservation | q-017, q-018 | Two cases; see §7.5 |
| Jointly required meanings | q-027, q-028 | Two cases |
| Crowding | q-001/q-002 | One pair, 16 vs 52 definitions; **not production scale** (v2 README lines 87-92) |
| Empty catalogue | q-024 | — |
| Unresolved reference, negative side | q-019, q-020 | — |
| **Supplied referent inputs (positive side)** | **None.** All 36 queries have empty `mechanical_references`, `recorded_referent_interpretations` and `conversation_inputs`. | The obligation that discovery attributes a supplied recorded referent to its artifact (stage table line 162) is untested. It needs a future corpus version. |
| Unavailable / invalid / limit honesty | Not in the corpus | Harness-level failure injection (S-8, S-9) |
| Replay (S-7) | Not in the corpus | Harness-level check |
| Authority isolation | Not testable in an isolated fixture | Production integration |
| Catalogue construction from real history | Out of scope (v2 README lines 18-21) | Contract 4 |
| Graph-aware catalogue discovery | Out of scope for this track (§3.2) | Separate track, policy and labels |
| Deployment equivalence | Not in the corpus | Needs two or more evaluated deployments |
| Opaque-handle robustness | Handles already opaque | Optional metamorphic check: re-map handles and compare. Not adopted. |

### 13. Decisions to adopt before thread 3 finalizes the evaluation protocol

Each item needs an explicit choice from Scott. The draft's proposal is given where it has one. None of these is settled here.

| # | Decision | Draft proposal | Alternatives |
|---|---|---|---|
| **D-1** | **Ambiguity criterion and how it is gated.** Which of A1/A2/A3 governs acceptance, and is it a per-case gate or a rate threshold, given only two cases? | A3 primary, A1 per case where *k* ≥ \|*S*\|, A2 as diagnostic. Gate per case rather than by rate. | (a) A2 "at least two" (omits one q-018 sense); (b) A1 only; (c) defer any ambiguity threshold until a v3 adds more ambiguity cases |
| **D-2** | **How to identify ambiguity groups.** Status field only (works on frozen v2) or explicit per-group kind in a future corpus | Use `expected_status` now. Consider an explicit group kind in v3. | Treat every multi-member group as ambiguity (contradicts the q-029 adjudication) |
| **D-3** | **Is discovery ever asked to declare ambiguity?** | No. Discovery is measured on retention; the interpreter declares ambiguity. | Optional advisory flag, recorded but not scored |
| **D-4** | **No-match behavior.** Must discovery abstain, or is no-match the interpreter's decision? | Report abstention; don't require it | Require `none_exposed` on no-match cases |
| **D-5** | **Budget-infeasible cells.** Confirm that coverage cells with *k* < groups and retention cells with *k* < \|*S*\| are reported as infeasible and excluded from rate denominators | Yes | Count them as failures |
| **D-6** | **Repeated runs.** Number of repeats for learned or approximate mechanisms, and how variability enters acceptance (worst run, median, or all runs must pass structural checks) | Thread 3 to propose. Structural checks must pass on every run. | — |
| **D-7** | **Category source.** Confirm scoring categories come from label structure (§8) and that tags are descriptive only | Yes | — |
| **D-8** | **Recency in ordering.** May `introduced_at` affect candidate order (not eligibility)? | Permitted only if declared; scored on the `old` cases | Forbid any recency signal in Stage A |
| **D-9** | **Graph-aware catalogue discovery.** Confirm it is out of scope for the v2 track and not prohibited in general. Decide whether its relation-use policy waits for contract 3. | Out of scope now, not prohibited. Its policy waits for contract 3 or a separately declared discovery-scoped policy. | Prohibit generally (not proposed; Scott said not to) |
| **D-10** | **Calibration split use.** Confirm calibration queries (q-003, q-008, q-036) are excluded from every reported quality metric | Yes | — |
| **D-11** | **Candidate states.** Adopt, amend or reject the §5.1 states as contract vocabulary (not runtime enums) | Adopt as information requirements | — |
| **D-12** | **Positive referent-input gap.** Accept that v2 leaves supplied-referent handling untested, or require a v3 before acceptance | Accept for comparison; require a later corpus before any production acceptance claim | Block comparison until v3 |

Numerical thresholds for Q-1 through Q-8 are thread 3's job, after these decisions.

---

## Proposed clarifications to frozen documents (for review, nothing applied)

**Date:** 2026-10-14. None of these edits has been made. The frozen architecture (`915e1d76…2d08`) and corpus v2 (`6bd40e2e…01a1`) were re-hashed today from staged copies and are unchanged. Clarifications to frozen files would need Scott's approval and, for corpus files, a new version.

| # | File and location | Issue | Proposed clarification | Type |
|---|---|---|---|---|
| C-1 | `docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md` Invariant 4 (lines 30-32); "source-discovery trace" (lines 133, 227) | The word "discovery" is used both for Stage C source finding and, in Invariant 9 and the stage table, for Stage A catalogue discovery. That wording lets the two stages blur together. | Add a terminology note, or an erratum file next to the frozen doc, that defines **catalogue discovery** (Stage A, meanings) and **source discovery** (Stage C onward, sources). It would not change any invariant. | Wording only |
| C-2 | Architecture line 154; `docs/CATALOGUE-DISCOVERY-SELECTION.md` lines 149-155; v2 README lines 46-50 | Graph-aware catalogue discovery is left open in three places. Scott's earlier wording read as a universal prohibition. | Record that the v2 discovery-only track excludes graph inputs, and that graph-aware catalogue discovery is **not prohibited**. It needs a separately declared input track and a declared relation-use policy, and it may not select historical sources or bypass governed traversal (contract draft §3.2). | Scope note; no change to the frozen route |
| C-3 | Architecture line 501 ("handing the resulting specification to Muse") | "Muse" is defined nowhere in the repo docs that were read. It is a handoff name, not an architectural dependency. | Replace with "the implementation-planning step" or add a footnote saying Muse is the intended planner and has no architectural role. Scott to say which. | Wording only |
| C-4 | `docs/CATALOGUE-DISCOVERY-SELECTION.md` lines 208-209 | "Nine queries… across 11 declared pairings" is v1's figure. v2 has 9 queries and 9 pairs (`validation-v2.json`; two pairs removed with the q-001/q-002 adjudication). | Make it read "v1: 9 queries / 11 pairings; v2: 9 queries / 9 pairings." | Factual correction; the selection record is not hash-frozen |
| C-5 | v2 `oracle/labels.json`, q-017 `tags` | After adjudication q-017 has one OR group but still carries `multiple_required`. | **Leave v2 untouched.** Scorers derive categories from `expected_status` and `required_groups` (contract §8). If a v3 is ever cut for other reasons, drop the stale tag there and consider an explicit per-group kind (decision D-2). | Corpus note; no v2 edit |
| C-6 | v2 README lines 122-130 (reported metrics) | The metric list has no ambiguity-preservation measure. "Ambiguity… results separately" doesn't say what is measured. | Once D-1 is decided, record the ambiguity criterion in the evaluation protocol (thread 3), not in the frozen README. A future v3 README can cite it. | Protocol, not a frozen edit |
| C-7 | Architecture lines 228-231 | This passage already notes that `ConceptGraph.concept_edges` has no originating event IDs. Nothing needs changing. The note here is that the gap also affects any **graph-aware catalogue** mechanism's replay record, not only Stage C traversal. | Carry this into the contract 3 and contract 5 briefs. No edit to the frozen file. | Cross-reference only |
