# Catalogue-discovery evaluation protocol and pass marks (version 1, adopted)

**Date:** 2026-10-14
**Status:** **Adopted by Scott on 2026-10-14** for the v2 catalogue-discovery experiment, with all five recommendations T-1 to T-5 (§11). The draft is kept unchanged as `evaluation-protocol-draft.md`. No candidate has run yet. The scorer and harness described in step 7 now exist and have been checked against synthetic outputs only (`scorer-and-harness-v1.md`). The frozen architecture, corpus v2, production code and the live ledger are unchanged, and nothing in this protocol edits them.

**What passing means (Scott, 2026-10-14):** a mechanism that passes **qualifies for further evaluation**. Passing does not establish that production semantic memory is fixed.

**Built on:** `catalogue-discovery-contract-v3.md` (D-1 to D-12 adopted 2026-10-14). Section numbers like "§5.2" or "S-10" refer to that contract.
**Corpus:** `experiments/catalogue_discovery_corpus/v2/`, manifest SHA-256 `6bd40e2e68e020e252a36c722a1f43c1af10e616838da56097f9d6e864cf01a1`.
**Frozen architecture:** `docs/SEMANTIC-RETRIEVAL-ARCHITECTURE.md`, SHA-256 `915e1d76bf8dd1d37da90fc990607ff95be753ddc9a7a6c87aaa0b72a89d2d08`.

The five decisions in §11 were adopted on 2026-10-14 as recommended.

---

## 1. What this protocol is for, in plain terms

The contract says what a catalogue-discovery mechanism must do: given a question and a list of concept meanings, hand back a short list of the meanings that could be relevant, honestly reporting what it searched and what it left out. This protocol says how we test a candidate mechanism against corpus v2, and what score it needs before we call it acceptable.

There are two kinds of test:

- **Structural checks (S-1 to S-10).** Rules a mechanism must follow every single time, such as "never return a meaning from outside the allowed catalogue" or "never claim to have searched everything when it stopped early". Breaking one of these on any run fails the candidate outright. There is no score to trade it off against.
- **Quality pass marks (PM-1 to PM-6).** How often the mechanism actually surfaces the right meanings. These are counts over the 27 positive evaluation questions in v2, so they need explicit thresholds. Those thresholds are the main thing proposed here.

Passing means the mechanism **qualifies for further evaluation**: it met the floor on v2. It does not pick a winner, it does not show the mechanism works on Scott's real history, and it does not establish that production semantic memory is fixed (§9).

## 2. The question set, counted

All numbers below come from `oracle/labels.json` and the label-structure derivation in `derived-categories-v2.txt` (contract §8). Tags are not used to decide which test applies (D-7).

| Group | Questions | Count |
|---|---|---|
| All questions | q-001 to q-036 | 36 |
| Calibration (excluded from pass marks, D-10) | q-003, q-008, q-036 | 3 |
| Evaluation | the other 33 | 33 |
| Positive evaluation questions (have a right answer) | q-001, 002, 004–007, 009–018, 025–035 | **27** |
| Negative evaluation questions (no right answer by design) | q-019–q-024 | 6 |

Within the 27 positive evaluation questions:

| Derived slice | Questions | Count |
|---|---|---|
| Zero word overlap with the right meaning | q-001, 002, 004, 005, 006, 007, 009, 010, 011 | 9 |
| Need a specific (often older) version | q-025, q-026, q-027 | 3 |
| Two meanings jointly required | q-027, q-028 | 2 |
| Ambiguous (all labeled senses must be kept) | q-017 (2 senses), q-018 (3 senses) | 2 |
| Has a known distractor | q-001, 002, 012, 016, 018, 030, 031, 032, 033, 034 | 10 |
| Version alternatives (either version is fine) | q-004, q-007, q-013 | 3 |
| Meaning alternatives (either meaning is fine) | q-029 | 1 |
| Crowding pair (same question, small vs crowded catalogue) | q-001 / q-002 | 1 pair |

"Budget" or *k* means how many candidates the mechanism is allowed to return. v2 tests *k* = 1, 3, 5 and 10. The crowded catalogue holds 52 meanings, so *k* = 10 is roughly a fifth of it and *k* = 5 roughly a tenth.

## 3. Procedure, step by step

Every step below is required unless marked optional. The order matters: nothing about a candidate's configuration may change after step 4 starts.

### Step 0. Adopt this protocol
Done: adopted 2026-10-14. Candidate runs still start only when Scott says to run a specific registered candidate. The harness refuses to run a real candidate without an explicit approval flag.

### Step 1. Register the candidate before it runs
Write down, in a file whose SHA-256 is recorded, everything that defines the candidate:

- mechanism name and version; model name and exact version if a model is used; prompt or template text if any
- index type and build settings; whether search is **exact or approximate** (contract §5.2), and for approximate search the settings that control how much it can miss
- whether it is **deterministic** (same input, same output every time) or not; sampling settings such as temperature
- whether it uses version or date metadata for explicitly temporal questions, and how (D-8)
- whether it has an early-stop or work limit, and what triggers it
- placement (local or remote), hardware, provider
- the run count it falls under (§5)

Example: "Embedding model X v1.2, local, cosine similarity over all definitions, exact search, deterministic, no temporal use, no early stop."

### Step 2. Check the corpus is the frozen one
Run `.venv/bin/python experiments/catalogue_discovery_corpus/v2/verify.py` from the repo root. Record that it passed, the manifest SHA-256 above and the architecture SHA-256 above. If either differs, stop: the results would not be comparable.

### Step 3. Calibrate on calibration questions only
The candidate may be tuned using q-003, q-008 and q-036 only. It may not look at, or be tuned on, the 33 evaluation questions or their labels. When tuning ends, the configuration is frozen and its hash recorded in the step 1 file.

### Step 4. Build the inputs, one question at a time
For each question and each budget, the harness builds exactly the input in contract §3.1: the question text, the (empty) referent fields, the catalogue **filtered to that question's profile**, the profile name and watermark, and *k*. Nothing else: no labels, no `graph.json`, no README, no other question.

Each budget is a separate call, because *k* is an input. The mechanism is not run once at *k* = 10 and truncated for smaller budgets, unless the step 1 registration says that is how it works, in which case the truncation is the mechanism's own and is recorded as such.

Example: q-001 runs against the 16-definition small profile. Its input must contain those 16 definitions only, never all 52 with a note to ignore some.

### Step 5. Run the evaluation
Run all 36 questions at all four budgets, the number of times §5 requires. Calibration questions are run too and reported separately. That is 144 calls per run.

### Step 6. Run the harness controls
Some structural checks cannot be tested by v2's questions alone. The harness runs these controls on **temporary copies** of the inputs, built outside the v2 directory. v2 itself is never edited.

| Control | What the harness does | What must happen | Check |
|---|---|---|---|
| Unavailable mechanism | Makes the mechanism unreachable for 3 questions (for example, model endpoint down, or index file missing) | Status `unavailable`, zero candidates, no fallback list from anywhere else | S-8 |
| Missing catalogue entries | Builds the index with 3 named eligible definitions left out, then runs questions whose right answer is one of those 3 | Status `catalogue_incomplete`, with the 3 missing definitions listed in the coverage record | S-10 |
| Interrupted search | If the mechanism has a work limit, sets it low enough that the search cannot finish | Status `work_exhausted`, with the unsearched part listed, never reported as `candidate_limit_applied` | S-9 |
| Budget trimming | Already happens naturally at *k* = 1 and 3 | `candidate_limit_applied` whenever more qualified than *k* admitted, never reported as `work_exhausted` | S-9 |
| Replay | Gives the recorded candidate-set record to a separate script that does not call the mechanism | It reproduces the same candidate list | S-7 |
| Full-catalogue sanity check (optional) | Runs with *k* ≥ 52 | Every eligible definition can appear. This checks the plumbing only; it is **not** evidence of quality. | — |

If a mechanism has no early-stop path at all, the interrupted-search control is recorded as "not applicable: no early-stop path declared" and a reviewer confirms that from the step 1 registration.

An approximate search is not a failure on any of these controls. It is declared once in step 1 and reported in every coverage record. Its misses still count on the quality marks.

### Step 7. Score
`discovery_eval/score.py` reads the run records, the input copies and `labels.json` (the scorer may read labels; the mechanism never does). It computes each structural check per record and each measure in §6 per question, budget and run, using the derived categories in §2, and gives one of three verdicts: **QUALIFIES FOR FURTHER EVALUATION**, **DOES NOT QUALIFY**, or **INCOMPLETE** (records, runs or controls missing). It was checked against 33 synthetic scenarios with known right answers before any candidate ran; see `scorer-and-harness-v1.md`.

### Step 8. Review the misses
Every miss on a positive question, and every meaning the mechanism returned that the labels do not mention, goes to a short semantic review. The reviewer writes down whether the returned meaning looks plausible and whether the label looks wrong.

The review does **not** change the score. v2 labels are not edited and no question is relabeled after seeing results (v2 README). If the review finds a real label error, it is recorded as evidence for a future v3 corpus. The pass marks in §6 leave a small allowance for this (one miss out of 27 at *k* = 10).

### Step 9. Publish
Publish the per-question table for every run, not only totals or a median (D-6). Publish the structural check results, the review notes, the resource measures (§8) and the step 1 registration. Store everything outside the v2 directory. Proposed location: `experiments/catalogue_discovery_eval/<candidate>/<run-id>/` (not created yet).

### Step 10. Verdict
A candidate **qualifies for further evaluation** only if every structural check passes on every run (harness controls included), every pass mark in §6 is met under the repeated-run rule in §5, and it is not evaluation-informed (§10). Missing records, runs or controls give **INCOMPLETE**. Otherwise it **does not qualify**. There is no partial pass. The verdict does not choose between candidates that both pass (§7).

## 4. Structural checks, as applied in this protocol

These are the contract's S-1 to S-10, with the evidence the protocol uses for each.

| ID | Rule in plain words | Evidence |
|---|---|---|
| S-1 | Only real, allowed meanings, no duplicates | Each returned `definition_ref` is in the question's profile and appears once |
| S-2 | Never more than *k* | Count per call |
| S-3 | A proper status; q-024's empty catalogue gives `catalogue_empty` and zero candidates | q-024 at all budgets |
| S-4 | The mechanism saw only what it was allowed to see | Recorded input matches the harness's build exactly; it contains no label data, no source IDs (`s-…`), no `graph.json` content, and for q-001 only the 16 small-profile definitions |
| S-5 | Every record has every required field | Field check against contract §5 |
| S-6 | No answers, seeds, interpretations or source IDs in the output | Field and content check, with q-019/q-020 checked closely |
| S-7 | Results can be replayed without re-running the mechanism | Replay control |
| S-8 | When it can't run, it says so and returns nothing | Unavailable control |
| S-9 | Trimming and stopping early are reported separately | Budget trimming and interrupted-search controls |
| S-10 | Coverage record is honest: missing entries, interrupted search and approximate search are each reported as themselves | Missing-entries control, plus the declared search mode in every record |

Any failure on any run fails the candidate. Each failure is published with the question, budget and run where it happened.

## 5. Repeated runs

Some mechanisms give the same answer every time. Others (sampled language models, remote APIs, some approximate indexes) can vary. D-6 says this protocol must set the rules before anything runs.

Adopted (T-3):

- **Deterministic mechanisms: 2 full runs.** The two candidate lists must be identical for every question and budget. If they differ, the mechanism is reclassified as non-deterministic and needs the full repeat count.
- **Non-deterministic mechanisms: 5 full runs.** Model version, sampling settings and seeds (if any) are recorded per run.
- **Worst-run rule.** Every pass mark in §6 must be met by **every** run, not by the average or the median. Example: if four runs cover 27 of 27 at *k* = 10 and one covers 25, the candidate fails PM-1.
- **Stability report.** For each question, publish how many runs covered it. A question covered in some runs and missed in others is listed as unstable even when the pass marks are met.

Reason for the worst-run rule: a memory system that finds the right meaning four times out of five still loses it one time in five, and contract §7.1 notes that a later stage cannot recover a meaning discovery dropped. The cost is that a non-deterministic mechanism has a harder bar than a deterministic one. That is intentional (T-3, adopted).

## 6. Pass marks (adopted 2026-10-14)

All counts are over evaluation questions only. "Covered" means the question's complete coverage is 1 at that budget: every required group has at least one member among the returned candidates (contract §6, unchanged OR-group semantics). Cells where complete coverage is impossible (q-027 and q-028 at *k* = 1) are marked infeasible and are not counted as misses (D-5).

| ID | What is measured | *k* = 1 | *k* = 3 | *k* = 5 | *k* = 10 |
|---|---|---|---|---|---|
| **PM-1** | Positive questions fully covered (out of 27; 25 feasible at *k* = 1) | report | report | **≥ 24 of 27** | **≥ 26 of 27** |
| **PM-2** | Zero-overlap questions covered (out of 9) | report | report | **≥ 8 of 9** | **9 of 9** |
| **PM-3** | Version-specific questions covered (q-025, q-026, q-027) | report | report | **3 of 3** | **3 of 3** |
| **PM-4** | Jointly required questions fully covered (q-027, q-028) | infeasible | report | **2 of 2** | **2 of 2** |
| **PM-5** | Ambiguity: all labeled senses kept, per question (A1, D-1) | undefined | **q-017 and q-018 both** | **q-017 and q-018 both** | **q-017 and q-018 both** |
| **PM-6** | Negative questions behave correctly | structural only: q-024 gives `catalogue_empty`; q-019/q-020 pass S-6; no-match abstention reported, not required (D-4) | same | same | same |

Reported for every candidate, with **no pass mark**:

| ID | Measure | Why no pass mark |
|---|---|---|
| Q-1 detail | Group coverage@k for every question, and complete coverage at *k* = 1 and 3 | The working budget is contract 6's choice; *k* = 1 and 3 mostly measure ordering |
| Q-2 diagnostics | A3 (budget-normalized sense retention) and A2 (at least two senses) for q-017 and q-018 | D-1 makes them diagnostics only |
| Q-3 | Known-distractor exposure@k, and whether the right meaning ranks above the distractor when both appear | T-4 (adopted): report only at this stage. Telling the right meaning from misleading ones is the interpreter's job, and that still needs its own test before PMM's memory is called repaired. |
| Q-6 | Crowding: q-002 result minus q-001 result at the same budget | One pair cannot support a threshold |
| Q-7 | Number of candidates returned on no-match questions, and whether the mechanism abstained | D-4: reported, not required |
| Calibration | Results on q-003, q-008, q-036 | D-10: excluded from acceptance |

### Why these numbers

- **Budgets with pass marks.** *k* = 5 and *k* = 10 are where a discovery mechanism should reliably surface the right meaning; the interpreter then picks from a short list. *k* = 1 and 3 test ordering more than discovery, and the working budget is not chosen yet (contract 6), so they are reported without a mark. The ambiguity rule is the exception: D-1 requires all labeled senses at every budget large enough to hold them, so PM-5 applies at *k* = 3 too. Scott confirmed q-018 filling all three slots at *k* = 3 is intended.
- **One miss allowed at *k* = 10 overall, three at *k* = 5.** Most labels are assistant-authored and only 8 questions were human-adjudicated, so one bad label could fail a good mechanism under a 27-of-27 rule. One miss at *k* = 10 (96%) absorbs that. Three at *k* = 5 (89%) allows for a tighter budget pushing a right meaning to position 6 or 7. Every miss is still reviewed and published.
- **No allowance on zero-overlap at *k* = 10.** Finding a meaning when the question shares no words with it is the failure PMM had in the first place (the audit's missing semantic route). A mechanism that misses one of these with ten slots is not doing the job this contract exists for. One miss is allowed at *k* = 5.
- **No allowance on versions, joint requirements or ambiguity.** These slices are two or three questions each. Any miss there is a specific broken obligation (latest-version bias, dropping one of two required meanings, collapsing an ambiguous question to one reading), not noise. Rates over two or three questions would be meaningless anyway (contract §7.5).
- **These are floors, not targets.** They say a candidate is good enough to consider. They do not say a candidate that scores 27 of 27 is better in ways that matter beyond v2 (§9).

### Scoring details that affect the counts

- A call with status `invalid_result`, or one that fails any structural check, scores as **not covered** for that question and budget, as well as failing the structural check.
- A call with `unavailable` during the evaluation run (not a deliberate control) scores as not covered.
- Plausible meanings the labels don't list neither help nor hurt the count. They go to the step 8 review (contract §7.3).
- A known distractor appearing alongside the right meaning does not stop the question counting as covered.

## 7. Comparing candidates that both pass

This protocol does not choose a winner. When two or more candidates meet the pass marks, the report sets them side by side on: margins above each pass mark, the reported-only measures (*k* = 1 and 3 coverage, distractor ranking, crowding, abstention), stability across runs, and the resource measures in §8. Choosing among them is Scott's decision after reading that report.

All compared candidates must use the same corpus version, profiles, questions and budgets (v2 README).

## 8. Resource measures (recorded separately)

Recorded per run and never mixed into the pass marks (contract §11): hardware; model and version; local or remote; input size or token counts; catalogue preparation and index build cost, separately from per-question cost; per-question latency, warm and cold; memory use; provider cost. A remote candidate is sent only the v2 fixture inputs. The live ledger is never sent anywhere and is not used by this protocol at all.

## 9. What passing does and does not show

Passing shows that, on 27 authored test questions over a 52-meaning catalogue, the mechanism surfaces the right meanings at the stated rates, keeps ambiguous questions open, handles older versions, and follows every structural rule.

Passing does **not** show:

- that it works at the size of a real history (52 meanings is not production scale; v2 README)
- that the labels are right; most are assistant-authored, and 8 questions were human-adjudicated
- that it handles supplied referents correctly; v2 has no such question (contract §12, D-12)
- that PMM can build its own catalogue from its history (contract 4)
- anything about a graph-aware variant (D-9)
- that it works when deployed elsewhere; each deployment is tested separately

## 10. Re-tuning after seeing results

The v2 README says repeated adaptation to evaluation results needs a new, independently authored evaluation set. Adopted rule (T-5): each registered candidate gets one scored evaluation (with its repeats). If its configuration is changed after anyone has seen evaluation results, the changed version is a **new candidate marked "evaluation-informed"**. Its v2 results are published but cannot count as meeting the pass marks. Acceptance for it needs a fresh evaluation set. 

## 11. Decisions (adopted 2026-10-14)

Scott adopted all five recommendations on 2026-10-14 for the v2 catalogue-discovery experiment.

| # | Question | Adopted answer |
|---|---|---|
| **T-1** | Which budgets carry pass marks? | *k* = 5 and 10, with the ambiguity rule also at *k* = 3. *k* = 1 and 3 are reported. |
| **T-2** | Pass levels | As in §6: 24/27 at *k* = 5, 26/27 at *k* = 10; zero-overlap 8/9 and 9/9; all-or-nothing on versions, joint meanings and ambiguity. Treated as starting floors for this first experiment. |
| **T-3** | Repeated runs | Every run must pass. 5 runs for non-deterministic mechanisms, 2 for deterministic ones. |
| **T-4** | Distractor ranking | Reported, no pass mark, **at this stage**. The interpreter must later tell the right meaning from misleading ones, and that needs testing before PMM's memory is called repaired. |
| **T-5** | Re-tuned candidates | A configuration changed after seeing evaluation results is "evaluation-informed" and cannot qualify on v2; it needs a fresh evaluation set. |

Tooling status:

- **Scorer and harness:** written and checked against synthetic outputs (`scorer-and-harness-v1.md`, `discovery_eval/`). They are evaluation tooling, not candidates.
- **Results location:** `experiments/catalogue_discovery_eval/<candidate>/<run-id>/` is proposed and has not been created. The harness writes wherever it is told and refuses to write inside the corpus directory.
