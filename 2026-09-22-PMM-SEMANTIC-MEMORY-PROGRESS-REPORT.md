# 2026-09-22 — PMM semantic memory progress report

**Purpose:** A dated handoff on what we investigated, decided, measured, and have **not** yet repaired. This report describes the working tree on `main` at `539f8930f8a87b5f2d7b76e7f88adde848402a5a`, plus a read-only check of the repository-default ledger on 2026-09-22. The architecture, selection documents, experiments, and this report are local, uncommitted work unless and until they are separately committed and published. This document changes no production behavior.

## Where PMM stands today

PMM is intended to preserve a developing network of thoughts, interpretations, relationships, and commitments. The ledger records what happened; snapshots and projections make that history usable; ConceptGraph represents meaning and relationships among concepts; MemeGraph connects events and episodes; the context layer follows those structures back to ledger sources for the model's present reasoning. A bounded prompt is necessary, but the bound must not turn into a finite lifetime for memory.

The observed failure was described as PMM seeing only roughly the most recent 300 entries. We have **not** established a literal 300-event cutoff. We did establish a more fundamental problem: the normal query path does not semantically interpret a query into concept meanings before retrieval, and retrieval does not traverse stored ConceptGraph relationships to discover bound sources. Several recency and context limits add further restrictions. Consequently, preserving a source event and even recording a concept relationship does not ensure an old thought is available to the model when a later query expresses the same meaning in different words.

The semantic-retrieval architecture is now **frozen pending contract selection**. No semantic retrieval repair has been implemented. The first contract, catalogue discovery, has a deployment-agnostic boundary and a versioned evaluation corpus, but no discovery mechanism or semantic-quality threshold has been selected. The live ledger lacks the concept definitions and relationships needed to benchmark discovery on real PMM semantic structure. The present task is contract selection and measurement, followed by a separate implementation and end-to-end audit—not a declaration that PMM has been fixed.

| Layer | What is established | What remains missing or unproven |
|---|---|---|
| Canonical history | Events remain in the inspected ledger; in-memory reproductions preserve old sources through rebuild. | Storage alone does not make a thought discoverable by meaning. |
| Concept structure | Code can represent definitions, bindings, and typed concept relationships. | The checked live ledger has bindings but no definition or relationship events; the current retrieval pipeline does not use concept-neighbor traversal for discovery. |
| Query entry | The runtime invokes `CTLLookupInjector.extract_tokens` before retrieval. | It matches names/suffixes and a small synonym map, not the query's meaning against versioned concept definitions. |
| Historical selection | Direct concept bindings and MemeGraph event expansion work for already seeded concepts. | Direct-binding caps favor recent events; the background indexer is recent-tail and keyword based; neither establishes full-history semantic access. |
| Frozen design | Stage boundaries, authority boundaries, and failure rules are written down. | The six implementation-policy contracts are not fully selected or implemented. |
| Evaluation | Frozen v1 and user-adjudicated v2 corpus files have hashes and structural checks. | No candidate discovery mechanism has run; fixture integrity is not semantic accuracy or production acceptance. |

## How we reached this point

The initial symptom suggested a history window. An earlier attempted repair added a deterministic lexical pointer index so old events could be found from overlapping words. It passed its own tests, and its report treated historical retrieval as repaired. You rejected that result because PMM's defining retrieval property is **semantic**: a later question about “instrumentation assumptions” must be able to reach a thought about verifying zirconium transducer polarity without repeating the source words. A keyword hit followed by graph expansion is still keyword-gated recall. The lexical patch and its implementation claims were removed; [the withdrawn report](docs/HISTORICAL-RECALL-REPAIR.md) remains as an explicit correction. The restored baseline suite was recorded as **595 passing tests** on 2026-09-17. Those tests did not establish the semantic invariant.

We then audited the production path rather than inferring behavior from the architecture's names. The [semantic retrieval audit](docs/SEMANTIC-RETRIEVAL-AUDIT.md) found two broken connections. First, [`RuntimeLoop._run_turn_serialized`](pmm/runtime/loop.py) calls [`CTLLookupInjector.extract_tokens`](pmm/runtime/ctl_injector.py) before the model generates an answer. That injector uses literal concept-name and suffix matching plus a small fixed synonym map. The model cannot interpret the query after retrieval and retroactively recover sources never admitted to context. Second, [`ConceptGraph`](pmm/core/concept_graph.py) stores concept-to-concept edges and exposes neighbor methods, but [`run_retrieval_pipeline`](pmm/retrieval/pipeline.py) seeds direct bindings and then expands via **MemeGraph event neighbors**. It does not traverse ConceptGraph semantic neighbors to discover other concepts' bound historical sources.

The [isolated reproduction](experiments/semantic_retrieval_audit/reproduce.py) makes this precise. It binds “Verify zirconium transducers before trusting polarity” to opaque concept `meaning.b` and records `meaning.a --requires--> meaning.b`. The later query, “Lessons concerning instrumentation assumptions?”, has no shared source words. Natural query injection finds no concept. Even explicitly seeding `meaning.a` fails to retrieve the source; explicitly seeding `meaning.b` succeeds. Adding 750 unrelated events does not change those outcomes. This demonstrates a route failure rather than loss of the source or edge. It does **not** prove that a future interpreter would correctly assign `meaning.a`, nor that the `requires` relation should automatically be traversed in production. Those remain contract questions.

Other restrictions were found but kept in their proper role. The background indexer scans a recent tail (default 50), uses a fixed keyword map, and skips any event already bound to a concept. Normal turns can receive a generic `identity.continuity` binding, which can make that skip especially damaging. Direct concept selection favors newest bound IDs under a cap. The deterministic vector representation is based on hashed words, not learned semantic associations; vector refinement cannot rescue an omitted concept source. Evidence rendering also clips source text to 300 characters. These may each need attention when implementing the selected design. None supplies the missing semantic query and ConceptGraph route on its own. The user's “300 entries” observation should not be silently recast as the 300-character clipping rule.

The inspected Git history helps explain why a simple “one recent regression” account is unsupported. Revision `3bdb678` (2025-11-07) already had bounded word-hash vector retrieval. `8b9b47d` (2025-11-16) introduced direct concept binding selection with recency ordering. `fc565c3` (2025-11-18) added hybrid selection and MemeGraph event expansion, but not ConceptGraph relation traversal. `4f7dca3` (2025-11-23) introduced the lookup injector and a tail-limited keyword indexer; the tail restriction existed before its later `read_tail` implementation. `e9d1d5f` (2025-11-24) added the generic continuity fallback. `ad6a20b` (2025-12-01) removed independent raw-message vector selection in favor of refining selected slices, but the predecessor was already bounded word-hash search. This is evidence for concrete path changes, **not** proof of a last-working unrestricted semantic version, a complete account of why it changed, or attribution of a particular commit to AI.

## The architecture we froze

The governing design is [Semantic Retrieval Architecture](docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md), frozen on 2026-09-17 and identified at this report's creation by SHA-256 `915e1d76bf8dd1d37da90fc990607ff95be753ddc9a7a6c87aaa0b72a89d2d08`. It states requirements, not current runtime guarantees. Its logical route is:

```text
query + mechanically explicit referents
  → semantic catalogue discovery across eligible versioned meanings
  → fixed, recorded candidate set
  → query interpretation and validated concept seeds
  → typed, direction-aware ConceptGraph traversal
  → historically bound ledger sources
  → MemeGraph and commitment-episode expansion
  → ranking and context allocation within admitted sources
  → evidence with provenance → answer generation
```

The separation between discovery and interpretation is deliberate. Discovery must make eligible concept meanings available without requiring their names or source words in the query. The interpreter may choose only from the recorded discovery set; a missing candidate is a discovery failure, not an interpreter failure. Inferred conversational referents, such as “that lesson we discussed,” are also interpretation and require a recorded artifact. Mechanically known references, such as an explicit event ID or selected object, can enter directly; an upstream helper must not silently resolve a vague reference into a historical source before the declared semantic stages.

The remaining invariants prevent a superficially passing implementation from changing PMM's meaning. Concept relation traversal is **default-deny** until a versioned policy admits a specific relation type, direction, and use. A retrieval annotation can help find a thought without becoming a belief, identity adoption, policy, or commitment. Candidate lists, scores, and plans are operational replay artifacts rather than cognitive events by default. A later ranking stage may order admitted sources but may not fetch raw history to rescue failed semantic discovery. Exact lexical lookup can exist as a separately named facility for IDs, quoted phrases, or debugging; it cannot silently stand in for semantic recall. Snapshots accelerate reconstruction but do not decide how far back a thought remains eligible.

Acceptance must exercise the *whole route*: paraphrases with zero shared wording; lexically similar but wrong distractors; changed results when an admitted semantic edge is removed; relation direction and ontology growth; old sources among crowded bindings; preservation across restart/rebuild; and truthful, bounded failure reporting. A working store, a passing keyword test, or a fluent answer is insufficient evidence.

Six policy contracts remain in order:

1. **Catalogue discovery:** eligible versioned representations, full-history coverage semantics, candidate budget, provenance, replay output, failure states, quality thresholds, and a measured mechanism.
2. **Query interpreter:** how the fixed candidates are interpreted, how ambiguity and inferred referents are represented, its recorded output and acceptance thresholds.
3. **Relation policy:** the versioned allow table for relation types, directions, roles, depths, and revisions; ontology events do not grant traversal permission by themselves.
4. **Annotation authority and coverage lifecycle:** how real thought history acquires definitions, bindings, and relationships, with provenance and separate governance for any promotion beyond retrieval.
5. **Replay and storage:** physical representation and durable operational artifacts sufficient to reproduce the decision actually made, without treating search machinery as thought history.
6. **Ranking and failure behavior:** allocation only among admitted sources, independent budgets, source expansion and honest incomplete/no-match behavior; no hidden lexical or raw-history rescue.

The user's deployment correction has already been adopted as a boundary for contract 1: PMM does not architecturally require or prohibit local, remote, GPU, Ollama, or API discovery. A conforming implementation must meet the same semantic, provenance, replay, coverage, and failure contract wherever it runs. Provider availability, data exposure, latency, and cost are measured deployment conditions, not definitions of cognition. This boundary does not authorize sending the live ledger to an outside service.

## What the live ledger tells us

The [catalogue selection record](docs/CATALOGUE-DISCOVERY-SELECTION.md) originally measured the repository-default/configured MCP database at event watermark 1,891. I repeated an aggregate-only, read-only measurement on **2026-09-22** using `EventLog(..., mode="reader")`, an explicit SQLite read transaction, `read_all()`, and an in-memory `ConceptGraph.rebuild()`. The database was not modified and no model was invoked. It still reports:

| Measure | 2026-09-22 result |
|---|---:|
| Canonical ledger events / watermark | 1,891 / 1,891 |
| `concept_define` events / projected definitions / all definition versions | 0 / 0 / 0 |
| `concept_relate` events / projected concept edges / aliases | 0 / 0 / 0 |
| `concept_bind_event` events / projected concept-source pairs | 82 / 82 |
| Distinct bound source events / bound handles without definitions | 52 / 13 |
| Projected concept-thread pairs / events with nonempty `meta.concept_ops` | 0 / 0 |

These are facts about **this** ledger at **this** watermark, not every PMM database or all historical states. They do not mean its text lacks ideas, and they do not establish why definitions were never recorded here. They do mean its existing 13 bound handles are not a usable semantic catalogue of defined meanings. A live benchmark now would largely measure behavior under missing structure. Inventing definitions or mining those source texts merely to make discovery appear testable would mix a separate **annotation/coverage** intervention with the discovery experiment and contaminate the baseline. The two questions must remain independent: can discovery find an intended meaning when a legitimate catalogue exists, and can PMM construct and maintain such a catalogue from real cognitive history?

## The evaluation instrument and its limits

To test the first question without writing to the live ledger, we built an isolated [v1 catalogue corpus](experiments/catalogue_discovery_corpus/v1/README.md): 52 authored definition versions across 48 opaque handles, 36 queries (three calibration and 33 evaluation), small/crowded/empty profiles, fictional source thoughts, authored relationships, and graph controls. It contains zero-literal-overlap cases, lexical distractors, nearby meanings, old and revised definitions, ambiguity, no-match, and unresolved-reference cases. Inputs are separated from answer labels and graph oracle data. A SHA-256 manifest and read-only verifier detect changes to frozen bytes and structural inconsistencies; five corrupt-copy controls were rejected. V1 manifest SHA-256: `344a53d53e7272bdb8c380e697b72c226071c3bc8989b5a7907c406fa7b30ab0`.

This was a **measurement instrument**, not evidence that a discovery mechanism works. Its definitions and original labels were assistant-authored, so self-agreement was a major validity risk. A fresh-context, same-model-family reviewer therefore received a [blind packet](experiments/catalogue_discovery_corpus/review-v1/README.md) without answer labels and judged all 36 queries. The process was procedurally blind, not an audited isolation boundary or independent human review of the whole ontology. Mechanical comparison found 36/36 status agreements, 31/36 equivalent meaning-group judgments, and eight queries requiring human adjudication (five group disagreements plus three additional underspecification concerns). The comparator correctly distinguishes one OR group, `[[A, B]]`, from two required groups, `[[A], [B]]`; it cannot decide which semantic judgment is right.

The user [adjudicated those eight cases](experiments/catalogue_discovery_corpus/review-v1/HUMAN-ADJUDICATION.md). V2 adopts the blind meaning groups for `q-001` and `q-002` because broad “instrumentation assumptions” does not independently specify an electrical probe; for `q-017` because financial and river meanings of “bank” are alternatives; and for `q-018` because electrical, calibration, and musical reference readings are alternative domains. V1 remains for `q-021`, `q-022`, and `q-023` because their underspecification does not create an eligible meaning in the finite catalogue, and for `q-029` because either appointment-time explanation independently answers the question. All 36 statuses remain unchanged.

The resulting [v2 corpus](experiments/catalogue_discovery_corpus/v2/README.md) changes **only four meaning-group label rows**, plus two mechanically dependent zero-overlap check removals for the now-unselected probe interpretation in `q-001`/`q-002`. The catalogue, profiles, queries, graph fixtures, other 32 label rows, source thought, and relevant graph control are unchanged; frozen v1 is intact. V2 retains nine declared literal-word-disjoint positive pairings. The [v2 validation record](experiments/catalogue_discovery_corpus/validation-v2.json) checks that exact scope and two negative-copy failures. V2 manifest SHA-256: `6bd40e2e68e020e252a36c722a1f43c1af10e616838da56097f9d6e864cf01a1`.

The four corrected groups received direct user adjudication; the other 32 label records and the definitions have **not** each been independently human-reviewed. The 52-definition crowded profile tests a finite set of competitors, not production-scale throughput or thousands of historical concepts. Literal word disjointness is not a claim of disjoint model tokens. The graph controls are fixture rules, not a selected production relation policy. Neither verifier, nor model agreement, nor this corpus can prove PMM's live semantic annotation lifecycle or end-to-end recall. **No catalogue-discovery candidate has been run or accepted.** No quality thresholds have been fixed. “Frozen v2” here means a versioned, hash-identified local artifact, not a Git release or pushed publication.

## Decisions and immediate work boundary

The work deliberately stopped at the point where further coding would decide policy accidentally. The frozen architecture answers **what kind of memory PMM must implement**; it does not pick today's model or deployment. The live ledger measurement says production semantic coverage is currently absent in this database. The reviewed corpus gives us a controlled way to ask whether a proposed discovery mechanism can expose meanings *when supplied with a catalogue*. It does not solve the separate problem of building that catalogue from a lived history.

The next defensible sequence is:

1. Fix the discovery evaluation protocol and semantic-quality acceptance thresholds **before** tuning or accepting a candidate. Report ambiguity, no-match, missing-catalogue and budget-exhaustion outcomes separately; preserve actual candidate sets and corpus identity. Review any new plausible unlisted meanings instead of reflexively counting them as errors.
2. Compare candidate discovery mechanisms on the same frozen v2 profiles and budgets. Record semantic coverage, distractor resistance, old/revised meaning access, provenance, replay output, latency and resource conditions. Treat local/remote placement as a measured profile variable. Do not expose the oracle to a candidate or infer production scale from 52 definitions.
3. Record the selected **catalogue-discovery contract** from that evidence. Then select the query-interpreter contract against fixed discovery outputs. Continue in order through relation policy, annotation authority and full-history coverage, replay/storage, and ranking/failure behavior.
4. Only after those boundaries are chosen should an implementation connect the production route, including semantic query interpretation, typed ConceptGraph traversal, historical source admission, and evidence rendering. Audit every producer, validator, projection, retrieval path, and authority boundary; test the zero-overlap and distractor cases end to end, then run appropriate broader regression checks. A curated corpus pass alone is not production acceptance.

Do not treat lexical fallback, hashed-word similarity, recent-tail indexing, or a model's fluent answer as a repair. Do not write invented concept definitions into the user ledger to make the benchmark pass. Do not promote search annotations into beliefs or commitments because they were useful for retrieval. If the corpus needs further semantic correction, make a new version and manifest rather than silently revising v2.

## Required audit finding for the present guarantee

**Repository state:** `main` at `539f8930f8a87b5f2d7b76e7f88adde848402a5a`, with pre-existing modified and untracked PMM/Codex work preserved. This report is an additional untracked root document. No commit, push, production patch, or live-ledger write was performed for this report.

**Claimed guarantee:** A later meaning-equivalent query can discover a historical thought through concept and thought relationships without shared wording, irrespective of the thought's age, while retaining provenance and authority boundaries.

**Actual mechanism:** Current turns use lexical CTL token extraction, directly bound concept/thread sources, optional hashed-word vector refinement of selected candidates, and MemeGraph event expansion. ConceptGraph can store definitions and relationships, but its neighbor traversal is not a candidate-discovery stage. The frozen design specifies a different pipeline; it is not implemented.

**Production paths:** [`pmm/runtime/loop.py`](pmm/runtime/loop.py) receives the query and assembles context; [`pmm/runtime/ctl_injector.py`](pmm/runtime/ctl_injector.py) injects literal tokens; [`pmm/retrieval/pipeline.py`](pmm/retrieval/pipeline.py) selects sources; [`pmm/core/concept_graph.py`](pmm/core/concept_graph.py) projects concept records; [`pmm/runtime/indexer.py`](pmm/runtime/indexer.py) performs bounded background indexing; [`pmm/retrieval/vector.py`](pmm/retrieval/vector.py) implements hashed-word selection/refinement; [`pmm/runtime/context_renderer.py`](pmm/runtime/context_renderer.py) renders model-visible evidence.

**Validation paths:** Existing concept schemas, binding attribution and projection rules validate their declared inputs. The isolated reproduction tests a specific missing semantic route; corpus verifiers validate frozen fixture structure. None is a mandatory validator of full semantic recall.

**Bypass or degradation paths:** Name/suffix query matching; absent ConceptGraph relation traversal; 50-event background indexing tail and any-binding skip; newest-first direct binding caps; hashed-word vector limits; context clipping; incomplete live semantic catalogue. Ranking or raw-history search could also mask a discovery failure if introduced contrary to the frozen contract.

**Preserved form:** Canonical ledger sources and their recorded edges/bindings remain in the reproduction; the current live ledger preserves events and bindings. Corpus fixtures are separate fictional artifacts with manifest identities, not canonical PMM history.

**Promoted form:** The missing source is not promoted into model-visible evidence through the tested related-concept route. No new belief, identity, policy, or commitment authority was created by this reporting and corpus work.

**Integrity tier:** Historical preservation and structural reference/relationship representation are evidenced in bounded cases. Semantic adequacy and full discovery coverage are unestablished. Governance separation is specified by the frozen architecture but not thereby enforced for a new retrieval implementation.

**Coverage status:** The normal query path does not require semantic interpretation into a fixed candidate set, and production retrieval does not traverse stored concept relationships. The background indexer does not cover the full ledger; this is a route and coverage gap for the claimed guarantee.

**Enforcement status:** Existing validators can validate supplied structures but do not enforce the claimed query-to-historical-thought semantic reach. The corpus verifier enforces fixture consistency only. The proposed replay, relation, annotation, and ranking controls are not production-enforced contracts.

**Strongest supported conclusion:** PMM retains history and has pieces of a relational memory architecture, but the inspected runtime does **not** implement the intended full-history semantic discovery route. The architecture is frozen, and the v2 corpus is ready as an evaluation instrument; neither constitutes a repair. A last-working unrestricted semantic revision has not been identified.

**Implementation evidence:** Current production symbols and the [audit](docs/SEMANTIC-RETRIEVAL-AUDIT.md), the inspected historical revisions above, the 2026-09-22 read-only ledger aggregate, the [frozen architecture](docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md), the [selection record](docs/CATALOGUE-DISCOVERY-SELECTION.md), and [v2 corpus audit](experiments/catalogue_discovery_corpus/v2/AUDIT.md).

**Relevant tests:** The in-memory zero-overlap and backfill counterexamples; restored baseline 595-test run recorded on 2026-09-17; v1/v2 manifest and structural checks and corrupt-copy controls. These establish their exercised facts, not semantic production acceptance.

**Post-change verification:** This is a documentation-only report. The live ledger was read in `mode="reader"` at watermark 1,891. Frozen architecture and v1/v2 manifest hashes were rechecked at report creation. No production code changed for this report, so there is no new production lifecycle guarantee to certify.

**Proposed changes:** Complete the six contract selections in order, starting with fixed discovery thresholds and measured candidates on v2; separately specify and test real-ledger semantic annotation/coverage; then implement and audit the full route under the frozen invariants.
