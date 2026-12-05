# Persistent Mind Model V1 — AI collaborator handoff

**Checkpoint: 2026-10-13.** Read this before proposing changes. This is a handoff for the semantic-memory work, not authorization to implement the frozen design or a claim that it already works.

## What we are trying to accomplish

PMM is an architecture for an LLM system with durable, relational cognitive continuity. It should preserve thoughts and experiences, connect them to later reflections and revisions, reason about its developing history, form commitments, and connect those commitments to later action and outcomes. It should be able to reconstruct how an interpretation developed without overwriting the original history.

The central requirement is **semantic historical access**. A relevant thought must remain discoverable through meaning and recorded relationships even when the current question uses different words and the source is old. For example, a thought about verifying zirconium transducer polarity can matter to a later question about instrumentation assumptions. Concept handles identify meanings and source pointers; their spelling must not gate remembering.

The intended responsibility split is canonical ledger → rebuildable snapshots/projections → ConceptGraph meanings and concept relationships plus MemeGraph event/episode relationships → context selection that follows pointers to original sources → model reasoning. The finite prompt budget controls what is presented on this turn; it must not define the lifetime of eligible memory. Retrieval and interpretation do not automatically confer belief, identity, policy, or commitment authority.

## What went wrong, and what the evidence establishes

The user reported PMM apparently seeing only a recent window of roughly 300 entries. The audit did not prove one literal 300-event cutoff. It established that the normal query route lacks semantic query-to-concept interpretation and that retrieval does not traverse stored ConceptGraph relationships for discovery. The generation model runs after retrieval, too late to repair those omissions. Recent-tail indexing, generic bindings that suppress backfill, recency-first candidate caps, hashed-word vectors, and source clipping add further restrictions.

An in-memory counterexample preserves an old source under `meaning.b` and a recorded `meaning.a --requires--> meaning.b` edge. Natural query injection and explicitly seeding `meaning.a` both miss the source; seeding `meaning.b` retrieves it. The result is unchanged after 750 unrelated events. This demonstrates a missing route while preserving the source and edge. It does not choose production relation semantics or prove a general interpreter.

An attempted lexical pointer-index repair was withdrawn. Its tests could pass while changing the mechanism of remembering. Do not revive lexical fallback as the ordinary memory route or treat raw-history embedding similarity as the complete PMM architecture. The inspected history has not identified a verified last-working unrestricted semantic revision or established who caused the failure.

## Read in this order

1. [AGENTS.md](AGENTS.md), then the required [PMM development auditor skill](.agents/skills/pmm-development-auditor/SKILL.md) and its routed references. Current working-tree code outranks architectural prose and passing tests.
2. [Cognitive Charter](docs/PMM-COGNITIVE-CHARTER.md).
3. [September 22 progress report](2026-09-22-PMM-SEMANTIC-MEMORY-PROGRESS-REPORT.md), for the full sequence and evidence limits.
4. [Semantic retrieval audit](docs/SEMANTIC-RETRIEVAL-AUDIT.md), including the current-path diagnosis and historical revisions; [reproduction](experiments/semantic_retrieval_audit/reproduce.py).
5. [Frozen semantic retrieval architecture](docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md). Preserve its invariants and stage boundaries.
6. [Catalogue discovery selection record](docs/CATALOGUE-DISCOVERY-SELECTION.md).
7. [Corpus v2 instructions](experiments/catalogue_discovery_corpus/v2/README.md), [blind-review limits](experiments/catalogue_discovery_corpus/review-v1/README.md), [human adjudication](experiments/catalogue_discovery_corpus/review-v1/HUMAN-ADJUDICATION.md), and [revision validation](experiments/catalogue_discovery_corpus/validation-v2.json).

These documents contain the detailed audit finding fields required by the repository skill. This handoff summarizes their scoped status; it does not certify any new production guarantee.

## Frozen architecture and open choices

The route is query plus mechanically explicit referents → semantic catalogue discovery → fixed recorded candidate set → interpretation → validated seeds → typed ConceptGraph traversal → bound historical sources → MemeGraph/commitment episodes → ranking within admitted sources → evidence → generation.

Discovery and interpretation are distinct. The interpreter cannot silently broaden the candidate set. Inferred conversational references are interpretation and require recorded artifacts. Relation traversal defaults to deny until a versioned type/direction/use policy admits it. Retrieval annotations do not gain cognitive authority. Operational replay artifacts do not automatically become cognitive history. Ranking cannot rescue failed discovery with an untraced raw-history hit.

The architecture is **frozen pending six contract selections**, in order:

1. Catalogue discovery.
2. Query interpreter, including inferred referents.
3. Versioned relation traversal policy.
4. Semantic annotation authority and full-history coverage lifecycle.
5. Replay/storage representation and its operational/cognitive boundary.
6. Ranking, context budgets, and failure behavior.

Discovery is deployment-agnostic. Local or remote implementations face the same semantic, coverage, provenance, replay, and failure obligations. Hardware, provider, cost, and availability are measured implementation conditions. An architectural allowance for remote execution is not permission to transmit the live ledger.

## Evaluation state

Frozen v2 supplies 52 authored definition versions across 48 opaque handles, 36 queries, small/crowded/empty catalogue profiles, and separate graph/source fixtures. No discovery candidate has run. Acceptance thresholds are unselected. Input/oracle separation and version identities matter: do not give a candidate labels, hidden source fixtures, or the entire repository.

The fresh-context blind review used the same model family and procedural isolation. It is comparison evidence, not independently certified semantic ground truth. The user adjudicated eight disputed cases. V2 changes only the meaning groups for `q-001`, `q-002`, `q-017`, and `q-018`, plus two dependent overlap-check removals; the other 32 labels and all catalogue/query/profile/graph inputs remain unchanged. Definitions and remaining labels still have review limits. Preserve OR alternatives within a group versus jointly required meanings across groups. A no-match concerns the eligible finite catalogue, not proof that no relevant memory exists.

V1 and v2 are measurement instruments. Structural verification and corruption tests establish internal consistency, not model accuracy. The 52-definition crowded profile does not establish production scale. Further semantic corrections require a new version, not silent changes to frozen files.

The live ledger measured on September 22 had 1,891 events, 82 concept-source bindings, 13 undefined bound handles, and zero concept definitions or relationships. Those are historical counts. On October 13, both the former database path and the connected PMM status call failed to open the database; current counts were unavailable. This is an unresolved connectivity/path issue, not evidence that history was deleted. Do not create or populate a replacement ledger to conceal it.

Separate two experiments: finding meaning **given a legitimate catalogue**, and constructing/maintaining that catalogue **from real thought history**. The first is discovery selection; the second belongs primarily to annotation/coverage. Do not manufacture live definitions merely to make a discovery benchmark possible.

## The next useful task for another AI

Read and verify the existing evidence, then propose a concrete **catalogue-discovery acceptance contract and evaluation protocol** for user review. Specify eligible versioned representations; candidate-set semantics; coverage and budget reporting; ambiguity, no-match, unresolved-reference and missing-catalogue behavior; operational provenance/replay outputs; and proposed numerical semantic-quality thresholds with rationale and limitations. Distinguish mandatory structural checks from empirical quality criteria. Record deployment resource measures separately. Explain how the fixed corpus will test each obligation and which obligations need additional evidence.

Do not select a winner or run candidate benchmarks before the protocol and thresholds are adopted. Do not implement runtime changes or redesign the frozen architecture as part of this task. If evidence exposes a contradiction, identify the specific invariant and source rather than silently choosing new policy. The deliverable is a reviewable contract proposal and measurement procedure, after which candidates can be compared fairly.

Database connectivity can be investigated as a separately scoped read-only task; it must not silently turn this contract task into migration or annotation work.

## Working-tree and preservation notes

At this checkpoint the branch is `main`, HEAD `539f8930f8a87b5f2d7b76e7f88adde848402a5a`. The semantic documents, root progress report, and experiment directories remain untracked; other local changes include Codex/MCP integration and newer OpenCode provider work. No semantic retrieval repair is present in the inspected runtime. Recheck status when starting, preserve unrelated changes, and do not describe local versioned artifacts as committed or remotely published.

Before committing, pushing, or transferring a patch to another checkout, account explicitly for the untracked documents and experiments; a clone of HEAD alone will not contain this handoff or the semantic-memory work. Do not touch `work-register-contract-draft.md`.

The October 13 refresh verified the architecture and manifest identities below, and v2's read-only verifier passed:

| Artifact | SHA-256 |
|---|---|
| Frozen architecture | `915e1d76bf8dd1d37da90fc990607ff95be753ddc9a7a6c87aaa0b72a89d2d08` |
| V1 manifest | `344a53d53e7272bdb8c380e697b72c226071c3bc8989b5a7907c406fa7b30ab0` |
| V2 manifest | `6bd40e2e68e020e252a36c722a1f43c1af10e616838da56097f9d6e864cf01a1` |

Success at the present stage means a selected, evidence-backed discovery contract that fits the frozen architecture. Success for the eventual repair means the **production** route can recover old thoughts through meaning and permitted relationships, preserve their lineage, and honestly expose its limits. Those are distinct milestones.
