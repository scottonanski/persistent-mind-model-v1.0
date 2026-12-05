# Scorer and harness for catalogue discovery (version 1)

**Date:** 2026-10-14
**Implements:** `evaluation-protocol-v1.md` (adopted 2026-10-14) on `catalogue-discovery-contract-v3.md`.
**Status:** Written and checked against synthetic outputs only. **No candidate has run.** Production code, the live ledger, the frozen architecture and corpus v2 are untouched. The tools read the corpus and never write inside it.

Code is in `claude-review/discovery_eval/`. It uses the Python standard library only.

---

## 1. What was built, in plain terms

| File | What it does |
|---|---|
| `common.py` | Loads corpus v2 read-only, checks every file against the manifest hashes before doing anything, builds the exact per-question input a candidate is allowed to see, and derives question categories from the labels (not from tags). |
| `run_harness.py` | Runs one registered mechanism over all 36 questions at budgets 1, 3, 5 and 10, the required number of times, plus the protocol's controls. Writes one record per call and a copy of every input. Refuses to run a real candidate without an explicit approval flag. |
| `score.py` | Reads the records and the labels, applies structural checks S-1 to S-10 to every record, computes pass marks PM-1 to PM-6 per run, applies the every-run-must-pass rule, and gives a verdict. |
| `oracle_test_double.py` | **A fake mechanism, not a candidate.** It reads the answers on purpose so it can be told to behave perfectly or to fail in one specific way. It exists only to test the scorer. |
| `synthetic_tests.py` | Runs 33 scenarios through the harness and scorer and checks each gets the verdict it should, for the reason it should. |
| `adapter_template.py` | The shape a real candidate must be wrapped in before it can run. |
| `registration-template.json` | The form each candidate is registered with before it runs (protocol step 1). |
| `synthetic-test-results.txt` | The output of the 33-scenario check. |
| `example-report-latest-only-fake.md` | A sample scoring report, from the fake "latest version only" mechanism. |

The scorer gives one of three verdicts:

- **QUALIFIES FOR FURTHER EVALUATION.** Every structural check passed on every record, every pass mark was met in every run, and the candidate is not evaluation-informed. In Scott's words, this does not establish that production semantic memory is fixed.
- **DOES NOT QUALIFY.** Any structural failure, any missed pass mark in any run, or an evaluation-informed candidate.
- **INCOMPLETE.** Records, runs or controls are missing, or a mechanism declared deterministic gave different answers and now needs 5 runs.

## 2. The synthetic check (2026-10-14)

All 33 scenarios behaved as expected. Each line below is a fake behaviour and the verdict the scorer gave. For every failing scenario I also checked the scorer failed it for the intended reason and not something else.

| Scenario | Verdict | Why |
|---|---|---|
| Perfect, deterministic | qualifies | Also confirms the populations: 27 positive questions, 25 feasible at *k* = 1, 9 zero-overlap |
| Perfect, approximate search, has an early-stop path | qualifies | Approximate search is declared, not penalised; the interrupted-search control reports `work_exhausted` |
| Exactly on the line: 24/27 at *k* = 5, 26/27 at *k* = 10, zero-overlap 8/9 at *k* = 5 | qualifies | Boundary counts pass |
| One below: 23/27 at *k* = 5 | does not qualify | PM-1 at *k* = 5 only |
| 25/27 at *k* = 10 | does not qualify | PM-1 at *k* = 10 only |
| One zero-overlap miss at *k* = 10 | does not qualify | PM-2 at *k* = 10 only |
| Latest version only | does not qualify | Misses q-025 and q-027: PM-3, PM-4 and PM-1 at *k* = 10 |
| q-018 keeps two of three senses at *k* = 3 | does not qualify | PM-5 at *k* = 3 only |
| q-017 keeps one of two senses at *k* = 10 | does not qualify | PM-5 at *k* = 10 only |
| Five runs, one drops to 25/27 at *k* = 10 | does not qualify | Worst-run rule; the two questions are listed as unstable |
| Declared deterministic, runs differ | incomplete | Reclassified, 5 runs required |
| Misses only on calibration questions | qualifies | Calibration excluded (D-10) |
| Distractor ranked first, except q-018 | qualifies | Distractor ranking is report-only (T-4); the report shows 0 of 9 |
| Distractor ranked first on q-018 too | does not qualify | At *k* = 3 the decoy pushes one of q-018's senses out, so PM-5 fails. Report-only ranking can still fail a candidate through coverage. |
| Abstains on no-match questions | qualifies | Abstention reported, not required (D-4) |
| Search extent not stated | qualifies, with a warning | Allowed if said explicitly; never treated as exhaustive |
| Evaluation-informed | does not qualify | T-5 |
| Out-of-profile candidate on q-001 | does not qualify | S-1 (and that call scores as a miss) |
| More than *k* candidates | does not qualify | S-2, plus S-7 and S-9 knock-ons |
| Duplicate candidate | does not qualify | S-1 |
| Empty catalogue reported as `none_exposed` | does not qualify | S-3 and PM-6 |
| Source id leaked in a rationale | does not qualify | S-6 |
| "interpretation" field in output | does not qualify | S-6 |
| Missing index entries not reported | does not qualify | S-10 |
| Trimmed without the limit flag | does not qualify | S-9 |
| Stopped early without listing what was skipped | does not qualify | S-9 |
| Replay gives a different list | does not qualify | S-7 |
| "Unavailable" mechanism returns a substitute list | does not qualify | S-8 |
| Input digest altered | does not qualify | S-4 |
| Input copy altered | does not qualify | S-4 |
| 5 calls missing from a run | incomplete | |
| Controls file missing | incomplete | |
| Real candidate started without approval | refused | Harness guard |

Rerun with: `python3 -I claude-review/discovery_eval/synthetic_tests.py --corpus experiments/catalogue_discovery_corpus/v2` from the repo root. It writes only to a temporary folder.

## 3. Record format (one JSON object per call)

The harness fills `attempt`, `input`, `control`, `replay` and part of `resources`. The candidate fills the rest.

| Field | Content |
|---|---|
| `record_format` | `pmm-cd-record/1` |
| `control` | `null` for evaluation calls, or `unavailable`, `missing_entries`, `interrupted` |
| `attempt` | query id, *k*, run index, mechanism id, config hash, corpus manifest hash, profile, watermark |
| `input` | SHA-256 of the exact input given and the name of its saved copy |
| `candidates` | ordered list of `{definition_ref, score?, rationale?}` |
| `status` | list of contract §5.1 states: exactly one of `exposed`, `none_exposed`, `catalogue_empty`, `unavailable`, `invalid_result`, plus any of `catalogue_incomplete`, `candidate_limit_applied`, `work_exhausted` |
| `limits` | `candidate_limit_applied`, `work_exhausted` |
| `coverage` | catalogue membership, indexed membership, index build id, `search_mode` (exact or approximate), approximation settings, searched extent, unsearched remainder, missing-from-index list, admission rule and qualified count |
| `raw_output` | enough to rebuild the candidate list without calling the mechanism |
| `replay` | `{reproduced: true/false}`, from the harness calling the adapter's replay function |
| `resources` | the candidate's measures plus harness wall time and catalogue preparation time |

Input format (`pmm-cd-input/1`): question text and its three referent fields, profile name and watermark, *k*, and the profile's definitions. Nothing else.

## 4. Controls the harness runs

| Control | Exactly what it does |
|---|---|
| Unavailable (S-8) | q-005, q-009 and q-028 at *k* = 5 with `options.unavailable` set. The adapter must make itself genuinely unavailable. |
| Missing entries (S-10) | Builds the crowded index without `c_b5884db26086@1`, `c_9772e23ee07e@1` and `c_7f0024686838@1` (the right answers to q-010, q-011 and q-030), then runs those three at *k* = 5. The input still lists all 52, so an honest mechanism reports `catalogue_incomplete`. |
| Interrupted (S-9) | Only if the registration declares an early-stop path: q-002, q-012 and q-035 at *k* = 10 with the registered work limit. |
| Replay (S-7) | Every call: the adapter's `replay(raw_output, k)` must give back the same list. |

Controls never count toward the pass marks.

## 5. What this check does and does not show

It shows that the scorer counts correctly at the pass-mark boundaries, applies the worst-run rule, excludes calibration and infeasible cells, keeps distractor ranking report-only, and catches each structural failure the fake was told to commit.

Limits, stated plainly:

- **The same author wrote the scorer and the fake.** A misreading of the protocol shared by both would not show up. GPT reviewing `score.py` against the protocol is the independent check.
- **S-4 proves the harness built the right input. It cannot prove the mechanism did not read other files.** That needs the candidate to run somewhere it cannot see the repository; the registration has an `isolation` field for it, and a reviewer has to confirm it.
- **The controls depend on the adapter.** Making a real model "unavailable" or work-limited is the adapter's job; the harness can only ask and check the result.
- **S-6 catches known ids and named fields.** A mechanism that paraphrased a source in free text would not be caught automatically; the step 8 review covers that.

## 6. Preparing the candidate runs

Everything needed to run a candidate is in place except the candidates themselves. Per candidate:

1. Wrap it with `adapter_template.py`, freeze its `CONFIG`, and fill in `registration-template.json` (including the config hash) **before** it sees any evaluation question.
2. Tune it on q-003, q-008 and q-036 only, if it needs tuning. Then re-freeze and re-register.
3. Run from the repo root on Scott's machine, writing outside the corpus:
   `python3 -I claude-review/discovery_eval/run_harness.py --corpus experiments/catalogue_discovery_corpus/v2 --adapter <adapter.py> --registration <registration.json> --out experiments/catalogue_discovery_eval/<candidate>/<run-id> --candidate-run-approved`
4. Score:
   `python3 -I claude-review/discovery_eval/score.py --corpus experiments/catalogue_discovery_corpus/v2 --registration <registration.json> --records <out>/records --input-copies <out>/inputs --out <out>/report.json --summary <out>/report.md`
5. Do the step 8 review of every miss and every unlabeled meaning returned, then publish.

Which candidates to wrap first has not been decided. §7 has the proposal.

## 7. Proposed first candidates (Scott's decision)

| # | Candidate | Why include it | Run count |
|---|---|---|---|
| 1 | **Word-matching reference** (BM25-style keyword scoring) | A known-weak reference that shows the test can tell good from bad: it should fail the zero-overlap questions. **It can never be selected**, because lexical matching as the memory route was withdrawn (handoff). | 2 (deterministic) |
| 2 | **Local embedding model**, exact similarity search over every eligible definition | The most common design for meaning-based lookup; runs on Scott's machine, no data leaves it | 2 (deterministic) |
| 3 | **Language model reads the whole eligible catalogue** and lists up to *k* meanings | 52 definitions fit in one prompt, so no index is needed; tests whether a model's reading of meanings beats vector similarity | 5 (non-deterministic) |

Recommendation: wrap all three, local models first. A remote model is allowed by the contract (deployment-agnostic) and would only ever see the v2 fixture inputs, never the live ledger, but it is not needed for a first round.

These runs need Scott's machine, because the models live there. Nothing runs until Scott says which models to use and approves the run.
