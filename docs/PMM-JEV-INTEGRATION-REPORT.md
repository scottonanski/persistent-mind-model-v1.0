# Using Jev-style typed judgment within PMM

Report date: 2026-09-16, America/Edmonton.

**Recommendation:** Evaluate Jev as a separate service for narrow semantic judgments within PMM. Start with claim–evidence support assessment in shadow mode. Keep deterministic validation, canonical recording, and authority decisions in PMM. Expand into retrieval ranking and commitment review only after measuring the first task.

This report compares current TypeSafe documentation with the current PMM working tree. All integration designs below are proposals. No Jev integration was found in the searched runtime, adapters, dependencies, or README. No TypeSafe API calls were made and no PMM history was sent to TypeSafe.

## What Jev contributes

TypeSafe describes Jev as a model that evaluates supplied state against constrained questions. Its three primitives are:

| Primitive | Result | Example PMM question |
|---|---|---|
| Choice | A selected option and probability distribution | Does this evidence support, contradict, or leave this claim unresolved? |
| Score | A probability-weighted value over an ordered rubric | How directly relevant is this memory to the current question? |
| Noul | A probability-like yes/no value between 0 and 1 | Does this observation indicate that a commitment needs review? |

Choice and Score also return confidence. Jev does not generate conversational replies or explanations. It would complement PMM's existing generative model. These are documented capabilities, not independently measured capabilities in this checkout. [TypeSafe introduction](https://docs.typesafe.ai/introduction), [System One](https://docs.typesafe.ai/concepts/system-one), [API reference](https://docs.typesafe.ai/api).

The useful architectural pattern is broader than this vendor: a small, replaceable judgment interface can turn bounded semantic questions into recorded inputs to ordinary software decisions. PMM supplies the relevant history and relationships; the judgment model assesses a particular question about them; PMM determines what consequences that assessment may have.

## Where it fits in today's PMM

The normal turn runs retrieval, renders context, invokes a text-generation adapter, records the assistant response, and processes claims and other structured candidates. Claims that pass the current validator are recorded and automatically bound into the Concept Token Layer. The adapter contract is oriented around generated replies, so Jev needs a separate evaluation interface rather than simply becoming another `PMM_PROVIDER`. [Runtime retrieval and generation](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/loop.py:687), [claim processing](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/loop.py:1179), [adapter contract](/home/scott/Development/persistent-mind-model-v1.0/pmm/adapters/__init__.py:87).

Proposed flow:

```mermaid
flowchart TD
    A[PMM events, relationships, and current request] --> B[Deterministic checks and bounded evidence packet]
    B --> C[Jev-style typed assessment]
    C --> D[Recorded assessment and evaluation provenance]
    D --> E[Versioned PMM decision policy]
    E --> F[Continue, gather evidence, or request review]
    F --> G[Existing governed state-transition paths]
```

Recording a judgment establishes what the evaluator concluded from a particular input. It does not establish that the underlying claim is true. Likewise, recording a later interpretation should retain its relationship to the earlier event, assessment, and outcome.

## The most useful applications

### 1. Assess whether evidence supports a claim — first priority

PMM currently checks declared evidence IDs for existence and, in the managed turn, membership in the retrieval selection. It also checks specific claim types against ledger or mirror state. Those checks do not assess whether cited text warrants a natural-language interpretation. Evidence can be absent or empty, and unknown claim types pass with `ACCEPTED_UNKNOWN_TYPE`. [Current validator](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/validators.py:107).

Jev could evaluate a candidate claim alongside its source events and return a proposed relation such as `supports`, `contradicts`, `insufficient`, or `mixed`. PMM would still reject nonexistent IDs and invalid relationships deterministically before paying for that evaluation.

For example, suppose a source event says, “Use concise answers for this debugging session,” and an extracted claim says, “The user always prefers concise answers.” A semantic assessor could flag the unsupported expansion in scope even though the evidence ID is valid. This is an illustrative test case, not an observed Jev result.

TypeSafe has a directly relevant citation-checking example that separates ordinary quote matching from a model's assessment of contextual support. It is a useful implementation pattern; its small published example does not establish PMM-domain reliability. [Citation checking cookbook](https://docs.typesafe.ai/cookbooks/citation_check).

Initially, run this assessment after the normal turn in a separate evaluation harness. Record disagreements without affecting canonical claims. Making semantic review mandatory before a claim is promoted would be a later policy and implementation change. Attaching a check after the current claim append would not prevent that claim's recording or automatic concept binding.

### 2. Improve memory selection and evidence presentation

The current retrieval pipeline combines concept bindings, commitment threads and episodes, vector candidates, summaries, and graph expansion. It merges candidates through priority buckets and returns selection provenance. It already distinguishes current commitment episodes from specifically triggered historical episodes. [Retrieval pipeline](/home/scott/Development/persistent-mind-model-v1.0/pmm/retrieval/pipeline.py:91), [episode selection](/home/scott/Development/persistent-mind-model-v1.0/pmm/retrieval/pipeline.py:436).

A typed evaluator could score a bounded shortlist for direct relevance, whether an event changes an earlier interpretation, or whether it supplies missing context. TypeSafe documents a candidate reranking pattern, making this a plausible second experiment. [Reranking cookbook](https://docs.typesafe.ai/cookbooks/rerank_typesafe).

The integration should respect existing pinned context and episode boundaries. A high-scoring historical outcome must not silently become the current state of a reopened commitment. Rank discretionary candidates while retaining the deterministic relationships that explain their roles. An initial harness could compare alternative selections; production ranking would require exposing candidates before the final cap and recording the changed selection policy.

There is also a separate presentation issue: `_render_evidence` truncates each event to 300 characters. A relevant event can therefore be selected while its decisive detail is absent from that evidence block. Evaluate selection quality and rendered evidence coverage separately. A Jev assessment based on full source text must not be represented as proof that the conversational model saw that same text. [Evidence renderer](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/context_renderer.py:557).

### 3. Review commitment outcomes and later reinterpretations

PMM already has governed outcome, review, and reinterpretation protocols. Outcome validation links a candidate to an exact commitment episode, its authoritative close, existing evidence, and the managed assistant that emitted the candidate. Graph consumers check authority before forming the corresponding relationships. [Outcome validation](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/commitment_outcome.py:329), [graph consumption](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/meme_graph.py:198).

Jev could assess narrow questions about that material: whether the observation addresses the stated objective, whether later evidence conflicts with the recorded outcome, or whether a review overlooks an explicit qualification. Give it the episode's open event ID, not just a reusable commitment identifier, and distinguish evidence available at the original decision from evidence observed later.

The immediate output should be a review recommendation. It must not impersonate a managed assistant to satisfy an existing producer check, directly close a commitment, or manufacture a governed review. Introducing Jev as an authorized producer would require an explicit protocol and authority design.

This could make PMM more sensitive to differences between “closed” and “successfully fulfilled.” The current commitment impact heuristic counts closures of matching commitment text and combines that with graph structure; it is not a semantic assessment of fulfillment. Preserve that distinction when comparing a new outcome assessor with the existing heuristic. [Commitment evaluator](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/enhancements/commitment_evaluator.py:20).

### 4. Suggest concept bindings and reflection priorities

Jev could choose among existing concept candidates, assess whether two descriptions likely concern the same subject, or flag events that deserve reflection. These are useful ways to decide where PMM should spend further reasoning effort.

Use bounded choices with an explicit “none/insufficient” option. The documented primitives do not freely invent an ontology or produce reflective prose. PMM would generate the candidate set; Jev would evaluate it; a separate governed process would decide whether to bind or revise anything.

There is already a relevant separation in the background indexer: it records extracted suggestions as `claim_from_text`, rather than automatically turning them into canonical `claim` events. That is a useful conceptual precedent, although its existing payload and consumers are not a ready-made Jev assessment protocol. [Indexer](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/indexer.py:215).

Identity adoption is a particularly consequential consumer. Current code validates explicit proposal, anchor, ratification, subject, token, ordering, and origin relationships. A semantic assessment could inform review of a proposed identity change, but it cannot replace those relationships or grant itself adoption authority. [Identity adoption validator](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/identity_adoption.py:256).

## Design requirements for a useful integration

**A bounded evidence packet.** Supply the exact claim or question, source event IDs and content, relevant relationship roles, a ledger cutoff, and any omissions or truncations. Include the relevant relational neighborhood rather than an isolated sentence when the question depends on a revision or commitment episode. Jev accepts structured state, and all questions in a call see that same state. [State documentation](https://docs.typesafe.ai/concepts/state).

**Atomic questions with explicit uncertainty.** Ask separately about support, contradiction, relevance, and missing context. Questions evaluated independently in one call cannot depend on another answer from that call; dependent questions require another stage. Independent evaluation also does not imply statistically independent errors. Avoid treating several agreeing assessments as independent corroboration. [Question model](https://docs.typesafe.ai/primitives).

**A provider-neutral evaluation boundary.** Define a new interface returning typed assessments, model identity, usage, and transport status. Keep it separate from `generate_reply`. The same contract could later host another classifier or a constrained LLM baseline. TypeSafe's quick start documents a Python SDK requiring Python 3.10+, while PMM currently declares Python 3.9+ support; resolve that packaging mismatch before adding the SDK as a required dependency. [TypeSafe quick start](https://docs.typesafe.ai/introduction/quickstart), [PMM project metadata](/home/scott/Development/persistent-mind-model-v1.0/pyproject.toml:5).

**Explicit recording without accidental promotion.** For a future `semantic_assessment.v1` protocol, preserve the target, input snapshot or reconstructable source references, exact questions and rubrics, response distributions, model/version, policy version, timing, failures, and any resulting decision. This name is a proposal, not an existing event type. The ledger restricts event kinds, so durable integration needs deliberate schema and consumer work. A generic `reflection` is not a safe shortcut: existing consumers already interpret reflections. [Event-kind boundary](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/event_log.py:874).

**Replay from recorded results.** Reconstruction should consume the original assessment and decision, without making a fresh hosted-model call. A later reevaluation becomes another dated assessment linked to its predecessor. Pin a concrete model version where available; do not treat a moving `jev-latest` alias as reproducibility. Stored inputs and outputs establish operational lineage, not access to the model's internal reasoning.

**Thresholds fitted to PMM data.** TypeSafe confidence summarizes the shape of a returned distribution. It is not a demonstrated probability that a PMM claim is correct. Noul has no separate confidence field. Measure false support, false contradiction, abstention, and calibration on labeled PMM examples before selecting action thresholds. A concentrated but wrong answer remains possible. [Confidence documentation](https://docs.typesafe.ai/confidence).

**Explicit failure behavior.** Missing answers, malformed distributions, timeouts, and rate limits should produce `unavailable`, never a positive support verdict. In shadow mode the existing PMM path continues. If a later policy requires assessment before promotion, unavailable assessment must leave the candidate pending under that policy. Verify responses and preserve writer ownership around any runtime network call; PMM already checks ownership around its generative-model call. [Current ownership checks](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/loop.py:743).

**Measure total system cost.** Compare latency percentiles, request count, token usage, and downstream review/generation costs. A new assessment adds cost to today's path unless it avoids other work or improves outcomes enough to justify it. Vendor speed claims do not establish PMM latency. Confirm service limits and data retention terms before sending real history; use synthetic or explicitly approved material for the first API evaluation.

## One bounded first milestone

Build an offline **claim-support evaluation harness**. Do not begin by inserting Jev into the live turn or autonomous decision loop.

1. Create a labeled fixture set covering supported claims, contradiction, scoped preferences, missing context, absent evidence, quotation versus assertion, reopened commitments, and instructions embedded in source text. Include the renderer's truncation boundary.
2. Freeze the evidence packet and rubric for each case. Split calibration and held-out cases by conversation or episode to reduce leakage. Label support, contradiction, insufficiency, and mixed evidence explicitly.
3. Compare current deterministic checks, Jev, and an available constrained generative-model baseline. Evaluate the same material under the same labels. Check both full-source and actually-rendered evidence conditions.
4. Save requests and responses outside the production ledger for this first experiment. Report false-support rate, precision/recall by class, calibration, abstention coverage, disagreement cases, latency percentiles, and cost. Track omitted-evidence cases as coverage failures, rather than silently excluding them.
5. Verify that changing or disabling the shadow evaluator cannot alter canonical events, projections, retrieval selections, or commitment state. Test network failure and replay without network access.

Agree the acceptable false-support rate and coverage target before scoring the held-out set. The result should answer a falsifiable question: **does Jev detect semantically unsupported claims that pass PMM's structural checks, at an acceptable error rate and cost?**

Only a positive result would justify a second milestone for live advisory assessments. Mandatory semantic gating, memory reranking, and authority-bearing outcome review are separate decisions with separate validation needs.

## Audit record and verification

Repository state: `main`, HEAD `539f8930f8a87b5f2d7b76e7f88adde848402a5a`, with existing modifications to `README.md`, `pmm/runtime/mcp_server.py`, and `pyproject.toml`; existing untracked machine-cognition report, Codex CLI documentation, CLI implementation, and integration tests. The working tree was treated as authoritative. This report is the only file added by this task.

### Finding A: Existing claim validation does not establish semantic support

| Required field | Finding |
|---|---|
| Repository state | Working tree at the revision and dirty state above. |
| Claimed guarantee | Every canonical claim is semantically supported by its cited history. Investigated as a possible integration objective, not attributed to current project claims. |
| Actual mechanism | Declared evidence gets structure/existence checks; managed turns also enforce selected-event membership. Recognized claim types receive specific checks. |
| Production paths | `RuntimeLoop._extract_claims` → `validate_claim_detailed` → canonical claim append → automatic concept binding. Assistant history is recorded before this processing. |
| Validation paths | `_validate_evidence_references`, `validate_claim_detailed`, and separate formal evidence-designation validation. |
| Bypass or degradation paths | Evidence may be absent or empty; unknown types are accepted; the compatibility validator omits turn-selection membership; generic `EventLog.append(kind="claim")` does not call the claim validator. The indexer separately emits `claim_from_text` suggestions. |
| Preserved form | Original assistant content; rejected extracted claims receive validation-failure records in the managed turn. |
| Promoted form | Passing extracted claims become canonical `claim` events and receive concept bindings. Identity adoption is a further, distinct governed transition. |
| Integrity tier | Referential checks and limited state/role checks; semantic adequacy remains unresolved. |
| Coverage status | The managed extracted-claim path invokes the validator. Universal evidence-required or universal claim-validation coverage is not established; omission and direct append are weaker paths. |
| Enforcement status | Declared references are checked against ledger state and, when supplied by the caller, the selection. No semantic-support predicate is present. Unknown types receive no type-specific semantic enforcement. |
| Strongest supported conclusion | Structural/reference validation is partially enforced across paths; universal semantic support is not implemented. |
| Implementation evidence | `validators.py:107–206`, `loop.py:942–966,1179–1277`, `event_log.py:874–998`, `indexer.py:215–238`. |
| Relevant tests | Evidence-validation tests cover existing, empty, malformed, missing, and future IDs, and managed-turn rejection. They do not demonstrate semantic adequacy. |
| Post-change verification | Not applicable to runtime: no runtime changes. Existing focused tests were run as reported below. |
| Proposed changes | First measure a separate shadow assessor. Any mandatory promotion gate needs an explicit evidence policy and a complete producer/consumer audit. |

### Finding B: Recorded Jev assessments can inform PMM without acquiring authority

| Required field | Finding |
|---|---|
| Repository state | Same working tree as Finding A. No Jev integration found in the searched implementation surfaces. |
| Claimed guarantee | Assessment recording is reconstructable and cannot independently mutate authoritative identity, commitment, or concept state. |
| Actual mechanism | Proposed separate evaluation interface, assessment record, and explicit decision consumer; no such Jev-specific mechanism currently exists. |
| Production paths | Proposed offline harness first; future live producer and policy consumer require design. |
| Validation paths | Proposed response-schema checks, exact input references, versioned rubric, and existing governed transitions for any resulting mutation. |
| Bypass or degradation paths | Reusing a generic reflection or accepted unknown claim could activate existing consumers; an unrecorded live API dependency would undermine reconstruction; post-append assessment would not prevent prior promotion. |
| Preserved form | Proposed immutable assessment, input provenance, errors, and decision record. |
| Promoted form | None in the initial pilot. Future consequences require a separately defined policy and authorized transition. |
| Integrity tier | Proposed referential and governance integrity; semantic assessment remains probabilistic. |
| Coverage status | Not implemented. Must audit all event listeners, indexers, retrieval inclusion, counters, and replay consumers before claiming noninterference. |
| Enforcement status | Not implemented. Existing outcome/identity boundaries provide relevant constraints, not a ready-made assessment protocol. |
| Strongest supported conclusion | Proposed invariant, suitable for a bounded experiment. |
| Implementation evidence | `adapters/__init__.py:87`, `event_log.py:767–936`, `commitment_outcome.py:329`, `identity_adoption.py:256`, `meme_graph.py:198`. |
| Relevant tests | Existing outcome and episode tests distinguish registered relationships from forged or legacy records. New evaluator isolation and reconstruction tests are not yet present. |
| Post-change verification | Not requested for an implementation; no implementation was performed. |
| Proposed changes | The offline milestone above, followed only if warranted by measured results. |

Verification performed:

```text
.venv/bin/python -m pytest -q \
  pmm/tests/test_claim_evidence_validation.py \
  pmm/tests/test_commitment_outcome_v1.py \
  pmm/tests/test_commitment_episodes.py \
  tests/test_retrieval_pipeline.py \
  tests/test_context_renderer.py

40 passed in 0.30s
```

These tests corroborate exercised current PMM behavior. The full suite, live Jev behavior, account-specific model availability, calibration, pricing, latency, service limits, and data retention were not verified. No production ledger was opened for writing, and no implementation, dependency, commit, or push was made.
