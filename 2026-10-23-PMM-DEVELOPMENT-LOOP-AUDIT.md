# 2026-10-23 — PMM development-loop audit

## Conclusion and scope

The supplied database supports the reported absence of a completed self-directed commitment cycle. Current code explains several concrete causes: autonomous reflection is deterministic maintenance rather than a model reasoning invocation; no-change outcomes disappear from the adaptive success-rate denominator; repeated policy suggestions escape a bounded deduplication scan; and user-turn reflection copies response prefixes containing procedural model text.

These are distinct failures. Fixing the measurements will not create a developmental loop, and cleaning the response channel will not cause commitments to be chosen. The evidence does not establish that Granite's training overrides PMM, that a different model solves the problem, or that more reflection ticks would help.

Repository: `main`, HEAD `539f8930f8a87b5f2d7b76e7f88adde848402a5a`, with existing local adapter, CLI, MCP, documentation and evaluation changes preserved. This audit adds only this report. No production code, database events, model configuration, frozen architecture or corpus was changed. No model, autonomy cycle or background evaluation was run.

Database: `.data/pmmdb/pmm.db`, opened with SQLite `mode=ro` and explicit read transactions. Observed watermark: **499**, last timestamp **2026-10-24T00:55:40.884110Z** (October 23 in America/Edmonton). The attachment's earlier 471-event figures describe a different point in the run; the supplied audit and current reads agree at 499. This is also a different ledger extent from the September 1,891-event measurement. No continuity or deletion claim is inferred from that difference.

## Snapshot evidence

| Measure | Observed |
|---|---:|
| Events | 499 |
| User / assistant messages | 11 / 11 |
| Autonomy decisions | 96: 91 reflect, 5 idle |
| Reflect outcomes | 2 success, 89 no_delta |
| Idle outcomes | 5 success |
| Reflection records | 13: 2 autonomous, 11 user-turn |
| Formal commitment-open events | 0 |
| Parseable COMMIT lines across all assistant outputs | 0 |
| Concept binding events | 22, using identity.continuity |
| Concept definition / relation events | 0 / 0 |
| Rebuilt RSM | determinism_emphasis 8; instantiation_capacity 50; knowledge gaps empty |

`PRAGMA quick_check` returns `ok`; consecutive stored chain links agree. Six stored projection statuses say healthy through event 496, not 499. This does not establish current projection catch-up or independently verify the full event-hashing algorithm.

## 1. Adaptive success is calculated over only two of 91 reflection attempts

[`RuntimeLoop._emit_tick_outcome_and_adapt`](pmm/runtime/loop.py) correctly emits `no_delta` when a reflect decision produces no autonomous reflection event. However, [`aggregate_outcomes`](pmm/learning/learning_metrics.py) increments both outcome counts and the denominator only for `success`, `failure`, and `partial`. It ignores `no_delta` entirely.

Running the real read-only extractor and aggregator on this snapshot produces:

```text
autonomy_reflect: success_count=2, total_count=2, success_rate=1.0
autonomy_idle:    success_count=5, total_count=5, success_rate=1.0
```

The real policy function consequently recommends increased frequency for both. Reflect generated a new reflection event on **2/91 attempts**, approximately 2.2%. That is an event-production rate, not a measure of useful insight. Neither 100% nor 2.2% measures semantic development.

`no_delta` is not necessarily a failure: suppressing redundant maintenance can be correct. The bug is the mismatch between emitted outcomes, reported totals, and the policy consuming those statistics. A repair must expose all attempts and distinguish successful no-op maintenance from useful change, without inventing semantic progress from a write count.

## 2. Scheduling and duplicate suppression create a repeated no-op cycle

[`AutonomyKernel.decide_next_action`](pmm/runtime/autonomy_kernel.py) requests reflection based on the number of events since the last autonomous reflection. Tick and telemetry events contribute to this growing history. The last autonomous reflection remains event 39.

The reflect branch calls `synthesize_reflection`, which routes to `AutonomyKernel.reflect`. It does **not** invoke the model. [`synthesize_kernel_reflection`](pmm/runtime/reflection_synthesizer.py) constructs a summary using event-kind counts and commitment counts. The kernel then suppresses output identical to its previous autonomous reflection. With no commitments and a continuing stream of autonomy ticks, it repeatedly derives the same maintenance description: zero open commitments, no stale commitments, monitor/maintain, and no internal goals.

A pure replay of the synthesis and content-comparison logic over the prefixes of all 91 reflect ticks produced:

```text
91 attempts
0 initial synthesizer skips
89 payloads identical to the previous autonomous reflection
2 new payloads
```

This accounts for the recorded outcomes without requiring a theory about the model's motivations. The model is not being asked to reflect during these ticks.

There is a second feedback defect. `_maybe_emit_policy_update` aggregates outcomes over history but checks for the previous policy only in the last **200 events**. Identical suggestions at events 30, 240 and 441 therefore get appended again as older advice leaves that scan. `_on_policy_event` applies each append as another interval decrement. The rule tables record 10 → 9 → 8 → 7.

Invoking the actual policy-emission method against an in-memory recording stub containing the database prefix before event 441 emits one policy whose content is identical to event 240. No database write was performed. An unchanged recommendation is being reapplied because its earlier record became invisible to deduplication.

## 3. Response prefixes become reflection and memory material

All 11 assistant outputs contain a literal `</think>` separator within their stored response text. Their metadata reports no separate provider `thinking` field. The [`OllamaAdapter`](pmm/adapters/ollama_adapter.py) takes `payload['response']` as the assistant text; it records the presence of a separate `thinking` field but does not normalize reasoning-like text embedded in `response`.

Therefore the supported description is **procedural/reasoning-like text stored in the response channel**. The records alone do not prove that PMM appended a separate hidden channel. Provider formatting and the model template need inspection before choosing a normalization rule.

User-turn reflection unconditionally uses the first 256 characters of the latest assistant response as `outcome`. All **11** user-turn reflection outcomes match those prefixes exactly. Event 407 copies the procedural beginning of response 401 to user event 399. It does not analyze the final answer or evaluate whether the proposed action was performed.

[`lifetime_memory.py`](pmm/runtime/lifetime_memory.py) likewise samples message prefixes, truncated to 240 characters, so the same material can enter long-term summary text. The RSM's behavioral fields are lexical counters: `determinism_emphasis` counts determinism wording, and `instantiation_capacity` counts instantiation/entity wording. The names must not be read as measured abilities. Repeated procedural descriptions can increase these values without corresponding commitments or actions.

Preserve the original response as evidence. A repair should establish a source-attributed final-answer view for downstream reflection and extraction, with explicit behavior for ambiguous or malformed channel boundaries. Blindly deleting everything before any occurrence of `</think>` would itself introduce an unsupported interpretation rule.

## 4. The model-to-commitment connection remains optional and unfulfilled

The current system primer explicitly asks the model to emit precise `COMMIT:` lines for developmental directions. It also describes structured tools as optional and appropriate only when identity, ontology or inner state shifts. These are instructions, not a validated goal-selection stage. Their interaction merits prompt review; this audit does not claim to prove which instruction caused the observed responses.

[`extract_commitments`](pmm/core/semantic_extractor.py) requires exact column-zero `COMMIT:` lines. The production loop routes those lines into `CommitmentManager.open_commitment_status`. Running that extractor over every recorded assistant message returns **zero commitments**. One response mentions the marker in prose, but that is not a formal commitment. Nothing in this snapshot establishes a valid commitment rejected or lost by the manager.

The general user-turn reflection runs **before** commitment extraction in the loop. Even a newly emitted commitment is not part of that already-created reflection's current commitment list. A separate later turn-delta reflection handles structured changes; these producers must remain distinguished.

Autonomy can create certain internal commitments, but its goal choices are predefined maintenance operations. The inspected `decide_next_action` opens `analyze_knowledge_gaps` when the RSM gap count reaches three; this snapshot rebuilds with no gaps. `execute_internal_goal` handles only gap analysis and RSM monitoring. It is not an arbitrary model-authored developmental planner.

The repo also has governed commitment outcome, review and reinterpretation paths. Their existence does not close this cycle: there is no originating commitment in this run for them to evaluate. Conversely, having no commitments here is not proof those later mechanisms are absent or broken.

## Required audit findings

The repository/snapshot and verification scope above applies to each finding below.

| Required field | Adaptive scoring | Scheduling / policy replay | Reflection source handling | Developmental commitment route |
|---|---|---|---|---|
| Repository state | Current working tree at stated HEAD | Same | Same | Same |
| Claimed guarantee | Adaptive advice reflects observed outcomes | No-op activity cannot repeatedly increase its own frequency through duplicate advice | Reflection uses the substantive response with traceable origin | A chosen developmental direction can become a formal commitment and evaluated outcome |
| Actual mechanism | Aggregation excludes no_delta | Event-count schedule; identical-content suppression; last-200 policy deduplication | Response text copied into prefix summaries; lexical RSM counters | Optional model markers and predefined maintenance goals |
| Production paths | Tick outcome → extractor → aggregate → policy | decide_next_action → reflect → policy emitter/listener | Ollama generate → terminal assistant record → synthesized reflection/lifetime memory/RSM | Model response → exact COMMIT extraction → commitment manager; separate internal-goal paths |
| Validation paths | Outcome builder/extractor; fixed recognized aggregation labels | Reflection content/hash comparison; policy equality comparison | Generation completion checks; no demonstrated semantic conclusion validation | Exact marker extraction; existing manager and governed outcome paths |
| Bypass or degradation paths | no_delta omitted from totals | Last policy disappears from bounded scan; no-op reflection anchor never advances | Embedded procedural text precedes answer; no separate provider thinking field | Missing marker skips formal commitment creation; maintenance is not model planning |
| Preserved form | All 96 outcome observations | Ticks, reflections, repeated policy/rule events | Original assistant text, prefix reflections and summaries | Conversation and suggested actions remain as text |
| Promoted form | 1.0 success rate drives policy | Repeated advice changes interval 10 to 7 | Prefixes feed reflection content and lexical self-model signals | No commitment/identity adoption inferred from the prose |
| Integrity tier | Outcome accounting/enforcement defect; semantic usefulness unmeasured | Scheduling and idempotency defect | Source-role distinction and semantic adequacy gap | Coverage gap between natural intent and formal candidate; semantic agency unresolved |
| Coverage status | no_delta producers are not represented in aggregate totals | Deduplication covers only recent policies | All observed response prefixes consumed without final-answer separation | Model may omit candidate; internal goal route covers only predefined cases |
| Enforcement status | Aggregator recognizes three statuses while producer emits another | Same historical advice can be reapplied | Completion is checked, substantive-reflection warrant is not | No requirement that invitation yields a validated candidate; later governance not exercised here |
| Strongest supported conclusion | Reported 100% does not describe all reflection attempts | 89 redundant outcomes and repeated interval decrements explained by code | Procedural prefixes demonstrably become reflection outcomes | Requested self-directed loop is not demonstrated or required by this route |
| Implementation evidence | learning_metrics.py, outcome_tracker.py, policy_evolver.py, loop.py | autonomy_kernel.py, reflection_synthesizer.py | ollama_adapter.py, reflection_synthesizer.py, lifetime_memory.py, rsm.py | prompts.py, semantic_extractor.py, loop.py, autonomy_kernel.py |
| Relevant tests | Existing learning tests cover ordinary success/failure; direct snapshot aggregation reproduced mismatch | Pure synthesis replay and fake-log policy emission reproduced behavior | All 11 prefix equalities checked | Exact extractor run against all 11 messages; no parseable candidates |
| Post-change verification | No runtime change | No runtime change | No runtime change | No runtime change |
| Proposed changes | Count and report every status; specify useful-change/no-op policy explicitly | Stable policy idempotency and meaningful-progress scheduling | Preserve raw source, establish valid final-answer view and grounded reflection source | Specify and test one bounded proposal → commitment → action → evidence → review route |

## Recommended next work

1. Repair the measurable accounting and policy-deduplication defects with small, model-free tests, including many no-op outcomes and a repeated policy more than 200 events old. Decide explicitly how no-op maintenance affects policy; do not silently classify it as semantic failure or success.
2. Audit the Granite/Ollama response-format boundary with saved/mocked responses. Preserve raw text and make the eligible material for reflection and structured extraction explicit. Do not use summary prefixes as evidence of completed self-assessment.
3. Define one bounded developmental-loop acceptance case. PMM proposes a specific testable commitment from its prior experience; the runtime validates and records it; a permitted later action supplies evidence; an outcome and subsequent review are recorded against the exact commitment episode. Specify supported actions and refusal/uncertainty behavior rather than manufacturing a commitment from conversational phrasing.
4. Only then run a short model-assisted probe, if authorized, within the existing **five-minute total hard limit**, including loading and cleanup. A deterministic fixture can test the plumbing first. Neither kind of test alone demonstrates general self-directed development.

The frozen semantic retrieval design remains relevant: meaningful prior experience must eventually reach the planner. This audit identifies a separate immediate failure in reflection, feedback, and commitment production. It does not reopen the architecture or resume catalogue benchmarking.

## Verification limits

Read-only database queries and pure/in-memory computations were used. No full pytest run was performed; existing tests were inspected, and the decisive reproduction used the current production functions directly. No assessment of the model's hidden reasoning or training priorities was made. No automatic correction, production patch, model call, database migration or ledger backfill was performed. The stored healthy projection status at 496 and the intact chain links are narrowly reported rather than promoted into a universal integrity claim.
