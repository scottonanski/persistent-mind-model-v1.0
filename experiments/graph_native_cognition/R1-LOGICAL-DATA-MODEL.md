# R1 — Logical Data Model Research

**Branch:** `research/graph-native-cognition` | **Phase:** R1 (proposal, no implementation)
**Extends:** `experiments/graph_native_cognition/RESEARCH-FOUNDATION.md` (R0, `5bdaeca`)
**Constraints:** No production changes, no engine selection, no migration,
no prototype, no PR/merge. Synthetic reasoning only.

## 1. What a cognitive instance must contain

A complete instance is the smallest unit from which lineage can be
reconstructed without consulting an external ledger. Proposal (candidate,
not settled):

- **Identity of the instance:** stable `node_id` (recommend: content-hash of
  immutable core + tie-breaker for concurrent autonomous writes; alternative:
  ULID/UUID — see §7), author class (interaction-driven vs autonomous, see §4),
  wall-clock + causal parents.
- **Experience:** initiating stimulus + produced response, verbatim. Either may
  be empty (autonomous reflection has no new external stimulus; interrupted
  turns have stimulus but failure instead of response — cf. current
  `terminal_outcome.v1` exactly-one rule).
- **Derivations:** reflections / interpretations / conclusions arising in this
  instance, each addressable (`node.sub`).
- **Concept work performed here:** new definitions, aliases, relations,
  bindings asserted by this instance (full records live here; see §2).
- **Normative effects proposed here:** commitments opened/closed, outcomes,
  reviews, reinterpretations, identity proposals/ratifications — as
  **proposals with provenance**, authoritative only when edge/section
  validators admit them (§6).
- **Governance:** per-sub-record validation results, provenance, authority.
- **Operational:** diagnostics / telemetry / retrieval record for this instance —
  section-isolated, never promotable.
- **Out-edges asserted at creation:** covered by the creation integrity hash.

Completeness test: given node + resolvable edge targets, a later reader can
tell what happened, what was claimed, what was validated, and what remained
proposal — without re-running the LLM.

## 2. Concepts: handles in the header, full records in a section (addresses R0 note)

R0 put “searchable concepts” in the header but left full definitions implicit.
Proposed resolution:

- **Header:** concept *handles* only (canonical tokens + kinds + version
  pointers). Small, indexable, sufficient for candidate location without
  loading bodies.
- **`concepts` section (new, explicit):** full `concept_define` equivalents
  (token, kind, definition, attributes, version, `concept_id`, `supersedes`),
  plus aliases, `concept_relate` assertions, and bindings asserted here.
  Mirrors current `pmm/core/concept_schemas.py:31-100` field discipline and
  `ConceptGraph` history tracking (`pmm/core/concept_graph.py:24-56`),
  but scoped to “what this thought asserted.”
- **Revision rule (unresolved, R2):** a node never mutates another node’s
  definition. Revision = new definition record in a later node with
  `supersedes → concept_id`, plus a governed edge. Current supersession gaps
  (ordering, same-token history, cycle safety — see roadmap) become edge/section
  validation rules, not silent overwrites.
- **Dedup consideration:** popular definitions will be referenced, not
  re-embedded, by most nodes; only the defining/revising node embeds the full
  record. Header handles + content-addressed definition IDs keep locality
  without N× duplication (§7, Option B).

## 3. Relationships: both levels, authority by consequence

- `influenced_by` / `shares_concept` — Node→Node, navigational/evocative only.
- `interprets` / `reinterprets` — sub-record→Node or sub-record chain; authority
  only with exact outcome/review lineage (current R07/R08 + reinterpretation
  exactness preserved functionally).
- `arose_from` / `fulfills` / `revises` / `adopts` — sub-record→sub-record;
  exact IDs + kind + order + episode/token scope required to promote.
- Whole-node edges change *significance* (what the past means now); exact edges
  change *state* (obligation, adoption, outcome standing). A later thought alters
  significance by adding itself + edges, never by editing the earlier node.

## 4. Autonomous vs interaction-driven cognition

Same node shape, different required sections:

- **Interaction-driven:** `experience` required (stimulus + response or explicit
  failure); derivations/concepts/normative sections optional.
- **Autonomous:** `experience.stimulus` may be absent (scheduler tick,
  maintenance, meditation, lifetime compression); must still carry
  `trigger` (what caused it: schedule, prior node, system condition) and
  is subject to the same governance/operational isolation. Consumers must not
  assume `experience` present.
- **Interrupted:** stimulus preserved durably before generation; failure recorded
  as terminal status, never as response; exactly-one terminal per interaction
  (functional equivalent of current `_recover_latest_interrupted_turn` +
  `idx_terminal_outcome_v1`).

## 5. Identity reconstruction (including the subset question)

Identity = reconstructable state over the network, not a field in a node:

```
instance → interpretation → counter-interpretation → proposal →
anchor/commitment → outcome → review → reinterpretation → revised self-model
```

- R0’s open question stands: full-network vs relevant-subset reconstruction.
  Testable form: does subset S (concept-seeded + episode-bounded + N-hop edge
  closure) converge to the same governed adoptions/obligations as full-graph
  reconstruction? If yes for governed transitions, selective activation scales
  (100s of GB durable, small active set). If no, subset retrieval is lossy for
  authority, not just recall.
- Latest identity declaration is evidence, never verdict. Recurrence without
  lineage is not adoption (existing R06 principle retained functionally).

## 6. Authority boundaries (anti-collapse rule)

Physical co-location must not become semantic conflation. Proposed invariant
for R2 to enforce:

> Package membership, section presence, header indexing, or whole-node linkage
> never promotes. Only a named validator admitting a specific sub-record through
> an exact, role-checked edge promotes.

Concretely: a commitment stored beside a reflection is inert until its
open/close/outcome validators admit it; a rejected identity proposal stored
beside an accepted conclusion remains rejected history; operational sections
are invisible to cognitive projections by access rule, not by convention.

## 7. Competing representations (do not settle in R1)

- **A. Fat node:** embed everything per node. Best locality, worst duplication,
  heaviest selective-load cost when only one sub-record matters.
- **B. Thin node + content-addressed sections (recommended for R2):** header +
  small inline core; large/rarely-needed bodies (full definitions, verbatim
  payloads, telemetry) referenced by hash, co-located logically but loadable
  independently. Preserves “one node per thought” logically while allowing
  partial hydration physically. Deduplicates repeated definitions.
- **C. Node-as-view over grouped events:** keep per-effect records, add a
  turn-cluster index. Least change, but recreates current fragmentation with a
  new index — fails the “don’t rebuild the old architecture under new names” test
  unless the cluster, not the fragments, becomes canonical with section-level
  authority.

Decision deferred to R2 with ordering/integrity implications; B is the current
lean because it alone satisfies header-only indexing + partial hydration +
  dedup without abandoning node-as-unit.

## 8. Duplication / re-creation risks

- Re-embedding shared definitions per node → solve by reference + defining-node
  embeds (B).
- Rebuilding Mirror/MemeGraph/ConceptGraph inside the new store under new names
  → forbidden unless each proves non-redundant; functional guarantees transfer,
  implementations do not.
- Header-index drift (indexed handles disagree with bodies) → header derivation
  must be deterministic + verifiable, never hand-written.
- Whole-node edges used for fulfillment/adoption → blocked by §6; include a
  false-role test (valid IDs, wrong role must not promote).

## 9. Unresolved questions for R2

Ordering/lineage mechanism (global sequence vs per-node causal + tie-breaker);
sub-record ID scheme (content-hash vs `node:section:counter`); header derivation
and drift detection; concept revision ordering/cycle rules; autonomous trigger
taxonomy; subset-sufficiency criteria and convergence metric; edge-mutation
record placement (in-graph immutable records vs side log) proving tamper-evidence,
total order (if retained), fencing, idempotency, and deterministic reconstruction.

## 10. R1 deliverable status

Proposals + alternatives + trade-offs above; **no decisions settled, no
measurements claimed, no engine chosen**. Next: R2 integrity/governance rules
before any prototype. Note: research worktree remains under `/tmp/opencode/`;
relocate to permanent storage before R3 uncommitted experimental work.
