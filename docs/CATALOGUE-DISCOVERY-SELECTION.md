# Catalogue discovery — contract selection record

**Date:** 2026-11-12  
**Status:** Selection in progress; no discovery mechanism or model selected.
No implementation authorization. The [frozen architecture](SEMANTIC-RETRIEVAL-ARCHITECTURE.md)
is unchanged. This record concerns the first of its six contract choices.

## Decision to make

Specify the properties by which a query exposes potentially relevant, versioned
concept meanings to the interpreter across the full catalogue. The contract must
define representation requirements, candidate admission, coverage semantics,
provenance, replay artifacts, budget/failure behavior and acceptance evidence.
Concrete mechanisms are assessed against those properties.

Discovery produces an inspectable candidate set. It does not interpret that set
on behalf of the next stage, assign relation traversal permissions, construct
missing ontology, promote annotations or select raw ledger evidence directly.

## Measured repository and ledger baseline

On `main` at `539f8930f8a87b5f2d7b76e7f88adde848402a5a`, the repository-default
ledger and configured PMM MCP database path both identify
`.data/pmmdb/pmm.db`. The measurements below describe that ledger at event
watermark **1891**, not every PMM database or a historical last-working version.

| Measurement | Observed value |
|---|---:|
| Ledger events | 1,891 |
| Canonical `concept_define` events | 0 |
| Canonical `concept_relate` events | 0 |
| Current projected concept definitions | 0 |
| All recorded projected definition versions | 0 |
| Projected concept-to-concept edges | 0 |
| Projected aliases | 0 |
| `concept_bind_event` events | 82 |
| Projected concept/source binding pairs | 82 |
| Distinct bound source events | 52 |
| Bound handles without a projected definition | 13 |
| Projected concept/thread binding pairs | 0 |
| Events with nonempty `meta.concept_ops` | 0 |

Method: use `EventLog(..., mode="reader")`, which opens SQLite with `mode=ro`;
start an explicit read transaction; read the ledger and rebuild ConceptGraph
in memory. Independently count canonical event kinds and nonempty
`meta.concept_ops`. Both reads observed watermark 1891. No model was invoked and
no ledger event was written. Only aggregate results are recorded here.

The full projection and underlying kind counts agree: this is not merely
`all_tokens()` displaying a clipped catalogue. It does not establish why the
definitions were absent, that no thought expressed relevant meaning in its
text, that another ledger has the same contents, or that PMM never had a working
semantic catalogue. Concept-operation-shaped text was not semantically mined
from historical utterances in this measurement.

**Consequence for selection:** this ledger currently has no recorded concept
definitions over which to measure semantic catalogue discovery. The 13 bound
handles are not substitutes for definitions. Deriving their meanings from token
names or their source text would be annotation work, not a neutral benchmark
setup. Do not silently perform that work or authorize production backfill here.

The live ledger is useful as an empty/incomplete-catalogue failure case. Compare
candidate discovery mechanisms using an explicitly curated, isolated catalogue;
later production acceptance still requires actual semantic coverage under the
separately selected annotation lifecycle. Curated success cannot certify that
coverage or production semantic recall.

## Constraints inherited from the frozen architecture

- Every versioned meaning admitted to the discovery catalogue remains eligible
  regardless of age. The treatment of revised definitions must be explicit;
  selecting only current versions cannot quietly erase access to historical
  meanings.
- Candidate generation cannot require query/token wording overlap. Token names
  must be replaceable with opaque handles for evaluation.
- Catalogue access, candidate limits, coverage gaps and budget exhaustion are
  observable. A full index is not proof of adequate semantic recall.
- Mechanically explicit references and recorded inferred referents retain the
  frozen referent-resolution boundary. Discovery cannot resolve discourse
  references through a hidden historical-source lookup.
- The interpreter receives a fixed recorded candidate set and cannot silently
  expand it. Discovery is evaluated independently of that interpretation.
- Learned discovery outputs required for replay are preserved operationally.
  They do not become cognitive events or semantic authority.

## Selected contract boundary: deployment-agnostic discovery

Catalogue discovery must be deployment-agnostic. PMM must not architecturally
require or prohibit a remote service. A conforming implementation may be local
or remote, provided it satisfies the same semantic, provenance, replay, coverage
and failure contracts. Deployment choice is an implementation concern, not a
cognitive invariant.

The earlier offline-versus-remote question was at the wrong level and is
withdrawn as a contract prerequisite. A particular deployment may impose input
exposure, availability, hardware or operating-cost constraints. Those belong in
its implementation profile and empirical measurements, not the definition of
PMM or a universal discovery requirement. The configured answer-generation
provider does not settle this discovery contract.

Likewise, replay must consume the preserved discovery result; it must not
depend on continued availability of the original local runtime or remote
service. Fresh discovery availability and replayability are separate properties.
An unavailable local model and an unavailable remote provider must both report
the appropriate failure state without substituting lexical/raw-history recall.

No raw history or concept definitions have been sent to an external model in
this selection work. The architectural allowance for remote implementations is
not authorization to send this ledger to an external service.

## Proposed catalogue-discovery conformance contract

These requirements apply equally to every deployment. They operationalize the
frozen architecture; they do not choose a model, provider, index library or
annotation policy. The deployment-agnostic boundary above is selected; the
remaining detailed contract is presented for selection, not claimed implemented.

| Property | Required observable behavior | Evidence needed |
|---|---|---|
| Meaning-based access | Expose suitable concept meanings for queries without shared source/token wording; opaque handles remain usable. | Independently reviewed held-out semantic cases, including attractive lexical distractors. |
| Historical eligibility | Search the eligible versioned catalogue across its historical extent; recency cannot silently define membership. | Catalogue membership/coverage tied to a historical view; old meanings and catalogue-growth tests. |
| Explicit representation | Candidate handles identify recorded definition versions and recoverable meaning descriptions; missing definitions are coverage gaps, not invitations to infer meanings from names. | Version/source references and missing-definition accounting. |
| Separate stage output | Supply a fixed candidate set and discovery status before interpretation; discovery does not emit an answer or secretly select historical evidence. | Recorded discovery output used unchanged as interpreter input. |
| Declared inputs | Identify the query, mechanically explicit references and any validated recorded inferred-referent result. | Input provenance and the frozen coreference-boundary test. |
| Coverage versus relevance | Distinguish indexed membership, searched extent, candidate admission and semantic quality. A fully populated index cannot certify semantic adequacy. | Coverage manifest or equivalent reconstructable record, exhaustion reporting and separate recall measurements. |
| Replay preservation | Preserve actual learned/approximate outputs and the inputs/versions needed to reproduce downstream selection. | Replay without reinvoking the discovery implementation; operational artifacts remain separate from cognition. |
| Bounded operation | Report applied candidate/work limits and exhausted stages; a bounded candidate set cannot be presented as proof of exhaustive recall. | Controlled budget-exhaustion and crowded-catalogue tests. |
| Failure honesty | Distinguish missing/incomplete catalogue, unavailable implementation, invalid result, exhausted search and no relevant candidates found. No state silently enables lexical or raw-history fallback. | Failure injection and checks that absence of output does not become a claim of absent memory. |
| Authority isolation | Exposing a candidate creates no concept definition, binding, relation permission or cognitive adoption. | Before/after state checks and tests of attempted unauthorized mutation. |
| Deployment equivalence | Local and remote implementations obey the same observable contracts; placement conveys no semantic or governance guarantee. | Run the same conformance cases against each evaluated implementation, with deployment conditions reported separately. |

Historical eligibility is not a promise to return every concept on each query.
The contract needs full-scope access and explicit bounded-search outcomes;
semantic recall is measured at specified candidate budgets. Numeric quality
thresholds must be agreed before acceptance, not inferred from deployment mode.

## Candidate comparison to perform

These are candidate mechanisms and controls, not selected implementations or
measured performance claims. Any concrete model/deployment profile used in an
experiment is an evaluation condition, not part of PMM's cognitive definition.

| Candidate | What the discovery stage does | Main question to measure |
|---|---|---|
| Complete-catalogue exposure control | Exposes every eligible versioned definition when the isolated catalogue fits the evaluation budget; performs no relevance filtering. | Establishes an omission-free control for small catalogues and measures the actual size limit. It is not an assumed scalable production choice. |
| Learned representations of concept meanings with exhaustive scoring | Scores the query against every eligible concept representation and emits bounded candidate handles and their recorded definitions. | Does the learned representation expose the right meanings without lexical overlap, and what are recall, cost and resource use as catalogue size grows? |
| Explicit model-based catalogue screening | Screens identified catalogue portions for possible relevance in discovery-only invocations, then records the combined candidate set before a separate interpreter invocation. | Can it maintain coverage, ambiguity handling and consistent admission across partitions within measured cost and latency? No hidden recent-only partition or answer interpretation is allowed. |

An approximate index is a possible later execution variant of learned concept
discovery, not an automatic first choice. If evaluated, compare its candidate
losses and resource behavior against exhaustive scoring with the same fixed
representations. Otherwise representation quality and index omissions become
confounded. Semantic navigation through catalogue structure would likewise
need an explicit policy and coverage argument; it must not assume unselected
relation meanings to make discovery work.

## Measurement protocol before choosing

1. Specify isolated catalogue records with opaque handles, versioned meanings,
   definition provenance, revisions and deliberately confusing concepts. Keep
   construction separate from canonical production annotation. Do not generate
   expected answers from the candidate being evaluated.
2. Freeze held-out queries and independently reviewed acceptable concept sets.
   Include zero-overlap paraphrases, ambiguity, irrelevant wording matches,
   no-relevant-concept cases, old meanings and catalogue growth. Distinguish
   several acceptable alternatives from cases requiring several meanings.
3. Measure discovery alone at stated candidate budgets. Record whether at
   least one appropriate alternative was exposed and whether all required
   meanings were exposed. Report candidate count, precision, omissions and
   failure/exhaustion status; do not substitute a fluent final answer.
4. Separate empty-catalogue behavior from learned quality. Use the observed live
   baseline as a coverage-failure case, not a zero-cost performance success.
5. Measure actual serialized input/model-token counts where applicable,
   catalogue preparation/update costs, per-query latency distributions, memory
   and deployment cost. Specify hardware, model/version, catalogue size,
   representation inputs, candidate budget and warm/cold conditions.
6. Repeat learned or approximate stages to expose variation. Save the actual
   candidate outputs and required inputs for later interpreter comparison and
   replay; do not force reproducibility by silently changing what is measured.
7. Set pass/fail semantic-quality thresholds before accepting a mechanism and
   operational thresholds for each concrete evaluation profile before comparing
   implementations.
   The mandatory architectural cases cannot be traded away for a better average
   score. The adopted protocol below sets corpus v2 quality thresholds.
   Production resource thresholds remain unselected.

## Frozen isolated corpora v1 and v2

The [catalogue discovery corpus](../experiments/catalogue_discovery_corpus/v1/README.md)
contains 52 definition versions across 48 opaque concepts, 36 queries, three
catalogue profiles, four authored relationships and three fixture-only graph
controls. Its definitions, fictional thoughts and labels are intentionally
authored fixtures; none were manufactured in the live ledger.

A [fresh-context blind review](../experiments/catalogue_discovery_corpus/review-v1/README.md)
compared all 36 cases with v1. It used the same model family, so it did not by
itself establish independent human ground truth. The user
[adjudicated the eight disputed cases](../experiments/catalogue_discovery_corpus/review-v1/HUMAN-ADJUDICATION.md),
selecting four meaning-group changes. Those are published in frozen
[corpus v2](../experiments/catalogue_discovery_corpus/v2/README.md). V1 remains
unchanged.

The inputs and answer oracle are separate. Nine queries have verified literal
word disjointness across 11 declared query/definition/source pairings. Revision,
ambiguity, lexical distractor, small/crowded catalogue, no-match, unresolved
referent and empty-catalogue cases are included. The 52-definition crowded
profile is not a claim of production-scale performance.

The [manifest](../experiments/catalogue_discovery_corpus/v1/manifest.json) freezes
the artifacts. Its SHA-256 is
`344a53d53e7272bdb8c380e697b72c226071c3bc8989b5a7907c406fa7b30ab0`.
Corrections require another corpus version rather than tuning v1 labels to a
mechanism's results. The three calibration and 33 evaluation queries form a
procedural holdout, not a secret or independently administered test.

V2 reuses the catalogue, profiles, queries and graph **byte-for-byte**, along
with 32 unchanged labels. Its manifest SHA-256 is
`6bd40e2e68e020e252a36c722a1f43c1af10e616838da56097f9d6e864cf01a1`.
The [revision validation](../experiments/catalogue_discovery_corpus/validation-v2.json)
records the exact four-row delta and two mechanically dependent zero-overlap
check removals. Other definitions and labels remain authored fixture material;
human decisions on eight cases do not certify the whole corpus as semantic
ground truth.

[Integrity results](../experiments/catalogue_discovery_corpus/validation-v1.json)
record successful verification and five rejected corrupt-copy cases. These
check frozen bytes, references, input/oracle boundaries, claimed overlap and
fixture control consistency. They do not establish semantic-label correctness,
discovery quality, production graph behavior or annotation capability.

## Candidate evidence and next comparison

The [adopted v2 protocol](../claude-review/evaluation-protocol-v1.md) defines
structural checks, quality thresholds and repeated-run requirements. No
mechanism has qualified for further evaluation under it.

| Mechanism | Saved observation |
| --- | --- |
| [BM25 reference](../claude-review/discovery_eval/runs/bm25_reference.report.md) | Both runs missed all nine zero-overlap questions. The word-matching reference is ineligible as a PMM discovery mechanism. |
| [Exact EmbeddingGemma](../claude-review/discovery_eval/runs/embeddinggemma_exact.report.md) | Both runs covered 27/27 at k=5 and k=10 and 9/9 zero-overlap cases. The calibration reading of q-018 ranked sixth, so it missed the ambiguity gate at k=3 and k=5. |
| [Gemma with numbered choices](../claude-review/discovery_eval/runs/diagnostics/gemma4_numbered_q018_k5.result.json) | One evaluation-informed q-018 diagnostic returned four valid choices, including all three expected readings. Replay matched. Elapsed script time was 91.3 seconds. |

The [fresh diagnostic packet](../experiments/catalogue_discovery_diagnostic/README.md)
uses two new ambiguity cases, a fixed catalogue, a separate oracle from a
fresh-context review, and a five-minute total cap. Its preflight found both
original registered model builds absent. A [separate local Gemma diagnostic](../experiments/catalogue_discovery_diagnostic_results/2026-11-12-gemma4-local/README.md)
used an installed build with the numbered-choice adapter. It recovered 4/4
reviewed readings on the seal question and 3/4 on the key question in 22.6
seconds total. It missed the database-key reading. Both outputs validated
and replayed. This is a two-case diagnostic for one build with provisional
labels.

A separate [managed-turn reproduction](../experiments/semantic_retrieval_audit/reproduce_prompt_boundary.py)
reopens a file-backed synthetic ledger in fresh processes after 750 unrelated
events. The original source, binding, and typed edge survive. The normal
paraphrase and the related concept ID both miss the source. The exact bound
ID reaches the beginning of the source, and the exact result beyond 300
characters is absent from the prompt. This fixture recorded 17 full-ledger
reads at startup and 10 during each turn. It uses a capture adapter, so those
observations concern the runtime and the assembled prompt.

## Selection output and next boundary

The eventual contract decision must record eligible versioned representations;
candidate-set semantics; coverage and missing-definition behavior; budget and
failure obligations; operational information to hand to replay/storage design;
and the frozen corpus, measured evidence and quality thresholds supporting its
selection. It must preserve the deployment-agnostic boundary.

Record evaluated mechanisms/models and their resource, provider and deployment
conditions separately as implementation evidence. Selecting a reference
implementation does not make its placement or model identity part of PMM, nor
exclude another implementation that satisfies the same contract.

Then evaluate the query interpreter against recorded discovery outputs. Leave
relation policy, annotation authority, physical replay/storage design and
ranking/failure selection for their agreed sequence. A missing production
catalogue is a prerequisite to track, not permission to reorder the decisions
or let discovery invent beliefs during a benchmark.

## Audit finding

**Repository state:** Baseline commit above; pre-existing README, MCP, packaging,
Codex, audit and architecture work retained. Selection work adds this record
and isolated corpus/verification artifacts. Frozen architecture and production
code are unchanged.

**Claimed guarantee:** Catalogue discovery exposes semantically relevant
versioned concepts across history without wording dependence. This is a required
future contract, not an implemented claim.

**Actual mechanism:** Current `ConceptGraph.all_tokens()` returns projected
defined concepts; the inspected ledger has none. Existing source bindings do
not supply missing definition content.

**Production paths:** Managed runtime query injection and subsequent retrieval;
definition production through concept operations and graph projection.

**Validation paths:** Existing concept schemas/compiler and projection handlers
are implementation evidence, not a semantic discovery validator. No new
validation mechanism is introduced.

**Bypass or degradation paths:** Treating handles as meanings, inferring missing
definitions silently, presenting curated data as live coverage, truncating the
catalogue by recency, or using lexical candidate generation.

**Preserved form:** Existing ledger events remained unchanged. Aggregate
measurements are recorded above; no historical thought content is copied here.

**Promoted form:** None. No semantic annotations, beliefs or commitments created.

**Integrity tier:** Observed structural catalogue coverage in the live-ledger
baseline. Candidate quality and timings above describe isolated fixtures.

**Coverage status:** The measured ledger has zero definition events and zero
concept-relation events. This is scoped to that ledger and watermark.

**Enforcement status:** No new production enforcement. Frozen boundaries govern
the pending selection; they are not claims about existing runtime behavior.

**Strongest supported conclusion:** Catalogue selection can proceed on isolated
meaning fixtures, but the inspected live ledger cannot yet establish production
discovery quality because it lacks recorded concept definitions.

**Implementation evidence:** `pmm/core/concept_graph.py` definition/history
projection and `all_tokens`; `pmm/core/concept_ops_compiler.py`; reader mode in
`pmm/core/event_log.py`; the repository-default and configured MCP database path.

**Relevant tests:** Corpus verification and five rejected corrupt-copy cases,
saved v2 results, and the isolated managed-turn reproduction linked above.

**Post-change verification:** Documentation links and whitespace checked;
production diff unchanged. No full-suite rerun for this documentation,
read-only measurement and isolated fixture task.

**Proposed changes:** Resolve the evaluation environment, compare discovery
behavior on fresh ambiguity cases, and record the contract choice on qualifying
evidence before proceeding to interpreter selection.
