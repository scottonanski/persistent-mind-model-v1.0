# Graph-Native Cognition Research — Foundation (R0)

**Branch:** `research/graph-native-cognition`
**Base:** `main` at `f7814dc86ed410b9745faa20fdd435890b63c36a` (verified remote HEAD)
**Classification:** Experimental research — non-production
**Worktree:** `/tmp/opencode/pmm-graph-native-cognition` (separate from dirty `main` checkout)
**Doctrine:** PMM development auditor invoked; `AGENTS.md`, `CONTRIBUTING.md`,
`docs/PMM-COGNITIVE-CHARTER.md`, `docs/PMM-SYSTEM-GUIDE.md` observed.
Current production code remains authoritative for production claims.

## Restrictions (binding for this branch until explicitly lifted)

- No modifications to production runtime code (`pmm/`, root docs, schemas, migrations).
- No migration or manipulation of existing persistent cognitive history / live ledgers.
- No database engine selection.
- No GitHub Actions changes, runs, or triggers.
- No pull request, no merge into `main`.
- No prototype implementation until this foundation document is reviewed.
- All work under `experiments/graph_native_cognition/` only.

Original `main` working tree (modified + untracked files) is preserved untouched
in `/home/scott/Development/persistent-mind-model-v1.0`.

## Research premise (conceptual, not a guarantee)

The MemeGraph becomes the canonical persistent cognitive structure. Each thought
constitutes a self-contained cognitive node encompassing its experience,
response, reflections, concepts, conclusions, commitments, and identity revisions.

- Nodes are locally self-contained but relationally interdependent.
- Interdependence is the mechanism of cognitive continuity, not merely retrieval.
- Identity is reconstructed from the accumulated network.

## Status taxonomy (must be preserved in all later docs)

1. **Philosophical premises** — orienting ideas from the originating thought
   experiment and Cognitive Charter. Never evidence of implementation.
2. **Architectural proposals** — candidate representations/mechanisms under study.
3. **Falsifiable guarantees** — narrow, testable claims with explicit falsifiers.
4. **Measured results** — synthetic, equivalent-workload evidence only. No
   production or live-history claims.

## Logical node model (proposal, R1 input)

One primary node per cognitive instance (interaction or autonomous cognition).
Sections independently identifiable; empty allowed; co-location ≠ authority.

- `header`: stable node ID, timestamp, integrity hash over immutable sections,
  searchable concept handles, indexable metadata (no full payload required).
- `experience`: initiating input + produced response, verbatim.
- `derivations`: reflections / interpretations / conclusions, each with sub-record ID.
- `commitments`: proposed/accepted obligations, each with sub-record ID.
- `identity`: proposals / ratifications / adoptions, each with sub-record ID.
- `governance`: validation results, provenance, authority per sub-record.
- `operational`: diagnostics / telemetry / failures — section-isolated, never
  promotable to cognitive state.
- `out_edges`: relationships asserted at creation, covered by creation hash.

## Logical edge model (proposal, R1 input)

Both granularities permitted; authority follows consequence, not proximity.

| Relationship | Addressing | Authority |
|---|---|---|
| experience influenced experience | Node → Node | evocative / navigational only |
| shares conceptual association | Node → Node | navigational only |
| reflection interprets experience | sub-record → Node | authority requires exact lineage |
| commitment arose from conclusion | sub-record → sub-record | authority requires exact IDs + role + order |
| commitment fulfilled / revised | exact sub-record refs | mandatory exact-lineage promotion checks |
| outcome / review / reinterpretation | exact sub-record refs | one exact outcome per closed episode; zero+ reviews; one `reinterprets` edge per event (existing R07/R08 semantics preserved as functional requirement) |

Whole-node linkage never suffices for fulfillment, revision, or adoption.

## Unresolved questions (must not be silently settled)

- Reference requirements per edge type; permitted roles, cardinalities, ordering.
- Concept/header population authority (model-declared vs runtime-derived vs fallback).
- Operational/cognitive isolation enforcement inside a shared node container.
- Autonomous (non-interaction) node shapes and required sections.
- Total order vs per-node causal lineage vs deterministic tie-breaker for
  concurrent writes. Current production total order (`AUTOINCREMENT` id +
  `prev_hash` chain + fencing) is the baseline to match or explicitly justify
  weakening.
- Index recoverability: indexes rebuildable from durable truth, never authoritative.
- Semantic discovery still unresolved by storage alone (frozen contracts #1–4, #6).
- Subset sufficiency: can governed identity be reconstructed from a relevant
  subset + bounded edge closure, or is full-network reconstruction required?

## Integrity requirements (functional; mechanism open)

Any candidate store must prove on every path, not by analogy to `EventLog`:

1. Writer authority / fencing (no silent shared authority).
2. Tamper-evident history for nodes **and** edge mutations (node hash alone insufficient).
3. Deterministic authoritative-state reconstruction from durable truth.
4. Recoverable indexes; crash recovery to a defined watermark; no half-promoted nodes;
   exactly-one terminal per interaction; durable rejection preservation.
5. Section-level provenance for retrieval (`node.subrecord`, not bare `node` where
   authority matters); operational records excluded from cognitive promotion.

A separate global hash-chained edge ledger is **not** mandated. Verifiable
relationship history is mandated. Per-node lineage, in-graph immutable edge
records, or another mechanism may satisfy it if all five properties are proven.

## Comparative experiments (proposal, R3–R5 input)

Three architectures, identical synthetic cognitive payloads and request workloads:

| Arm | Purpose |
|---|---|
| A. Current PMM | existing baseline as-is |
| B. Optimized event-centric PMM | better indexes, no unnecessary full replay — isolates indexing wins |
| C. Canonical turn-centric MemeGraph (logical) | new representation — isolates representation wins |

Graph is a logical data model; SQLite may host arm C. Engine undecided.

Measures (per arm, at 100 MB / 1 GB / 10 GB / 30 GB stages):
cold start, peak RAM, disk, bytes read per retrieval, traversal latency,
write latency, context reconstruction time, integrity verification, crash recovery.
Cognitive arm adds: lineage completeness (001→005-style chains without rewrite),
revision-trace precision, commitment→outcome→reinterpretation link integrity,
subset-vs-full identity convergence.

## Phases

- **R0 Foundation** (this doc): branch, premises, boundaries. No code.
- **R1 Data model**: node/edge schema draft + edge authority table.
- **R2 Integrity**: persistence / governance / history guarantees; ordering decision.
- **R3 Prototype**: isolated synthetic representations only.
- **R4 Scalability**: three-way measurements on equivalent workloads.
- **R5 Cognitive continuity**: selective identity reconstruction + relational lineage.
- **R6 Assessment**: adoption decision. No migration authorized in this branch.

## Working proposition

> The Persistent Mind Model may be more naturally represented as a canonical
> network of interdependent, self-contained cognitive nodes, where each node
> preserves an instance of cognition and its relationships to preceding
> cognition. Persistent identity is reconstructed through the accumulated
> network rather than through multiple derived representations of fragmented
> historical events.

Philosophical intent + architectural simplification hypothesis. Neither
performance nor cognitive advantage demonstrated. Existing implementation does
not predetermine the outcome; it sets the guarantee bar the candidate must meet.
