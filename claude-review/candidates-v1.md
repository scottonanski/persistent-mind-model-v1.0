# The three v2 candidates (version 1, prepared, not evaluated)

**Date:** 2026-10-14
**Chosen by Scott, 2026-10-14:** BM25 reference, `embeddinggemma:300m` exact search, installed `gemma4:12b` reading the eligible catalogue.
**Status:** Wrappers written and checked with the models mocked. No evaluation run has happened. Evaluation runs wait for Scott to approve them by name. Production code, the live ledger, the frozen architecture and corpus v2 are untouched.

Code: `claude-review/discovery_eval/candidates/`.

## 1. The candidates and their frozen settings

| Candidate | What it does | Settings (in `<name>.config.json`) | Runs |
|---|---|---|---|
| **BM25 reference** (`bm25_reference.py`) | Scores each eligible definition by word overlap with the question (BM25). **Reference only; never eligible as PMM's semantic mechanism.** Its result is reported as measured, whatever it is. If it passes, that tells us the benchmark may not separate word matching from meaning, and it still does not become eligible. | Lower-cased word tokens (same rule the corpus uses for zero-overlap), no stemming or stop words; k1 = 1.2, b = 0.75; only definitions sharing at least one word qualify; ties by catalogue order | 2 (deterministic) |
| **embeddinggemma:300m, exact** (`embeddinggemma_exact.py`) | Embeds every eligible definition once per profile, embeds the question, ranks all definitions by cosine similarity. Exact: every definition is compared. | Model `embeddinggemma:300m` (explicit tag), digest recorded at freeze; query prefix `task: search result \| query: `, document prefix `title: none \| text: ` (the model's documented retrieval prompts); local Ollama | 2 (deterministic; the scorer checks this and demands 5 if the runs differ) |
| **gemma4:12b reads the catalogue** (`gemma4_reads_catalogue.py`) | Sends the question and every eligible definition (16 or 52) to the model and asks for up to *k* ids, most relevant first. It asks for meanings only, never an answer. | Model `gemma4:12b` (explicit tag), digest recorded at freeze; temperature 0, seed 7, context 8192; JSON output with `refs` and `number_relevant`; prompt text frozen in the config file | 5 (treated as non-deterministic) |

Common to all three: no use of dates or versions for ranking (D-8), no tuning (none of them uses the calibration questions to adjust settings, so `calibration_used` is empty), placement local.

## 2. Choices I made that you may want to look at

1. **Gemma's prompt says "if the question could mean several different things, include meanings for each reading."** That follows the contract's requirement that discovery keep ambiguous questions open. It is not taken from the labels. Without it, a model asked for "the most relevant" meanings would tend to pick one reading. Say if you want it removed before freezing.
2. **Gemma's bad output counts against it.** If it returns an id that isn't in the list, repeats an id, or returns more than *k*, the call is recorded as `invalid_result` with no candidates (contract §9) instead of being quietly cleaned up. That scores as a miss.
3. **Gemma's "trimmed" flag comes from its own count.** The model also reports how many meanings it thinks are relevant in total. If that is more than *k*, the call is marked `candidate_limit_applied`. This is the model's self-report, and it is labelled as such.
4. **BM25 abstains when no word is shared.** It returns nothing rather than padding the list with zero-score definitions. This is reported, not required (D-4).
5. **Temperature 0 and a fixed seed for gemma** are my pick; you didn't specify settings.

## 3. Freezing (runs on your machine, no evaluation)

`freeze_candidates.py --pull` pulls `embeddinggemma:300m`. It then reads both models' digests and Ollama's version, writes them into the config files, and checks each model answers one throwaway request that has nothing to do with the corpus. Last, it writes `registrations/<candidate>.json` with the config hash and the time. From then on each wrapper refuses to run if the installed model's digest differs from the frozen one. Re-pulling a model therefore cannot silently change a candidate.

## 4. Check done so far (models mocked)

`mock_check.py` replaces Ollama with a fake and runs each wrapper on the calibration question q-003 at all four budgets, the empty catalogue (q-024), the unavailable control and the missing-entries control. For gemma it also runs a deliberately bad model reply. Every record passed the scorer's structural checks and gave the expected status: `catalogue_empty` on q-024, `unavailable` on the closed port, `catalogue_incomplete` when the index lacked a definition, and `invalid_result` on the bad reply. This checks the plumbing only. It says nothing about how good any candidate is.

## 5. The evaluation runs, when approved

For each candidate, from the repo root (`<name>` is `bm25_reference`, `embeddinggemma_exact` or `gemma4_reads_catalogue`):

```
python3 -I claude-review/discovery_eval/run_harness.py --corpus experiments/catalogue_discovery_corpus/v2 \
  --adapter claude-review/discovery_eval/candidates/<name>.py \
  --registration claude-review/discovery_eval/candidates/registrations/<name>.json \
  --out experiments/catalogue_discovery_eval/<name>/run-set-1 --candidate-run-approved
python3 -I claude-review/discovery_eval/score.py --corpus experiments/catalogue_discovery_corpus/v2 \
  --registration claude-review/discovery_eval/candidates/registrations/<name>.json \
  --records experiments/catalogue_discovery_eval/<name>/run-set-1/records \
  --input-copies experiments/catalogue_discovery_eval/<name>/run-set-1/inputs \
  --out experiments/catalogue_discovery_eval/<name>/run-set-1/report.json \
  --summary experiments/catalogue_discovery_eval/<name>/run-set-1/report.md
```

Rough size: 144 calls per run plus 6 control calls. BM25 takes seconds. Embeddinggemma needs 2 runs of quick calls. Gemma needs 5 runs, about 730 chat calls, each reading up to 52 definitions; at a few seconds per call on local hardware that is likely tens of minutes to a couple of hours. That is an estimate, not a measurement.
