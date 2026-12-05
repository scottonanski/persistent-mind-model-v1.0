# Scoring report: embeddinggemma-300m-exact-v1

**Verdict: DOES NOT QUALIFY.** Qualifying means the mechanism met the v2 floor and may go on to further evaluation. It does not show that production semantic memory is fixed.

Corpus manifest `6bd40e2e68e020e252a36c722a1f43c1af10e616838da56097f9d6e864cf01a1`. Runs scored: [1, 2] (required 2).

## Failed pass marks

- run 1: PM-5 at k=3 (A1 {'q-017': True, 'q-018': False})
- run 1: PM-5 at k=5 (A1 {'q-017': True, 'q-018': False})
- run 2: PM-5 at k=3 (A1 {'q-017': True, 'q-018': False})
- run 2: PM-5 at k=5 (A1 {'q-017': True, 'q-018': False})

## Pass marks per run

| Run | PM-1 k5 | PM-1 k10 | PM-2 k5 | PM-2 k10 | PM-3 | PM-4 | PM-5 | PM-6 |
|---|---|---|---|---|---|---|---|---|
| 1 | 27/27 | 27/27 | 9/9 | 9/9 | pass | pass | FAIL | pass |
| 2 | 27/27 | 27/27 | 9/9 | 9/9 | pass | pass | FAIL | pass |
