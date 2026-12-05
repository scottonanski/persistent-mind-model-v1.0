# Semantic retrieval audit — repair not yet established

**Date:** 2026-09-17  
**Production baseline:** `539f8930f8a87b5f2d7b76e7f88adde848402a5a`  
**Status:** rejected lexical patch removed; semantic diagnosis, not an implemented repair.

The required architecture is documented separately in
[Semantic Retrieval Architecture](SEMANTIC-RETRIEVAL-ARCHITECTURE.md), now frozen
pending contract selection. The freeze does not select an interpreter or
authorize a production patch.

## Required invariant

Historical thought retrieval must be carried by meaning, concept relationships,
and the recorded relationships between thoughts. An old thought about checking
sensor polarity must remain discoverable from a later question about assumptions
in instrumentation even without shared wording. Concept tokens are handles for
meaning and its ledger referents, not a requirement that the question repeat a
source's words.

Source preservation, chronological reach, and semantic discoverability are
separate properties. A lexical fallback that finds an old row does not repair
failure of the semantic route.

## Why the route fails in the inspected implementation

1. **The query does not undergo semantic concept resolution.**
   `RuntimeLoop._run_turn_serialized` calls `CTLLookupInjector.extract_tokens`
   before generation. The injector matches concept names/suffixes and a small
   identity synonym map; it does not interpret concept definitions or use the
   model to identify the meaning of the query. Model generation occurs only
   after retrieval and prompt assembly. The pipeline can accept explicitly
   supplied `relevant_concepts`, but a normal newly appended user message does
   not receive a semantic query plan through that field.
2. **Stored concept relationships do not drive discovery.**
   `ConceptGraph` reconstructs `concept_relate` edges and exposes `neighbors`,
   `outgoing_neighbors`, and `incoming_neighbors`. The retrieval pipeline reads
   the seeded concepts' direct event/CID bindings but never invokes those
   concept-neighbor traversals. Its graph expansion uses **MemeGraph event
   neighbors**, which cannot compensate when concept relationships never bring
   the relevant source into the seed set. The renderer displays some concept
   relationships only after concepts have already been selected.
3. **The background indexer does not provide full semantic coverage.**
   `Indexer.run_indexing_cycle` scans the latest 50 ledger events by default.
   Its `SemanticExtractor.extract_fuzzy_concepts` is a fixed keyword map, not a
   learned meaning interpreter. It also skips any event with any concept
   binding. Normal turns with no model-declared concepts receive
   `identity.continuity`; that generic binding therefore blocks even the
   limited topical backfill. A binding's presence is being used as a substitute
   for useful semantic indexing coverage.
4. **Recency limits further restrict existing direct bindings.**
   `select_by_concepts` sorts bound source IDs newest-first before limiting
   candidates. Runtime configuration maps a legacy vector hit count to the
   complete context budget. Source content is then clipped to 300 characters
   during evidence rendering. These are additional access/fidelity defects;
   repairing them alone does not supply semantic discovery.
5. **The vector fallback is not learned semantic retrieval.**
   `DeterministicEmbedder` maps whitespace-separated words to pseudorandom
   SHA-derived vectors. `hash64_tfidf` adds frequency weighting to the same
   representation. These routines contain no learned association between
   different expressions of the same meaning. Pipeline vector refinement also
   operates only on selected concept/thread candidates; summary search uses the
   same hash representation.

The current evidence therefore supports a broken/incomplete semantic discovery
route plus recency restrictions. It does **not** support a diagnosis in which an
otherwise demonstrated full-ledger semantic resolver merely acquired one age
cutoff.

## Historical evidence and its limits

| Revision | Verified implementation behavior |
|---|---|
| `3bdb678` (2025-11-07) | The first version inspected of `pmm/retrieval/vector.py` already used pseudorandom word hashing and a 100-message candidate tail. |
| `8b9b47d` (2025-11-16) | Initial inspected CTL selection followed direct bindings, then sorted by recency and capped. |
| `fc565c3` (2025-11-18) | Hybrid retrieval read direct concept bindings and expanded MemeGraph event neighbors; it did not traverse ConceptGraph relationships. It mapped the existing retrieval limit to the whole hybrid-context limit. |
| `4f7dca3` (2025-11-23) | Lookup injection and the indexer's fixed topic map were introduced. The indexer already used `events[-limit:]`, so the subsequent replacement with `read_tail(limit)` did not introduce that age restriction. |
| `e9d1d5f` (2025-11-24) | The generic `identity.continuity` fallback was added to managed turns. Combined with the indexer's any-binding skip, this leaves ordinary fallback-bound events out of topic backfill. |
| `ad6a20b` (2025-12-01) | Independent raw-message vector selection was removed in favor of refinement over selected concept/thread slices. Its predecessor was already a bounded hash-vector search, not demonstrated full-ledger semantic retrieval. |

This establishes concrete changes and disconnected paths. It does not identify
a verified last-working version of unrestricted semantic recall, establish that
such a version never existed, or attribute the commits to AI authorship. Those
claims would require additional evidence.

## Reproductions

The isolated script
[`experiments/semantic_retrieval_audit/reproduce.py`](../experiments/semantic_retrieval_audit/reproduce.py)
uses only in-memory ledgers and makes no model/provider calls. Captured results
are in [observed-results.jsonl](../experiments/semantic_retrieval_audit/observed-results.jsonl).

Run from the repository root:

```bash
PYTHONPATH="$PWD" .venv/bin/python experiments/semantic_retrieval_audit/reproduce.py
```

### Semantic relationship counterexample

- Source: `Verify zirconium transducers before trusting polarity.`
- Query: `Lessons concerning instrumentation assumptions?`
- Source and query have no shared words.
- Opaque concept `meaning.a` describes assumptions about measuring equipment.
- Opaque concept `meaning.b` describes checking electrical orientation before
  relying on a probe; the source is bound to this concept.
- A recorded `meaning.a --requires--> meaning.b` relationship connects them.

Natural query injection returns no concept. Even explicitly supplying
`meaning.a` produces no selected source. Supplying `meaning.b` directly does
retrieve it. These results are identical before and after 750 unrelated events.
The source and semantic edge survive the full projection rebuild.

This distinguishes missing query resolution and missing concept traversal from
loss of the underlying history. The fixture supplies the semantic relationship;
it does not claim to have tested automatic construction or correctness of that
relationship.

### Backfill counterexample

A real managed turn with `I will review python code.` and an ordinary assistant
reply receives `identity.continuity`. The current keyword extractor can identify
programming topics for that text. Running the real indexer nevertheless leaves
only `identity.continuity`, because its existing-binding skip prevents extraction.
This establishes the coverage bug without treating keyword tagging as adequate
semantic indexing.

## Withdrawal of the prior patch and evidence claim

The earlier patch added a `HistoryIndex`, BM25 ranking, and normal-path lexical
source discovery. Its fixture deliberately repeated the source's distinctive
terms in the query. The model's subsequent ability to discuss selected sources
and emit a commitment did not establish semantic discovery. Its 606 passing
tests measured the proposed lexical mechanism and associated plumbing, not the
required invariant.

That entire patch, its new lexical tests, and its documentation claims have been
removed from the active implementation. This also withdraws bundled rendering
and context-limit edits for now; they must not be mistaken for a completed
semantic repair. Pre-existing README/Codex/MCP/packaging/report work was preserved.
The withdrawn material is recoverable locally under
`/tmp/pmm-rejected-lexical-llrkxzhg/`; it is not active architecture or accepted
verification evidence. No canonical user ledger was modified.

## Required audit finding

**Repository state:** Production files restored to the pre-patch state at the
baseline above. Pre-existing modified README, MCP server, pyproject, and
untracked Codex/report work retained. This audit adds documentation and a
nonproduction reproduction only. No commit or push.

**Claimed guarantee:** Historical thoughts are discoverable through semantic
concept relationships without requiring word overlap and regardless of age.

**Actual mechanism:** Model-declared concepts and concept operations can record
semantic structure; query injection uses names/suffixes, retrieval follows
direct bindings, optional hash vectors refine selected candidates, and MemeGraph
expands already discovered event relationships.

**Production paths:** Managed CLI/one-shot/MCP turns use RuntimeLoop, the CTL
injector, `run_retrieval_pipeline`, and context rendering. Active concept binding
and concept-op compilation run after generation. Background indexing runs on an
autonomy index decision.

**Validation paths:** Existing concept schemas, attributed binding append paths,
required projection barriers, and governed episode relationship validators.
They validate their declared structures; they do not resolve query meaning or
force semantic graph traversal.

**Bypass or degradation paths:** Name-based query seeding, unused concept edges,
recent-tail indexing, any-binding skip, recency-first direct-binding caps,
restricted hash-vector candidates, and source clipping.

**Preserved form:** Canonical source events, concept bindings, concept edges,
and rebuilt projections survive in the zero-overlap fixture.

**Promoted form:** No new promotion in this investigation. Retrieval absence
prevents the source from entering model-visible evidence through the tested
related concept. A direct bound concept still retrieves the source.

**Integrity tier:** Referential preservation and stored relationship structure
are demonstrated. Semantic discovery coverage is not established. Meaning and
semantic adequacy cannot be inferred from names, edges, or passing lexical tests.

**Coverage status:** The normal query path does not invoke semantic
query-to-concept interpretation, and the pipeline does not traverse the stored
concept-to-concept edges. Background indexing does not cover the entire ledger.

**Enforcement status:** Pointer validation does not enforce a semantic recall
guarantee. The implementation contains no mechanism shown to make the
zero-overlap related-concept fixture succeed through the normal route.

**Strongest supported conclusion:** The intended semantic discovery invariant
is not implemented by the inspected path. There are demonstrated missing
connections and coverage restrictions, not merely a SQL storage cutoff. The
last-working semantic revision remains unidentified.

**Implementation evidence:** `pmm/runtime/loop.py` query injection and post-output
concept binding; `pmm/runtime/ctl_injector.py`; `pmm/runtime/indexer.py`;
`pmm/core/concept_graph.py` edge storage and neighbor accessors;
`pmm/retrieval/pipeline.py`; `pmm/retrieval/vector.py`;
`pmm/runtime/context_renderer.py`; the revisions listed above.

**Relevant tests:** The two isolated counterexamples above; the pre-existing
suite validates other exercised mechanisms, not this semantic invariant.

**Post-change verification:** Rejected patch removed; reproduction rerun and
production-file restoration checked. Baseline suite verification recorded below.
No semantic repair has been implemented or claimed by this audit.

**Proposed changes:** Repair the semantic query-to-concept connection, typed
concept traversal, full-history semantic indexing coverage, and candidate
selection along that route. Preserve source/relationship provenance and keep
retrieval separate from authoritative promotion. Do not insert lexical discovery
as a normal fallback. Acceptance must include paraphrases without shared wording,
distractors sharing the original wording, meaningful removal of the semantic
relationship, crowded older bindings, and restart/rebuild parity.

## Verification status

- Isolated counterexamples reproduced on the restored implementation.
- Production repair: **not complete**.
- Restored baseline suite: **595 passed in 26.82 seconds** (`.venv/bin/pytest -q`).
  These passing tests do not establish semantic recall; the separate
  counterexamples above still reproduce the failure.
- The checked-in reproduction was rerun; its output exactly matches
  `observed-results.jsonl`.
