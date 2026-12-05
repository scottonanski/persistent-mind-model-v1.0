# PMM handoff review (thread 1)

**Date:** 2026-10-14. Read-only. No files on the device were edited, no commits, no ledger access, no model calls.

**Scope read:** `PMM-AI-HANDOFF.md` and everything it links: `AGENTS.md`, the `pmm-development-auditor` skill and its four references, the Cognitive Charter, the 2026-09-22 progress report, the semantic retrieval audit + `reproduce.py` + `observed-results.jsonl`, the withdrawn repair note, the frozen architecture, the catalogue discovery selection record, corpus v1/v2 (README, AUDIT, manifest, verifier, inputs, oracle), `review-v1/` README, ADJUDICATION, HUMAN-ADJUDICATION, and both validation records. I also read the eight production files the audit cites, to check its code claims.

## 1. What I re-checked myself (2026-10-14)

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

## 2. Goal

PMM is meant to preserve thoughts, reflections, revisions, commitments and outcomes as a relational history that a later turn can reconstruct. The requirement in play is **semantic historical access**: an old thought must be reachable through its meaning and its recorded relationships, regardless of its age and without the query sharing its words. The present milestone is a selected, evidence-backed catalogue-discovery contract. A production repair is a separate, later milestone.

## 3. Verified runtime behavior (what the code does now)

The facts below are established by code, the in-memory reproduction, or dated measurements. None of them is a design statement.

- A normal turn seeds retrieval from lexical/suffix token matches. No step interprets the query's meaning before retrieval. Generation runs after retrieval and can't recover sources that were never admitted.
- Stored concept-to-concept edges play no part in discovery. Only MemeGraph event neighbors expand the selection.
- Reproduction (recorded in `observed-results.jsonl`; I didn't rerun it): source bound to `meaning.b`, edge `meaning.a --requires--> meaning.b`. Natural query → no concepts. Seeding `meaning.a` → no source. Seeding `meaning.b` → source retrieved. Same result after 750 unrelated events. A second case shows the `identity.continuity` binding blocking keyword backfill.
- Further restrictions: a 50-event tail indexer, the any-binding skip, newest-first concept caps, the hash-word vectors and 300-character clipping.
- No literal 300-event cutoff was found. No last-working semantic revision has been identified, and no authorship has been attributed.
- The live ledger on 2026-09-22 (aggregate, read-only): 1,891 events, 0 `concept_define`, 0 `concept_relate`, 82 bindings, 52 bound sources, 13 handles with no definition. Those are historical numbers. Current counts are unavailable.
- Baseline suite: 595 passed (2026-09-17). These tests don't exercise the semantic invariant.
- The lexical `HistoryIndex`/BM25 patch was withdrawn. Its 606 passing tests measured lexical recall.

## 4. Design requirements (frozen architecture, not implemented)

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

## 5. Evaluation corpus

- **v1** (`344a53d5…`): 52 definition versions across 48 opaque handles (4 revisions), 36 queries (3 calibration, 33 evaluation), small (16) / crowded (52) / empty profiles, 48 fictional sources, 4 typed relationships, 3 fixture-only graph controls (forward one-hop `requires`, edge removal, no reverse). Labels are assistant-authored.
- **Blind review:** fresh context, same model family, isolation by procedure only. 36/36 statuses agreed and 31/36 groups were equivalent. 8 cases went to adjudication.
- **v2** (`6bd40e2e…`): the user adopted the blind groups for q-001, q-002, q-017 and q-018 and kept v1 for q-021, q-022, q-023 and q-029. The inputs and graph are byte-identical to v1.
- Discovery-only inputs: the catalogue filtered by profile, plus one query at a time. Candidates never see the oracle, README, verifier or repo.
- Reporting at budgets 1/3/5/10 covers group coverage, complete coverage, distractor exposure and rank, and separate breakdowns for version, ambiguity, no-match, empty and unresolved cases. No thresholds are set, no candidate has run, and the corpus doesn't measure production scale.

## 6. Contradictions and issues for review (nothing edited)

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

## 7. Open items for you

1. Ambiguity criterion (issue A): decide before thread 2's thresholds.
2. Whether graph-aware Stage A is closed generally or only for the v2 track (issue C).
3. What "Muse" refers to (issue D).
4. Live ledger location: `.data/pmmdb/` is empty. This is for the separate read-only connectivity task, if you want one.
