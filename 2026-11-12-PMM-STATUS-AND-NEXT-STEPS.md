# 2026-11-12 — PMM status and next steps

**Snapshot taken:** 2026-11-12 22:01:54 MST (America/Edmonton, UTC−07:00)  
**Repository:** `persistent-mind-model-v1.0`  
**Published baseline:** Local and GitHub `main` both at `f7814dc86ed410b9745faa20fdd435890b63c36a`. The working tree contains unpublished work.

## Start here

**Next milestone: show that PMM can bring one old lesson into a new turn after a restart, through a recorded semantic relationship.** Start with the existing sensor fixture. Supply a recorded interpretation and a relation rule scoped to the fixture, then inspect the prompt. This lets us test how the layers work together while the production discovery model is still undecided.

The larger goal is for a replaceable language model to reason with PMM's enduring history of experiences, reflections, commitments, and outcomes. An old experience should be able to change what PMM does next. The immediate milestone checks whether the experience and its relevant relationships actually reach the model.

## What works today

| Layer | Role | Current state |
| --- | --- | --- |
| Ledger | Preserve original events and make them addressable by stable IDs. | The hash-linked SQLite event log is the historical source. The runtime can fetch an individual event by ID. |
| Mirror | Give the runtime a quick view of current state and eventually resume from a snapshot. | The runtime maintains a rebuildable view of open commitments, reflection counts, and retrieval settings. Startup still replays ledger history to rebuild the active projections. |
| MemeGraph | Connect events, including reflections and commitment episodes. | The runtime rebuilds recorded event relationships and uses them to expand retrieval around events it has already selected. |
| Token Layer / ConceptGraph | Give meanings stable identifiers and connect them to source events, commitment threads, and other meanings. | Direct bindings and typed concept relationships survive rebuild. Normal query seeding relies on names and suffixes, and retrieval does not use concept-to-concept edges to discover sources. |

Sources: [runtime startup and managed turn](pmm/runtime/loop.py), [Mirror](pmm/core/mirror.py), [token lookup](pmm/runtime/ctl_injector.py), and [retrieval pipeline](pmm/retrieval/pipeline.py).

## Evidence we can rely on

- **Old history survives.** In the file-backed restart fixture, a sensor lesson, its binding, and its typed concept relationship survived 750 unrelated events. The paraphrase and the related concept both missed the lesson. The exact bound token retrieved it, but the precise measurement beyond 300 characters was absent from the actual prompt. This same fixture recorded 17 full-ledger reads at startup and 10 per turn with autonomy disabled. Those counts describe this fixture. [Restart reproduction](experiments/semantic_retrieval_audit/reproduce_prompt_boundary.py)
- **Discovery is still open.** The word-matching reference missed all nine zero-overlap questions. EmbeddingGemma found all nine but missed one meaning on the ambiguity gate. The installed Gemma 4 build using numbered choices found four of four reviewed readings of “seal” and three of four of “key,” missing database-key uniqueness. Both outputs validated and replayed. The run took 22.6 seconds including verified model release. This was a two-case diagnostic with provisional labels. No discovery mechanism has qualified under the adopted evaluation protocol. [Selection record](docs/CATALOGUE-DISCOVERY-SELECTION.md) · [Gemma diagnostic](experiments/catalogue_discovery_diagnostic_results/2026-11-12-gemma4-local/README.md)
- **The Codex bridge is published.** Codex can explicitly inspect ledger history, fetch a full source event, or ask PMM to run and record a turn using PMM's configured model. The bridge's verification included 595 tests and an actual Codex CLI connection to a temporary ledger. [README setup](README.md#connect-codex-cli-to-pmm) · [Published commit](https://github.com/scottonanski/persistent-mind-model-v1.0/commit/f7814dc86ed410b9745faa20fdd435890b63c36a)
- **The autonomy accounting fix is local.** It checks the latest policy event across the ledger and counts `no_delta` separately. The audited 91-attempt example now reads as 89 no-change outcomes and two rated successes. Scheduling still uses the rated outcomes. The isolated branch baseline plus fix passed 597 tests. It has yet to be committed or pushed. [Policy regression](pmm/tests/test_autonomy_integration_phase3.py) · [Outcome regression](pmm/tests/test_learning_subsystem.py)

## Next task for a human or AI collaborator

**Deliverable:** An isolated, model-free experiment that exercises a recorded plan through source selection to the prompt boundary. Use the existing restart reproduction as the baseline.

1. Use a disposable SQLite ledger. Preserve the old sensor lesson, its source ID, the exact result at the end, and the typed edge connecting the two concepts. Add a distractor that shares wording with the question, then restart.
2. Ask “What did I learn about instrumentation assumptions?” Supply a fixed discovery result and a recorded interpretation as separate fixture inputs. The interpretation may select only a versioned concept in the discovery result. The fixture must obtain the source ID from the binding and graph, so keep it out of the supplied plan.
3. In the experiment, allow the one recorded relation type and direction required for this route. Trace from the validated concept to the originating relation record and binding, then reopen the ledger source. Capture the prompt at the adapter boundary. It must carry the exact measurement and enough source and relationship context to explain why the lesson applies. Include the later revision if the fixture records one that changes the lesson.
4. Run controls. Remove the decisive relation and verify that the route disappears. Repeat with the edge reversed and with a plan proposing a concept outside its recorded candidate set. Verify that the distractor cannot qualify solely because it shares words with the query. Restart and replay the same plan and check that the admitted sources and provenance match.
5. Save the commands and observed results. Report full-ledger reads as a separate measure. A successful fixture would establish that a supplied semantic plan can reach usable historical evidence through the recorded route. Live discovery quality, snapshot performance, and reasoning from that evidence each need their own verification.

Run the existing baseline from the repo root:

```bash
PYTHONPATH="$PWD" .venv/bin/python experiments/semantic_retrieval_audit/reproduce_prompt_boundary.py
```

## After that milestone

1. **Select the discovery mechanism, then the interpreter.** Review the fresh labels and test ambiguity on cases the mechanism has not been tuned against. A discovery result exposes candidate meanings. The interpreter proposes seeds from that fixed set. The same model can serve both roles in separate stages. Keep catalogue coverage, ambiguity, and incomplete search visible.
2. **Settle the remaining production contracts in order.** Decide which relation types and directions are allowed, how historical annotations acquire retrieval eligibility, how recorded decisions and snapshots replay, and how ranking, evidence budgets, and failure handling work. Default-deny traversal and the authority boundary for retrieval annotations are already settled. Full-history annotation must account for gaps and retries. [Frozen contract list](docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md#7-contract-decisions-required-for-an-implementation-handoff)
3. **Measure scale separately.** Use a snapshot and a ledger watermark to restore projections, apply subsequent events, and reopen selected originals by ID. Compare results with full replay. Measure full reads, latency, and memory as history grows. The snapshot must preserve access to eligible history from before its watermark.
4. **Test development once relevant history can reach the model.** Trace a prior experience into a grounded self-assessment, one specific self-chosen commitment, a later permitted action, an observed outcome, and a review of the same commitment episode. The October audit found deterministic maintenance ticks, turn reflections that copy response prefixes, and no formal commitments in the audited run. The accounting repair addresses one defect in that audit. The response source and the developmental loop still need work. [Development-loop audit](2026-10-23-PMM-DEVELOPMENT-LOOP-AUDIT.md)

## Working-tree and experiment boundaries

- Keep retrieval semantic. Use concept meanings to discover candidates, then recorded typed relationships to reach historical sources. Exact IDs can support inspection and test controls. Keyword matching and raw-history vector hits cannot supply the normal route.
- Keep discovery and interpretation separate. Mechanically explicit references can enter discovery. Inferred conversational references require a recorded interpretation. Retrieval artifacts and annotations have retrieval authority only. Promotion to beliefs, identity, or commitments follows separate governance.
- Keep experiments isolated from the live ledger. Any authorized desktop model probe has a **five-minute total hard limit**, including loading and cleanup, with no detached continuation. Record the actual model digest and provider settings. Use a fresh record for a different installed model or configuration.
- The working tree also contains a local OpenCode provider, README changes, semantic design and audit documents, and experiment artifacts. Preserve these while working on the next task. Check `git status --short --branch` and `git rev-parse HEAD` before editing. Keep commit and push decisions separate from the experiment.

## Evidence index

| Read | Use it for |
| --- | --- |
| [Semantic retrieval architecture](docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md) | Frozen design, invariants, acceptance cases, and six open contract choices. |
| [Semantic retrieval audit](docs/SEMANTIC-RETRIEVAL-AUDIT.md) | Why discovery fails in the current runtime and why the lexical repair was withdrawn. |
| [Catalogue selection record](docs/CATALOGUE-DISCOVERY-SELECTION.md) | Corpus, adopted protocol, saved candidate results, and what remains to measure. |
| [Restart reproduction](experiments/semantic_retrieval_audit/reproduce_prompt_boundary.py) | Runnable starting point for the next milestone. |
| [Development-loop audit](2026-10-23-PMM-DEVELOPMENT-LOOP-AUDIT.md) | Why reflection activity has yet to demonstrate development. |

This dated document is a handoff. The linked architecture and source remain the
references for design and implementation. The restart baseline was rerun while
preparing this handoff. The other test totals and model results are from their
recorded runs.
