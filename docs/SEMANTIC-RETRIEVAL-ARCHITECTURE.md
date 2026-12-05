# Semantic retrieval architecture — frozen pending contract selection

**Date:** 2026-09-17  
**Status:** Frozen pending contract selection; not authorized for implementation.
The invariants and stage boundaries are frozen following design review.
Discovery and interpreter
mechanisms, the admitted relation-policy table, annotation promotion rules,
physical storage, and product failure behavior remain unselected.
Further work evaluates and selects the six contracts in section 7 within these
boundaries; it does not reopen or expand the architecture.

The [Cognitive Charter](PMM-COGNITIVE-CHARTER.md) governs this design. The
[Semantic Retrieval Audit](SEMANTIC-RETRIEVAL-AUDIT.md) describes the current
failure and withdrawn lexical patch. This document specifies required behavior
and decisions still required; it does not certify an implemented repair.

## 1. Invariants established by the requested architecture

1. **Memory discovery is semantic and relational.** A query can reach a thought
   through its meaning and recorded relationships without repeating its words
   or concept token names. Tokens identify concepts; definitions, relationships,
   and their histories supply the meanings being interpreted.
2. **Age alone does not remove discoverability.** The searchable semantic
   structure and source bindings span the ledger. A bounded response is not a
   license to restrict memory to the newest entries. Snapshots and projections
   retain a route to canonical sources.
3. **Interpretation precedes retrieval.** The current utterance receives a
   semantic interpretation before concept traversal and evidence selection.
   Final answer generation cannot retroactively supply the missing query plan.
4. **Relationships participate in discovery.** ConceptGraph traversal can bring
   previously unselected concepts and their bound sources into consideration.
   MemeGraph and episode expansion then recover the relevant thought lineage.
5. **Sources and interpretations remain distinct.** A thought, its later
   reflection, a revision, a commitment, and an outcome retain their identities
   and recorded relationships. Retrieval does not turn an interpretation into
   truth, identity adoption, or permission to act.
6. **Recorded cognition is replayable.** PMM must preserve the interpretation
   actually used and deterministically account for its retrieval consequences.
   Regenerating the same model output is a different, unpromised property.
7. **No silent lexical substitution.** Exact lookup may be a separately named
   facility for IDs or quoted text. It cannot satisfy semantic recall acceptance
   or become an undisclosed fallback when interpretation fails.
8. **The complete route must be tested.** Passing storage, graph, or keyword
   tests alone does not establish semantic memory.
9. **Catalogue discovery and query interpretation are separate mechanisms.**
   Discovery exposes potentially relevant concept meanings; interpretation
   determines the query's meaning against that explicit candidate set. Each has
   its own inputs, outputs, failure states and independently testable boundary.
10. **Relation traversal defaults to deny.** A concept relationship does nothing
    for retrieval unless a versioned policy explicitly assigns its type and
    direction a discovery meaning. Ontology growth cannot silently change the
    executable retrieval policy.
11. **Semantic annotation does not confer semantic authority.** A binding may
    help retrieval without becoming something PMM believes. Indexing,
    repetition, retrieval frequency and ranking do not promote it into an
    adopted interpretation, identity, policy or commitment.
12. **Durable replay artifacts are not automatically cognition.** Candidate
    lists, plans, scores and context budgets remain operational artifacts.
    Their preservation must not make cognitive history primarily a record of
    search machinery or feed that machinery into cognitive projections.
13. **Ranking cannot repair missing semantic discovery.** Ranking may prioritize
    candidates admitted by the semantic route and permitted expansion. It may
    not search raw history, add an untraced source, or reinterpret a failed
    discovery as a successful memory lookup.
14. **Inferred referent resolution is interpretation.** Structurally explicit
    references may enter discovery directly. Any conversational referent
    requiring semantic or coreference inference must produce a recorded
    interpretation artifact under the semantic retrieval contract; it may not
    silently seed concepts or historical sources upstream.

These are architectural requirements, not a claim of perfect recall for every
possible paraphrase. Semantic quality needs empirical acceptance tests; full
historical eligibility and honest reporting of limits are separate obligations.

## 2. Retrieval route

```mermaid
flowchart TD
    Q[Current query and mechanically explicit referents] --> D[Semantic catalogue discovery]
    F[Validated recorded referent interpretation if supplied] --> D
    C[Versioned concept meanings across ledger history] --> D
    D --> K[Recorded candidate concepts and discovery status]
    K --> I[Query interpretation]
    Q --> I
    F --> I
    I --> P[Recorded candidate plan and validation]
    P --> S[Validated concept seeds]
    S --> T[Typed ConceptGraph traversal]
    T --> B[Bound historical ledger sources]
    B --> M[MemeGraph and commitment episode expansion]
    M --> R[Relevance ranking and context allocation]
    R --> X[Source content and relationship provenance]
    X --> G[Answer generation]
```

This is a logical ordering, not a demand to materialize the entire graph on
every turn. Indexed or staged execution must preserve the route and expose
where a budget restricts discovery. A raw-history similarity hit does not replace
the concept and relationship path in this design.

The ledger remains the historical source. A snapshot accelerates reconstruction;
it does not define which history is eligible to be remembered. ConceptGraph and
MemeGraph are complementary projections of recorded structure. The context
layer selects and presents source pointers and content from those structures;
its finite size must not become a finite lifetime for memory. This is the
intended responsibility split, not a claim that every current snapshot format
already implements it.

### Referent-resolution boundary

Throughout this contract, **explicit conversational referents** means references
established mechanically: a reply-to event ID, a user-selected object, supplied
quoted text, or an unambiguously named concept/source identifier. A quotation
establishes the supplied text; attributing it to a historical source is not
mechanical unless that source reference is also established. Resolving an
ambiguous name by meaning is inference, not an explicit reference.

“That thing we discussed,” “the lesson from the sensor problem,” “what I decided
after that,” and pronouns requiring coreference are unresolved query content.
Recent conversational content may be supplied as identified interpretation
input, but an upstream helper must not turn those expressions into event IDs or
concept seeds without a recorded interpretation.

If a referent-resolution result is supplied, it must identify the expression,
conversational inputs and historical view used, interpreter/policy, proposed
referents, ambiguity or failure, and validation outcome. It is an operational
interpretation artifact subject to the same provenance, replay and authority
boundaries as other semantic retrieval interpretations. Its references must be
validated; recording a guessed event ID does not prove correct coreference.

Such a result is an explicit input to discovery and interpretation, not permission
to bypass the fixed catalogue candidates, seed validation, relation policy or
source-discovery trace. Without that result, the reference remains unresolved
for interpretation through the declared route. This rule does not mandate a new
standalone resolver or choose its model; referent handling belongs within the
existing interpreter and replay/storage contract selections.

### Separate catalogue discovery and query interpretation

The two stages need the query, mechanically explicit conversational referents,
any validated recorded referent-resolution result, and versioned concept
meanings. Disambiguating “that lesson” using recent conversation is recorded
interpretation under the boundary above; that conversation must not define the
horizon of remembered history.

An interpreter cannot select an opaque concept handle it has never been given
or allowed to discover. Every candidate architecture therefore needs a specified
way to access the full concept catalogue. Sending only the latest definitions,
using lexical matches to build its only shortlist, or silently clipping a large
catalogue would reproduce the failure before traversal starts.

For a small catalogue, supplying definitions directly is one possible evaluation
configuration. Larger catalogues require a designed discovery mechanism, such
as learned retrieval over versioned concept representations or bounded semantic
navigation. Neither is selected here. Candidate shortlist recall must be tested
separately from the interpreter's ability to choose among supplied candidates.

The stage contracts are:

| Stage | Input | Output | Independent check |
|---|---|---|---|
| Semantic catalogue discovery | Query, mechanically explicit references and any validated recorded referent-resolution result; full versioned catalogue access, discovery policy and budget. | Candidate handles with definition versions, accessible meaning descriptions, coverage/exhaustion status and recorded discovery result. | Was an appropriate concept exposed before interpretation, with any inferred referent attributed to its recorded interpretation? |
| Query interpretation | Query, the same declared referent inputs, identified conversational context if supplied, and that recorded candidate set. | Proposed seed subset, query interpretation including any inferred referent resolution, ambiguity or no-match state, and reference to the discovery result. | Given appropriate candidates, did the interpretation select warranted meanings and record any coreference inference? |

The interpreter must not quietly fetch additional concepts or manufacture its
own unrecorded shortlist. If a broader search is needed, it is a distinct,
bounded discovery attempt with its own result, followed by interpretation of
that result. Returning no candidates and exhausting the discovery budget are
different states; neither proves that no relevant memory exists.

One opaque model call emitting both a purported candidate list and final seeds
does not establish these boundaries. The same model may perform both jobs, but
if used for both it needs separate invocations with the discovery result fixed
before interpretation. Algorithmic discovery need not invoke a model service.
Tests must be able to substitute a recorded result at either boundary without
re-running or implicitly changing the other stage.

The interpreter proposes existing, versioned handles and an interpretation of
the query. Unknown concepts, ambiguity, and insufficient coverage are valid
outcomes. Planning must not silently create persistent concepts, invent edges,
or bind the query to history as a consequence of wanting a result.

### Plan information contract

These are information requirements, **not adopted event names or JSON schemas**:

| Information | Purpose |
|---|---|
| Query reference, explicit references, conversational inputs and referent-interpretation artifacts | Distinguish mechanical references from inferred coreference; identify the inputs, proposed resolution, ambiguity and validation outcome actually used. |
| Ledger watermark and projection/catalogue versions | Identify the historical view available for this retrieval. |
| Separate discovery and interpreter identities, configurations, input artifacts and outputs | Preserve the actual computations and their boundary; model-based stages also require their prompts. A provider name alone is insufficient. |
| Candidate concept handles, definition versions and discovery record | Expose what the interpreter could see and what the discovery stage excluded or bounded. |
| Proposed seeds and concise interpretation basis | Explain the mapping to concepts without requesting hidden chain-of-thought or treating an explanation as proof. |
| Ambiguity, no-match, unavailable and incomplete states | Distinguish interpretation failure from absence of relevant history. |
| Validation outcome and selected policy versions | Distinguish generated proposals from executable retrieval input. |
| Traversal, candidate, ranking and rendering budgets | Make exclusions and exhaustion inspectable. |

Validation must address handle existence, definition version, snapshot
consistency, structure, and allowed execution under the selected retrieval
policy. It cannot prove that a concept is semantically appropriate merely
because the handle exists. Model output is data, not executable graph queries,
SQL, tools, or authority to change retrieval policy.
Seed validation must also check membership in the referenced discovery result;
a real handle that was not presented is not valid output for that attempt.

### Typed ConceptGraph traversal and source expansion

Traversal must preserve edge type and direction. The current undirected
`neighbors()` convenience method is not itself an adequate policy. A stored
`requires` edge does not automatically authorize its reverse, arbitrary
transitive closure, or promotion of either endpoint as a belief.

A relation-policy table must be selected before implementation. For each
admitted relation it must state direction, permitted query uses, depth or cycle
handling, treatment of revisions, and what discovery licenses. Until explicitly
admitted, a type/direction combination is not traversable. Unknown types,
missing rules and unlisted reverse directions are denied; there is no wildcard
rule based on the relationship's natural-language name. A missing or unusable
policy cannot silently select a more permissive default.

Denied edges remain recorded ontology/history and can be inspected as such;
denial does not delete them or assert that their meaning is false. Record the
policy version and relevant denial/exhaustion outcomes for the attempted search.
This architecture selects default-deny, not the admitted relation table. A model cannot
amend that table by proposing a new relation or explaining why an edge is useful.

Each discovered source needs a trace from query plan through seed, typed edges,
and binding to its ledger event. Existing `ConceptGraph.concept_edges` stores
triples, not originating relation-event IDs. A repair will need to retain or
recover that origin information; displaying a triple alone cannot identify the
recorded relationship used. The representation change remains to be designed.

After source discovery, MemeGraph and commitment episodes supply related
reflections, revisions, obligations and outcomes. Expansion must preserve
episode identity and distinguish historical state from the current commitment
state. Contradictory or superseded thoughts may be relevant history; inclusion
does not endorse them as the present position.

### Ranking, budgets and rendering

Candidate eligibility must not begin with “take the latest N bound sources.”
Discovery and ranking must allow an old relevant source to compete with recent
irrelevant sources, including when many sources share a broad concept.

The ranker receives a fixed eligible source set with discovery/expansion traces.
It may score, reorder or select within that set and read the referenced content
needed to do so. Its output must be a subset of that input set. It may not scan
the ledger for extra candidates, create semantic bindings, or run a raw-history
similarity fallback. If discovery yields no eligible sources, ranking has no
sources to rank. Any renewed discovery is a separate recorded attempt through
the same discovery, interpretation and graph boundaries.

The ranking mechanism is another explicit decision. A learned reranker, if
chosen, introduces additional interpretation artifacts to preserve; calling its
scores deterministic because sorting them is deterministic would be misleading.
Approximate indexes likewise require recorded candidate outputs for exact
selection replay unless their reconstruction is actually demonstrated.

Separate budgets are needed for interpretation, concept discovery, traversal,
source candidates, episode expansion and final context. Record exhaustion at
the stage where it occurs. “Full ledger coverage” does not mean exhaustive
search on every bounded turn, nor may an exhausted search report “no memory.”

Rendering must include the passage supporting the recalled thought and its
relationship context. Any clipping must be visible, with an exact source
pointer and a defined expansion route; a pointer by itself is not evidence the
answering model read the source. The repair must explicitly handle relevant
content beyond the current 300-character boundary.

## 3. Historical semantic coverage is a separate lifecycle

A query planner cannot recover concepts and relationships that were never
recorded or indexed. This design therefore requires both historical backfill
and continuing coverage of new thoughts, reflections and revisions.

The eligible event kinds and handling of operational records must be selected
explicitly. Do not reduce cognitive coverage to user/assistant messages, and do
not promote diagnostics into thoughts merely because they have text.

Proposed coverage records distinguish unprocessed, attempted, accepted,
rejected, failed and superseded interpretation work. They identify source
version, interpreter/policy version, outputs and provenance. “Has a binding” is
not coverage: in particular, `identity.continuity` must not prevent topical or
relational interpretation. An accepted annotation is also not proof of adequate
meaning coverage.

Backfill must progress across the full eligible ledger using durable progress
and explicit holes/retries. A moving recent tail cannot establish completion.
New events must not starve old work. Model or ontology changes must have an
explicit re-evaluation policy; they must not silently overwrite earlier
interpretations. Full projection rebuild and incremental operation must converge
from the same recorded, accepted inputs without re-invoking a model.

There are two distinct decisions here:

- **Who proposes semantic annotations?** Existing model-authored concepts,
  a backfill interpreter, or another chosen producer.
- **What status do those proposals acquire?** Historical proposals, accepted
  cognitive events under a selected policy, or derived retrieval annotations.

An automatically inferred binding must not gain the authority of an adopted
interpretation merely because an indexer produced it. Query planning itself
must not become an ontology-editing side effect. Annotation schemas, validation,
promotion, historical migration and reader behavior need their own approved
contract before any backfill writes to a user ledger.

Retrieval permission and authority must be represented separately. A retrieval
policy may permit an attributed annotation to propose a source, while the
annotation's status remains retrieval-only. Evidence rendering must retain that
status and distinguish the inference from the original source. A confidence
score, repeated selection or successful recall cannot advance promotion status.
Only a separately authorized cognitive promotion path may change that status;
its actor, evidence and validation rules remain to be selected. Backfill must
not be able to adopt beliefs through an incidental projection consumer.

## 4. Discovery and interpreter choices — decisions open

The following are architectural tradeoffs, not benchmark results or model
recommendations. No provider or model is selected.

| Candidate | Semantic role | Cost and operational questions | Replay and provenance questions |
|---|---|---|---|
| Learned embeddings over concept definitions and versioned semantic descriptions | Catalogue discovery candidate: propose concepts by meaning for a separate interpreter. | Index creation and updates; local deployment feasibility; ambiguity, negation and shortlist quality need measurement. | Preserve representation/model versions, catalogue snapshot and candidate results; similarity alone does not explain relation roles. |
| Generation model in a constrained pre-retrieval pass | Interpreter candidate: interpret the query against the recorded catalogue candidates and return a structured seed proposal. | Adds an invocation; depends on separately specified catalogue access; offline operation depends on deployment. | Record the actual plan and inputs. Recalling the same model with the same prompt is not exact replay. |
| Dedicated semantic model | Candidate for discovery, interpretation, or both as separate stages; separates that work from answer generation. | Adds model lifecycle and deployment obligations; specialization benefits must be measured. | Version each stage and preserve its outputs, even if they share a model; separation itself supplies no correctness guarantee. |
| Learned concept retrieval followed by constrained model interpretation | Example composition of the two mandatory stage contracts. | Adds stages and failure modes; shortlist omissions can prevent otherwise capable interpretation. | Preserve both stages and test each independently; a later correct choice cannot recover an omitted candidate. |

All choices must satisfy the same graph, coverage and source-provenance
contracts. Embeddings over raw ledger text alone do not implement this design.
A model pass supplied only lexical candidates does not implement it either.

Choose using a frozen evaluation corpus, actual catalogue sizes and target
deployment constraints. Measure semantic seed recall, distractor resistance,
ambiguity/no-match behavior, end-to-end source recall, latency, resource use and
cost. Establish acceptable thresholds **before** choosing or tuning a winner.
Offline requirements and acceptable provider exposure must be specified before
any evaluation sends user history to an external model.

### Proposed comparison procedure

1. Freeze synthetic histories, expected semantic interpretations, allowed graph
   policies and held-out query sets independently of each candidate interpreter.
   Include an opaque-handle variant so success cannot depend on readable token
   names. Keep the same histories and resource accounting across candidates.
2. Evaluate catalogue discovery separately: did it expose a suitable concept
   to the interpreter? Then evaluate interpretation: did the proposed seeds
   express the query meaning? Keep these failures separate in the report.
3. Feed recorded plans into the same graph executor and renderer. Compare
   selected sources, relationship traces and model-visible passages. Use supplied
   plans as graph controls, never as substitutes for the natural-query test.
4. Evaluate construction of the semantic structure separately on initially
   unannotated histories. Report a system that recalls curated bindings but
   cannot create adequate bindings as incomplete.
5. Report per-case failures and distributions for latency, resources and repeated
   semantic outcomes. An aggregate score must not conceal systematic failure on
   old sources, ambiguity, revisions, or a particular subject area.

This is a design for a later isolated experiment, not a benchmark already run
or authorization to introduce a production interpreter. Candidate-specific
prompts must not include held-out answers or the expected source IDs.

## 5. Determinism, storage and authority

The charter already separates nondeterministic cognition from deterministic
handling of recorded cognition. This design applies that boundary to retrieval:

- **Interpretation rerun:** ask a model again. The result may change.
- **Selection replay:** consume the recorded, validated plan and other recorded
  learned-stage outputs against the same historical graph, policies and
  budgets. This is the deterministic target.
- **Projection rebuild:** reconstruct semantic and event graphs from accepted
  recorded inputs. It must not depend on getting the same annotations from a
  model again.

Replaying merely the final list of IDs demonstrates preservation, not replay of
the selection computation. The latter needs the intermediate inputs and policy
artifacts as well. Recomputing against today's revised ontology is a new
retrieval, not reproduction of the old turn.

The logical boundary is selected; physical placement remains open:

| Artifact class | Status and permitted consequence |
|---|---|
| Cognitive history | Recorded thoughts, reflections, commitments, revisions and other cognitive events, with their actual validation and promotion statuses preserved. |
| Durable operational replay record | Discovery outputs, query plans, learned ranking outputs, policy/snapshot references and execution budgets needed to reproduce the retrieval that occurred. Preservation grants no cognitive or belief status. |
| Rebuildable derived data | Indexes and caches that can actually be reconstructed from preserved inputs. Losing them may require rebuilding; it must not require inventing the prior interpretation. |

This does not require serializing every transient score or every intermediate
array. The artifact design must identify which nondeterministic outputs and
inputs must be retained and which values are reproducible, then demonstrate
selection replay. A digest identifies an artifact but cannot replace its
recoverable content. A rebuildable cache cannot be the sole copy of a required
nondeterministic result.

An operational record may physically share a ledger with cognitive events or
live in a durable sidecar; that selection is still open. Either design must
specify durability, export, retention, projection routing and loss behavior.
Operational artifacts must not become reflections, identity evidence or
semantic-indexing inputs merely through storage proximity or a shared event
kind. A later deliberate reflection on a retrieval failure is a distinct
cognitive act with explicit provenance; it does not reclassify the search trace.

On interpreter failure, incomplete indexing, invalid handles or a stale
projection, record the distinct state. Do not silently use lexical discovery
and label the turn semantic. Whether the product stops memory-dependent answer
generation or continues with explicitly limited context is an open product
decision. Neither behavior may claim that no relevant memory exists.

## 6. Acceptance contract

| Test | Required observation |
|---|---|
| Natural query, opaque concepts, zero shared wording | Real catalogue discovery exposes suitable meanings; the real interpreter selects valid seeds; the complete route supplies the intended historical source. |
| Independent discovery and interpretation | Omit the needed concept from a controlled discovery result and expose the discovery miss. Supply it in a second control and measure interpretation independently. An unpresented handle is rejected, even if it exists. |
| Explicit versus inferred referents | A supplied reply-to ID is traceable as mechanical input. “What was that lesson?” cannot silently become event 4127 or a concept seed upstream: any such mapping needs its recorded interpretation, inputs and validation outcome. Remove the artifact and the mapping cannot survive as an explicit reference; ambiguity remains visible. A recorded mapping still cannot bypass catalogue/seed checks or source-discovery provenance. |
| Supplied semantic seed | With interpretation controlled, typed concept traversal reaches the bound source. This isolates graph correctness from model quality. |
| Lexically similar, conceptually irrelevant distractor | The distractor is excluded by semantic discovery or, if independently eligible, ranks below the relevant source under a fixed budget. Check candidate traces and rendered evidence, not only a fluent answer. |
| Relationship removal and direction controls | With a fixed recorded plan and the sole admitted connecting edge, removal eliminates that path; reverse/unknown edges follow the selected policy. Do not require disappearance when another legitimate path remains. |
| Default-deny policy and ontology growth | New, unknown and unlisted reverse relation types do not expand discovery. Adding ontology edges without an explicit policy admission cannot make them traversable; missing policy never enables all edges. |
| Old and crowded bindings | The source remains discoverable after unrelated growth and many newer bindings to the same concept, under declared budgets. |
| Catalogue growth | The planner can discover the relevant concept outside a recent or previously shortlisted catalogue segment. |
| Missing and generic bindings | Coverage reports the gap; generic continuity bindings do not suppress historical interpretation work. |
| Production of semantic structure | From an isolated initially unannotated history, the selected annotation mechanism and governance produce the structure needed for later recall. Hand-authored graph fixtures alone do not pass this gate. |
| Revision, contradiction and commitment episodes | Recalled sources retain their authorship, temporal meaning, revision relationships and episode identity; current state is not fabricated from an old episode. |
| Unknown/ambiguous query and unavailable interpreter | Distinct outcomes are visible; no invented handles, silent lexical substitution or false absence claim. |
| Content beyond 300 characters | The relevant passage reaches model-visible evidence or the defined expansion step, with source provenance. |
| Restart, rebuild and replay | Recorded-plan selection and provenance agree across restart and incremental/full rebuild against the same snapshot; no model rerun is needed. |
| Invalid plan and unauthorized annotation | Invalid references and attempted graph mutation are rejected under the selected policy while the attempted output remains distinguishable from acceptance. |
| Annotation without authority | An admitted retrieval-only annotation can expose a source, with that status preserved, but repeated indexing and recall leave authoritative beliefs, identity, policies and commitments unchanged. |
| Operational artifacts without cognitive pollution | Preserving and replaying candidate lists, plans and scores does not add thoughts/reflections or alter cognitive projections and semantic coverage; derived-cache loss rebuilds from durable artifacts without a model rerun. |
| Ranking cannot rescue discovery | An omitted source remains absent from ranker output, even when a raw-history embedding would find it. Reject any returned ID outside the eligible set. Empty candidates cannot become successful recall through ranking. |
| Entry-point parity | Managed CLI, one-shot, MCP/Codex and alternate context builders cannot silently bypass required interpretation or downgrade retrieval. |

Model evaluation must include held-out paraphrases, multiple domains, negative
cases and measured repeated-run variability. Record expected sources and
relationships independently of generated answers. Human-reviewed expected
meaning and deterministic path checks serve different purposes; neither alone
proves semantic adequacy for all history.

### Worked acceptance example

Use the existing thought “Verify zirconium transducers before trusting
polarity” and the query “Lessons concerning instrumentation assumptions?”
The intended starting concept describes assumptions about measuring equipment;
the source's concept describes checking electrical orientation before relying
on a probe. Their handles remain opaque.

For the controlled graph test, explicitly configure the candidate test policy
to allow the recorded forward `requires` edge between those concepts. This is
a fixture rule, not adoption of a general meaning or traversal policy for
`requires`. Supply only the starting concept. The expected path is:

```text
recorded query interpretation
  -> meaning.a at its recorded definition version
  -> recorded forward requires edge
  -> meaning.b at its recorded definition version
  -> recorded source binding
  -> original thought
  -> explicitly related later reflections or commitment episodes, if present
```

Add a newer distractor: “The exhibition poster titled Zirconium Transducers
uses the word Polarity in its heading.” Bind it to concepts about poster design,
with no instrumentation relationship. Under the same constrained context
budget, prefer the actual lesson over the poster. Verify the expected meanings
and absence of a connecting path when constructing this fixture; shared words
alone neither establish nor disprove semantic relevance.

Remove the only connecting edge and replay the fixed starting plan: this route
must disappear. Restore it, add unrelated events and newer bindings, then rebuild:
the old lesson must remain eligible and meet the agreed recall criterion.
Finally run the natural-query test with the actual candidate interpreter. It
must discover an appropriate seed without the test supplying `meaning.a`.

If the answer describes a later commitment, verify that a recorded commitment
and its relationship were actually selected. An eloquent new commitment in the
answer does not establish retrieval of a historical obligation.

## 7. Contract decisions required for an implementation handoff

Resolve these in order, retaining independent contracts rather than collapsing
them into a choice of model:

| Contract | Boundary established by design review | Decision still required |
|---|---|---|
| Catalogue discovery | Semantic access across history; independently recorded candidates and coverage; no lexical gate or concealed recent catalogue. | Mechanism, versioned representations, coverage policy, budgets, offline/deployment constraints and measured acceptance thresholds. |
| Query interpreter | Interprets explicit discovered candidates; separate invocation if model-based; output cannot silently expand the candidate set. Inferred referents require recorded interpretation. | Interpreter/model, input/output schema including referent resolution, ambiguity handling and quality thresholds. |
| Relation policy | Default-deny by versioned type/direction/use rules; ontology events cannot grant execution permission. | Admitted relation table, revision/role/depth rules and policy-validation behavior. |
| Annotation authority | Retrieval usefulness never grants belief or adoption; provenance and status survive rendering. | Eligible sources, producer, retrieval admission, separately governed promotion rules and full-history migration. |
| Replay/storage boundary | Operational replay records stay operational; required nondeterministic results are durable; caches are truly rebuildable. | Artifact schema, physical ledger/sidecar placement, snapshot semantics, retention/export and loss behavior. |
| Ranking/failure behavior | Rank only admitted candidates; no raw-history rescue or false absence claim; renewed discovery is a separate trace. | Ranking policy, independent budgets, source expansion, stop-versus-limited-context behavior and acceptance thresholds. |

This is the boundary for later agents: implement the selected contracts, audit
all producers and consumers, and demonstrate the acceptance cases. Do not choose
unsettled policy while coding, rename lexical matching as semantics, replace
graph memory with raw similarity, or claim restoration from graph-only tests.
The user's request in this task is design, not permission for another production
patch. The boundaries above are frozen design requirements. Resolve and record
the six mechanism and policy choices empirically and individually before
handing the resulting specification to Muse for an implementation plan. The
architecture freeze is not authorization to start production implementation.

## 8. Audit of this design's implementation status

**Repository state:** `main`, `539f8930f8a87b5f2d7b76e7f88adde848402a5a`.
Existing README, MCP, packaging, Codex and report changes retained. This design
work changes the architecture document and documentation links only; no production edits or ledger
writes, commits or pushes.

**Claimed guarantee:** Proposed semantic and relational discovery of historical
thoughts without shared wording, with traceable and replayable selection.

**Actual mechanism:** Current runtime performs name/suffix query injection and
direct concept binding selection; it does not execute this specified route.

**Production paths:** `RuntimeLoop._run_turn_serialized`, CLI/one-shot and MCP
callers, and `context_builder.build_context` as another pipeline caller. All
must be considered when implementing the chosen contract.

**Validation paths:** Existing concept schemas and binding attribution are
starting audit surfaces. This document introduces no production query-plan or
referent-resolution validator.

**Bypass or degradation paths:** Existing direct seeds and lexical injection,
tail-limited indexing, generic-binding skips, hash-vector refinement and context
caps. Proposed planner shortlists, approximate search and provider failures also
need explicit handling before an implementation guarantee is possible.

**Preserved form:** Existing canonical sources and recorded concept/event
relationships. Durable operational preservation of the actual discovery and
interpretation outputs is required by the design; its schema and physical
storage remain undecided and unimplemented.

**Promoted form:** None introduced. Plan execution and annotation promotion
remain distinct contracts; neither grants identity or commitment authority.

**Integrity tier:** Proposed referential, relational and governance checks;
semantic adequacy requires evaluation and is not established by this document.

**Coverage status:** Intended route is not implemented. Every applicable
producer and consumer must be audited when contracts are selected.

**Enforcement status:** No new production enforcement. Existing structure
validation does not establish the proposed semantic guarantee.

**Strongest supported conclusion:** Architecture invariants and stage boundaries
are frozen pending six contract selections. Implementation and semantic repair
remain pending.

**Implementation evidence:** Current `pmm/runtime/loop.py`, `ctl_injector.py`,
`indexer.py`, `context_builder.py`, `pmm/retrieval/pipeline.py`,
`pmm/core/concept_graph.py` and `concept_schemas.py`; see the linked audit for
the recorded counterexamples and historical investigation.

**Relevant tests:** The existing zero-overlap and backfill counterexamples in
`experiments/semantic_retrieval_audit/`. Section 6 defines required acceptance,
not passing tests. The earlier 595-test baseline does not verify this design.

**Post-change verification:** Documentation links and whitespace checked;
production code unchanged by this task. No model evaluation or test-suite rerun
for this documentation-only change.

**Proposed changes:** Select the outstanding contracts before authorizing
implementation, then audit the complete lifecycle against them.
