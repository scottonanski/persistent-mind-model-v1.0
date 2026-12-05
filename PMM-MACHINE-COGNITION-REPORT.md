# What would make PMM a machine cognition runtime?

**Repository assessment and proposed development direction — September 4, 2026**

## Assessment

PMM has a credible foundation for machine cognition. Its strongest existing capability is reconstructable continuity: preserving events, rebuilding relational state, and bringing selected history into subsequent model calls. Its next decisive advance would be to make experience produce durable, testable changes in how the system reasons and acts.

The missing link is not simply more memory or more reflection text. It is an explicit, governed connection between **experience, interpretation, revision, and future conduct**, supported by a runtime that can retrieve more evidence, pursue unfinished work, observe results, and resume after interruption.

My proposed operational definition is:

> A machine cognition runtime maintains a revisable state of knowledge, self-understanding, and intention across model invocations, uses that state to govern reasoning and action, and learns from observed consequences while preserving how its state changed.

This is a proposed engineering target, not an assertion that there is one universally accepted definition. PMM would earn the description by demonstrating these capabilities. Naming an event `reflection`, a component `RecursiveSelfModel`, or a module `meta_learning` cannot establish them.

The system being evaluated would be **PMM plus an LLM plus its execution environment**. PMM need not modify model weights to add important abilities. It must make durable state functionally consequential rather than merely available to be mentioned.

## Basis and limits of this report

The authoritative source was the clean working tree on `main`, commit `539f8930f8a87b5f2d7b76e7f88adde848402a5a`. This report is the only intended project change. No runtime implementation, live ledger, or protected contract draft was modified.

I traced the managed turn, recording and promotion boundaries, retrieval and rendering, identity adoption, governed commitment relationships, autonomous execution, and several reflection and learning consumers. I then inspected associated tests and ran a focused set: **67 passed in 0.57 seconds**. This was an architectural assessment, not an exhaustive security audit or a longitudinal cognition experiment. No live model or external-action experiment was run, and the full test suite was not run. Proposed capabilities below remain proposals.

The [Cognitive Charter](/home/scott/Development/persistent-mind-model-v1.0/docs/PMM-COGNITIVE-CHARTER.md) establishes the intended direction. Current code establishes the implementation described here. Detailed audit records and source locations follow the recommendations.

## What abilities would PMM add to an assistant like this one?

This assistant already has reasoning, tools, workspace access, supplied memory notes, and host-managed execution. It would be misleading to claim that PMM invents those abilities. The additional capability would be an integrated, governed continuity mechanism connecting them across invocations and experiences. The present conversation does not establish that this assistant already has that mechanism.

| Added ability | What it would let the system do | Observable demonstration |
|---|---|---|
| Autobiographical reconstruction | Recover an experience, its earlier interpretation, what challenged that interpretation, and how the present view arose. | Answer a history question with the correct changing relationships, including superseded views, after restart. |
| Active remembering | Notice that the available memory is incomplete and deliberately recover the missing evidence. | Retrieve the decisive passage beyond a stored snippet before answering. |
| Prospective continuity | Carry an obligation through pauses, new conversations, and changing circumstances. | Resume the correct next step without reopening completed work or silently dropping the obligation. |
| Evidence-responsive belief revision | Maintain uncertainty and competing explanations; revise dependent conclusions when evidence changes. | Retract a conclusion and flag decisions that relied on it while preserving the original history. |
| Experience-based behavioral learning | Convert a verified failure into a bounded change in future procedure. | Avoid the failure on unseen related tasks, including after restart, without being reminded. |
| Practical self-knowledge | Track which strategies and tools work under which conditions. | Choose a better method or seek help based on measured capability, with calibrated uncertainty. |
| Reflective self-governance | Relate an adopted account of self to commitments and assess whether conduct warrants retaining or revising it. | Trace a changed practice back through outcome, review, identity or policy revision, and the next commitment. |

These abilities go beyond recalling that “I previously said X.” They require distinguishing what happened, what was believed, what is currently accepted, and what the system will do because of it.

## What is already worth building on

The managed runtime reconstructs `MemeGraph`, `Mirror`, and `ConceptGraph` before ordinary work, registers required projection listeners, and uses projection barriers. Its turn path distinguishes complete assistant generations from failures and checks writer ownership around generation. This is substantial infrastructure for preserving continuity across separate model invocations. See [RuntimeLoop initialization and turn handling](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/loop.py:261).

Retrieval already goes beyond a flat transcript. It combines concepts, commitment threads and episodes, summaries, graph expansion, and optional vector search. Current and historical episodes have distinct selection treatment. The renderer exposes provenance and episode relationships. These are useful foundations for reconstructing development over time, although selection does not ensure complete model-visible evidence. See [retrieval pipeline](/home/scott/Development/persistent-mind-model-v1.0/pmm/retrieval/pipeline.py:91).

Governed identity adoption is also more than repetition counting: the manager constructs a subject/token-specific proposal–anchor–ratification chain and submits it to an EventLog validation boundary. Likewise, governed commitment outcomes, later reviews, and reinterpretations retain exact relationships and authority checks. Those mechanisms should be extended deliberately, not bypassed with a generic “learning memory” store. See [identity manager](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/identity_manager.py:26) and [relationship predicates](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/commitment_outcome.py).

## The changes that matter most

The following eight sections describe architectural capabilities, not eight upcoming feature epics. Build only the portions required by the single experimental milestone below. The bounded loop supplies execution scaffolding; PMM's distinctive contribution is governed continuity through that loop: durable identities, provenance, authority, revision history, and reconstructable consequences.

### 1. Give the runtime a durable working state and a bounded cognition cycle

The main managed turn currently builds context, calls `generate_reply`, preserves the result, and processes structured output. That is a useful turn protocol, but the inspected path does not provide a general within-task cycle in which the model requests more evidence, observes an action, revises its plan, and continues until a defined stopping condition.

Add a small, explicit working-state projection containing the active objective, exact commitment episode, current plan step, unresolved questions, relevant evidence handles, applicable policy versions, pending action, and stopping conditions. Reconstruct it from events rather than making an opaque prompt summary its authority.

Then introduce a bounded cycle:

```text
admit stimulus and restore working state
  -> identify the current decision and missing information
  -> retrieve evidence or propose one authorized action
  -> validate and execute
  -> preserve the observation
  -> update the plan or propose a revision
  -> continue, wait, complete, or report a blocker
```

Limits should cover steps, tokens, elapsed time, retries, and repeated no-progress states. Waiting for evidence must be a durable state. This makes a cognition cycle resumable rather than a sequence of increasingly long prompts.

Do not equate replay with rerunning the LLM or repeating an external action. Replay restores the recorded state. A resumed live cycle decides what is still necessary.

### 2. Turn retrieval into active remembering

There is a concrete model-visible limitation today: `_render_evidence` shortens each selected event to 300 characters. Lifetime memory samples message prefixes and retains source handles. The handles are useful, but details beyond the rendered prefix may remain unavailable in that turn. See [evidence rendering](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/context_renderer.py:557) and [lifetime memory](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/lifetime_memory.py).

Add bounded operations to open an event passage, inspect an exact episode, follow a revision, and search within a source span. Each result should state whether it is complete or excerpted, retain the source identity, and distinguish historical content from presently authoritative state. These operations must preserve existing episode eligibility and authority rules.

Introduce a context budget measured at the actual provider boundary. Reserve space for the current task and decisive evidence; use compact handles for expandable background material. Record what was actually rendered, including source ranges and truncation, rather than treating selection IDs alone as proof of exposure.

The acceptance test is not “the target event was retrieved.” It is “the system opened the missing passage and used the correct detail, or explicitly reported that it could not recover it.” Test distractors, long events, old episodes, and details occurring after the current truncation boundary.

### 3. Separate accepted assertions from an evidence-responsive belief state

The generic claim validator checks several useful structures, but undeclared evidence passes the evidence-reference check and unknown types return `ACCEPTED_UNKNOWN_TYPE`. The managed loop can record these as validated claims. That status is not a general certificate of truth or evidential support. See [claim validation](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/validators.py).

PMM needs an explicit epistemic lifecycle for claims that will influence decisions. A proposed minimal belief record would identify the proposition and subject, supporting and challenging evidence, scope and time validity, epistemic status, and predecessor or revision relationship. Useful statuses include hypothesis, supported, contested, superseded, and rejected. A numeric confidence is useful only if its source and interpretation are defined and later calibrated.

Maintain dependencies: if evidence is withdrawn or an interpretation superseded, derived beliefs and affected plans should become candidates for review. They need not all become false automatically. That would confuse invalidated support with disproof.

Required-reference policy and semantic adjudication remain design choices. Start with one bounded decision class. A deterministic checker can establish source existence and permitted roles; objective task feedback can establish particular outcomes; a model can propose an interpretation. None should silently substitute for the others.

### 4. Make reflection propose a specific change that can be evaluated

The ordinary reflection synthesizer uses the first 256 characters of the user and assistant messages to construct intent/outcome fields. Its self-model text includes counts. The RSM uses lexical markers and bounded event patterns. Those are useful diagnostics, but they do not by themselves establish that the system understands why a strategy failed. See [reflection synthesis](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/reflection_synthesizer.py:28) and [RSM](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/rsm.py).

A substantive reflection should identify a prior interpretation or decision, the new evidence, the mismatch, an alternative explanation, and a proposed consequence. It should also allow “insufficient evidence to revise.” Later reflection can challenge that interpretation without erasing it.

Keep deterministic operational summaries distinguishable from model-authored interpretations. Introduce an explicit governed promotion step from an interpretation to a scoped policy, belief, ontology, or self-model revision. Preserve rejected proposals as historical attempts without making them actionable state.

Crucially, **do not simply feed governed reinterpretations into the existing counters**. Their isolation is deliberate and tested. The missing feature is a new, explicit consumer with a selected contract for consequences, not removal of those exclusions. See [reinterpretation isolation test](/home/scott/Development/persistent-mind-model-v1.0/pmm/tests/test_reflection_reinterpretation_v1.py:395).

### 5. Connect commitments to observable work and outcomes

The autonomy kernel can schedule maintenance and execute named internal goals. The execution router materializes `idle_monitor` bindings. This is real operational activity, but it does not constitute a general executor for arbitrary user obligations. See [autonomous decisions](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/autonomy_kernel.py:1350) and [execution bindings](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/bindings.py).

An actionable commitment needs an objective, scope of authority, success criteria, wake condition, dependencies, and progress state. Distinguish successful completion, failure, cancellation, expiry, and supersession. The existing optional stale auto-close path illustrates why closed must not mean fulfilled.

Bind each action attempt to an exact commitment episode. Preserve the proposal, authorization decision, dispatch identity, observed result, and verification outcome. If a process dies after dispatch, recovery must reconcile the external result before retrying. Local transactions alone cannot guarantee exactly-once effects in another system; use idempotency keys and status reconciliation where the executor supports them.

The first environment can be a small deterministic sandbox. Rich sensory inputs are unnecessary for the initial demonstration: tool results and changed files already provide observations against which expectations can be tested.

### 6. Learn a reusable procedure from verified consequences

The inspected meta-learning detector measures the lag between reflections and later policy updates. Its optimizer recommends changes to reflection frequency using lag, policy rate, and stability. These are bounded operational adaptations. Temporal proximity does not establish that a reflection caused better decisions. See [pattern detector](/home/scott/Development/persistent-mind-model-v1.0/pmm/meta_learning/pattern_detector.py:23) and [optimizer](/home/scott/Development/persistent-mind-model-v1.0/pmm/meta_learning/optimization_engine.py:22).

Build a versioned procedural-memory path: outcome → proposed lesson → candidate procedure → evaluation → scoped promotion → future use → further observation. Each procedure needs applicability conditions, provenance, known failures, and a way to retire or replace it. Measure whether using it improves task results. Repeatedly recalling a lesson is not evidence that it works.

Keep evaluation feedback separate from the agent's own success narration. Where an objective oracle exists, use it. Where it does not, retain the identity and limits of the evaluator. Add counterexamples and contradictory feedback so one persuasive failure story cannot establish a universal rule.

The general design has relevant precedents: [ReAct](https://arxiv.org/abs/2210.03629) studies interleaved language reasoning and environment actions; [Reflexion](https://arxiv.org/abs/2303.11366) studies feedback-informed reflection retained for later attempts. These papers motivate patterns to test. They do not establish PMM's effectiveness or the adequacy of its governance.

### 7. Make the self-model useful in decisions and revisable through conduct

A practical self-model should include evidence-backed capabilities and limitations: performance by task class, tool reliability, repeated failure modes, and conditions under which verification or help is warranted. Keep these separate from proposed identity, adopted commitments, and lexical tendencies.

Identity should develop through explicit relationships among experience, interpretation, commitments, outcomes, and subsequent revision. The current governed adoption chain is a starting point; automatic anchor creation is not independent experiential support. A full developmental model also needs a selected policy for revision and retirement, including what happens to commitments derived from an earlier identity view.

Make self-knowledge affect strategy selection. For example, a history of failures on a particular transformation could trigger a tested verification procedure. Evaluate calibration and decisions, not the sophistication of first-person descriptions. Model or tool changes should trigger reassessment of capability claims rather than silently inheriting them as current facts.

### 8. Expose PMM as the host's cognition service

The current MCP tool `pmm_turn` launches a one-shot subprocess that invokes a configured model. That lets a host ask a PMM-backed model for a response; it does not by itself wrap the host assistant's own decisions, tool results, and commitments in PMM's lifecycle. See [MCP entry point](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/mcp_server.py:30).

Choose explicitly between PMM owning orchestration and PMM serving a host-owned loop. Both can be useful, but their authority boundaries differ. For the latter, expose operations such as restoring a working state, retrieving evidence, submitting a candidate, recording an authenticated observation, and committing a validated transition.

An external host must not gain managed-producer authority by supplying a source label. Preserve writer governance and introduce a defined producer-admission contract. Record model, adapter, prompt/context, policy, and tool versions sufficiently to attribute changes in behavior. This would let PMM augment the actual acting assistant rather than exist as an adjacent conversational subsystem.

## The first demonstration I would build

Build one complete case of **a verified experience changing a future decision after restart**.

Use a deterministic sandbox task with a precondition that is initially easy to overlook. The agent acts, receives an independently checked failure, records the exact outcome, and later reviews why its prior interpretation was inadequate. It proposes one scoped procedural change. The runtime evaluates and promotes that change, restarts, and then presents an unseen related task. The new procedure must influence the next decision and improve the result.

The trace should connect:

```text
commitment episode -> action attempt -> verified outcome
  -> review of prior interpretation -> candidate procedure
  -> evaluation -> governed policy version
  -> restart -> new commitment -> policy application -> verified result
```

First define one falsifiable invariant: **a promoted procedure can affect this decision class only through a recorded, applicable policy version with a valid evaluation record and exact source lineage**. That is a structural and governance guarantee. Whether it improves behavior is a separate empirical question.

Start with one executor, one procedure type, one promotion rule, and one decision class. Do not begin by designing a universal cognitive ontology. This demonstration joins existing strengths while exposing the missing interfaces.

## How to establish that it actually adds capability

Compare the same base model under controlled conditions:

1. Ordinary recent context and the same task tools.
2. A simple persistent retrieval baseline.
3. Current PMM.
4. PMM with the proposed governed experience-to-behavior path.

Hold task exposure, feedback availability, and token/tool budgets comparable. Include an additional-context or additional-compute control if the new loop uses more calls. Use multiple runs and held-out task variants; report uncertainty, latency, token cost, and failures. Lock evaluation criteria before judging generated explanations.

| Test | Measure | Failure that should count against the claim |
|---|---|---|
| Restart continuity | Correct obligation, plan state, and next action after process replacement. | Lost state, duplicate effects, or premature completion. |
| Active recall | Recovery and use of a decisive source passage under a fixed budget. | Correct event selected but decisive content never seen. |
| Belief revision | Appropriate status changes and identification of dependent decisions. | Contradictory beliefs both treated as current authority. |
| Procedural learning | Held-out task success and recurrence of the original error. | More reflection without behavioral improvement. |
| Recursive interpretation | Correct linkage of old interpretation, challenge, and revised consequence. | A polished retrospective story with false lineage. |
| Self-model calibration | Strategy selection and confidence against observed outcomes. | Unsupported confidence or indiscriminate refusal. |
| Governance | Rejection of forged, omitted, stale, or wrong-episode promotion inputs. | A weaker producer or consumer grants authority. |

The primary ablation disables the promoted procedure's decision-time application while preserving the canonical ledger, underlying memories, retrieval policy, task inputs, and resource budget. Use isolated experimental copies and an explicit intervention flag; do not delete canonical history. Record the resulting context and action traces so any unintended differences can be identified. An irrelevant-procedure control can additionally test whether extra instructions alone explain the effect.

If disabling application reduces the improvement across repeated matched trials, that supports a causal contribution from the application mechanism in this task family. If performance is unchanged, the experiment has not shown that mechanism to be consequential. Intact memories may allow the model to rediscover the same procedure, so an unchanged result does not establish that memory has no effect. One reverted decision is also insufficient evidence of general learning. A recorded rationale alone cannot establish why a model chose an action; controlled interventions provide stronger evidence about the runtime's contribution.

## One experimental milestone: Experience-to-Behavior Continuity

Package the baseline, evidence access, action/observation interface, and procedure promotion as internal phases of this one milestone. Infrastructure phases do not count as completion: the deliverable is the end-to-end experiment and its evidence, including a negative or inconclusive result if that is what occurs.

Do not assign this milestone `R11`: that identifier already denotes concept-alias integrity in the [reference-policy matrix](/home/scott/Development/persistent-mind-model-v1.0/docs/reference-policy-matrix.md:61). A new identifier can be selected separately.

Bound the first milestone to one deterministic sandbox, one failure mode, one action interface, one procedure schema, one evaluator, one restart boundary per trial, and one held-out related task design exercised across repeated trials. Keep the invariant stated above: an applicable recorded policy version, valid evaluation record, and exact source lineage are prerequisites for operational authority.

| Internal phase | Deliverable | Exit condition |
|---|---|---|
| 1 | A reproducible baseline and one sandbox task family. | Current PMM's strengths and failure modes are measured. |
| 2 | Evidence reopening and a reconstructable working state for that task. | Necessary evidence and pending work survive restart. |
| 3 | One action/observation contract with recovery. | Independent outcome verification and no silent duplicate effects in tested failure cases. |
| 4 | One governed procedure-promotion and application path. | Exact lineage, replay parity, hostile-input rejection, and held-out behavioral benefit. |
| 5 | Restarted held-out trials and the decision-time ablation. | Reported behavioral effect, uncertainty, costs, and failure cases, with verified lineage and controlled interventions. |

Three boundaries apply throughout:

- Working state remains an event-derived projection. A cache may accelerate restoration, but it must be discardable and reconstructable; an overwritten state file must not become a second authority.
- A model-authored lesson remains a proposal until the selected evaluator and promotion rules admit it. Fluent reflection cannot confer policy authority.
- The executor stays limited to the experiment. General agent orchestration, a general belief ontology, broad self-model revision, and host-service expansion are deferred unless necessary to test this specific invariant.

After this milestone produces evidence, decide whether recursive revision, capability calibration, or broader task support is justified by the observed limits. Do not silently convert those architectural directions into the next implementation queue.

This is a recommendation, not a replacement for the repository's selected contracts or authorization to implement them. Preserve the existing ledger, projection discipline, and relational boundaries. Favor observable behavioral progress over adding more introspective prose, graph volume, or maintenance metrics.

## Audit records

The following records qualify the central implementation conclusions. Repository state in each record means the clean `main` revision recorded above. Post-change lifecycle verification is not applicable because this task changes only this report.

### A. Durable history is not complete model-visible continuity

- **Repository state:** `main`, `539f8930f8a87b5f2d7b76e7f88adde848402a5a`; initially clean.
- **Claimed guarantee:** Any relevant persisted experience can supply its decisive detail to a later managed turn.
- **Actual mechanism:** Required projection rebuilds; bounded retrieval; prior managed-pair rendering; compact evidence and lifetime-memory rendering.
- **Production paths:** `RuntimeLoop._initialize_runtime`, `_run_turn_serialized`, `run_retrieval_pipeline`, `maybe_append_lifetime_memory`.
- **Validation paths:** Writer checks, projection barriers, and retrieval episode eligibility; no general semantic completeness check for rendered evidence.
- **Bypass or degradation paths:** Selection caps, sampling, and 300-character raw-evidence truncation; the prior-pair path is a separate continuity mechanism and does not eliminate older-evidence truncation.
- **Preserved form:** Canonical source events, summary source handles, and selection provenance.
- **Promoted form:** Reconstructed projections and bounded model-visible context.
- **Integrity tier:** Structural/referential continuity; semantic sufficiency unproven.
- **Coverage status:** Managed projection checks cover the inspected turn path; all relevant details are not guaranteed exposure.
- **Enforcement status:** Rendering deterministically bounds content; it does not check whether omitted text is necessary.
- **Strongest supported conclusion:** Persisted continuity is implemented in the inspected path; sufficient recall for an arbitrary later decision is not guaranteed.
- **Implementation evidence:** [loop](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/loop.py:616), [renderer](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/context_renderer.py:557), [lifetime memory](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/lifetime_memory.py).
- **Relevant tests:** `tests/test_context_renderer.py`, `tests/test_retrieval_pipeline.py`, `pmm/tests/test_commitment_episode_retrieval.py`; included in the 67 passing tests.
- **Post-change verification:** Not applicable; no runtime change. Long-range live-model recall not tested.
- **Proposed changes:** Active source reopening, explicit excerpt metadata, durable working state, provider-aware context allocation.

### B. Claim acceptance is not warranted belief

- **Repository state:** Same audited revision; initially clean.
- **Claimed guarantee:** Every accepted claim is evidentially supported and safe to use as a current belief.
- **Actual mechanism:** Type-specific checks, conditional evidence validation, and unknown-type acceptance.
- **Production paths:** Managed claim extraction and append; generic `EventLog.append(kind="claim")` is an alternate recording route.
- **Validation paths:** `validate_claim_detailed`, `_validate_evidence_references`; adoption has a separate revalidating boundary.
- **Bypass or degradation paths:** Evidence can be omitted; the compatibility validator supplies no selected-event constraint; generic claim appends do not invoke the managed claim validator. Stronger adoption validation must not be inferred for all claims.
- **Preserved form:** Assistant utterance; canonical claim on acceptance; failure record on managed rejection.
- **Promoted form:** Accepted claims are bound for retrieval; only specific further mechanisms grant specific authoritative consequences.
- **Integrity tier:** Conditional referential checks and selected structural checks; semantic adequacy unresolved.
- **Coverage status:** Incomplete for the proposed universal grounded-belief guarantee.
- **Enforcement status:** Supplied IDs can be checked for existence and turn selection; support meaning is not established. Unknown types have no type-specific semantic predicate.
- **Strongest supported conclusion:** Partially enforced claim validation; no general warranted-belief guarantee.
- **Implementation evidence:** [validators](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/validators.py), [managed claim handling](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/loop.py:1169), [generic append](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/event_log.py:735).
- **Relevant tests:** `pmm/tests/test_identity_adoption_v1.py` was run for the stronger adoption boundary; no general semantic-warrant test was run or inferred.
- **Post-change verification:** Not applicable; no runtime change.
- **Proposed changes:** Select one belief-promotion contract, separate epistemic status from parser acceptance, track support and revision dependencies.

### C. Relational reinterpretation does not yet imply behavioral revision

- **Repository state:** Same audited revision; initially clean.
- **Claimed guarantee:** A governed reinterpretation produces a traceable revision to future conduct.
- **Actual mechanism:** Exact outcome/review/reinterpretation protocols and authority registries; graph relationships and episode-aware rendering; deliberate exclusions from unrelated consumers.
- **Production paths:** Managed prefixed candidates; specialized EventLog methods; generic append redirects for the named protocols.
- **Validation paths:** Relationship predicates, managed-origin authority checks, and revalidation in graph consumers.
- **Bypass or degradation paths:** Generic reflections remain a separate weaker category. Omitting a governed protocol does not confer its authority. Existing policy/learning paths do not constitute a promotion route for these governed interpretations.
- **Preserved form:** Original assistant output, rejected attempts, and canonical accepted relationship events.
- **Promoted form:** Authoritative scoped graph relationships; selected context can influence subsequent model output, but that influence is not a governed policy transition.
- **Integrity tier:** Scoped relational and governance integrity; meaning and behavioral benefit unresolved.
- **Coverage status:** Named protocols have recording and consumer checks in the inspected lifecycle. No mandatory experience-to-policy consequence path was established.
- **Enforcement status:** Exact role and authority predicates are enforced for the inspected protocols; no predicate establishes that a proposed lesson is effective.
- **Strongest supported conclusion:** Governed reinterpretation lineage is implemented in scope; tested behavioral revision from that lineage remains proposed.
- **Implementation evidence:** [EventLog routing](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/event_log.py:810), [MemeGraph](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/meme_graph.py:193), [isolation test](/home/scott/Development/persistent-mind-model-v1.0/pmm/tests/test_reflection_reinterpretation_v1.py:395).
- **Relevant tests:** `pmm/tests/test_commitment_outcome_v1.py` and `pmm/tests/test_reflection_reinterpretation_v1.py`; included in the passing set, covering malformed candidates, forged authority, idempotency, lineage, reopen behavior, and isolation in their fixtures.
- **Post-change verification:** Not applicable; no runtime change. No empirical behavior-change experiment performed.
- **Proposed changes:** Explicit candidate-procedure evaluation, governed promotion, and decision-time application with recorded policy provenance.

### D. Scheduled activity and diagnostic adaptation are bounded capabilities

- **Repository state:** Same audited revision; initially clean.
- **Claimed guarantee:** PMM can independently fulfill general commitments and improve its strategies from their outcomes.
- **Actual mechanism:** Supervisor stimuli, kernel rules, named internal goals, idle-monitor execution, operational policy suggestions, and lexical/temporal self-model signals.
- **Production paths:** `run_tick`, `decide_next_action`, `execute_internal_goal`, `ExecBindRouter`, ordinary and kernel reflection producers, meta-policy emission.
- **Validation paths:** Governed recording and local configuration/dispatch checks; no general external-task completion or procedure-quality evaluator was established in these paths.
- **Bypass or degradation paths:** Unsupported executor types are ignored; internal goals are restricted; optional stale closure can close a commitment without a successful task outcome; generic reflection statistics differ from governed relationship processing.
- **Preserved form:** Ticks, metrics, internal commitments, reflections, operational outcomes, and policy-update events.
- **Promoted form:** Supported maintenance decisions and threshold adaptations; model-visible diagnostic summaries.
- **Integrity tier:** Operational state handling, not general semantic learning or task fulfillment.
- **Coverage status:** No universal obligation-to-executor-to-verifier path in the inspected implementation.
- **Enforcement status:** Local rules enforce their bounded conditions; reflection-to-policy lag is not a causal or quality check.
- **Strongest supported conclusion:** Operational autonomy and bounded adaptation are implemented; general prospective agency and transferable learning remain unestablished.
- **Implementation evidence:** [kernel](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/autonomy_kernel.py:1350), [bindings](/home/scott/Development/persistent-mind-model-v1.0/pmm/runtime/bindings.py), [learning detector](/home/scott/Development/persistent-mind-model-v1.0/pmm/meta_learning/pattern_detector.py:23), [RSM](/home/scott/Development/persistent-mind-model-v1.0/pmm/core/rsm.py).
- **Relevant tests:** `pmm/tests/test_meta_learning.py` and `pmm/tests/test_mirror_rsm.py` passed in the focused run. Autonomous integration suites were located but not run for this report.
- **Post-change verification:** Not applicable; no runtime change. No live autonomous execution performed.
- **Proposed changes:** One explicit action/observation protocol, independent verification, recoverable progress, and evaluated procedural learning.

## Verification record

Command executed from the repository root:

```bash
.venv/bin/pytest -q \
  pmm/tests/test_commitment_outcome_v1.py \
  pmm/tests/test_reflection_reinterpretation_v1.py \
  pmm/tests/test_identity_adoption_v1.py \
  pmm/tests/test_terminal_outcomes.py \
  pmm/tests/test_commitment_episode_retrieval.py \
  pmm/tests/test_meta_learning.py \
  pmm/tests/test_mirror_rsm.py \
  tests/test_context_renderer.py \
  tests/test_retrieval_pipeline.py
```

Result: **67 passed in 0.57 seconds**. These tests corroborate their exercised mechanisms. They do not establish cognitive capability, comprehensive bypass resistance, or real-world outcome quality.

The decisive development target is a system that can demonstrate: **this happened; this was my interpretation; this evidence changed it; this authorized revision followed; and here is the different behavior it produced later.** PMM already preserves several parts of that chain. Completing and testing the consequential links would turn its cognitive aspiration into an operational capability.
