# Example scoring report (FAKE mechanism: "latest version only" test double, not a candidate)

**Verdict: DOES NOT QUALIFY.** Qualifying means the mechanism met the v2 floor and may go on to further evaluation. It does not show that production semantic memory is fixed.

Corpus manifest `6bd40e2e68e020e252a36c722a1f43c1af10e616838da56097f9d6e864cf01a1`. Runs scored: [1, 2] (required 2).

## Failed pass marks

- run 1: PM-1 at k=10 (25 of 27, need 26; missed ['q-025', 'q-027'])
- run 1: PM-3 at k=5 (1 of 3, need 3; missed ['q-025', 'q-027'])
- run 1: PM-3 at k=10 (1 of 3, need 3; missed ['q-025', 'q-027'])
- run 1: PM-4 at k=5 (1 of 2, need 2; missed ['q-027'])
- run 1: PM-4 at k=10 (1 of 2, need 2; missed ['q-027'])
- run 2: PM-1 at k=10 (25 of 27, need 26; missed ['q-025', 'q-027'])
- run 2: PM-3 at k=5 (1 of 3, need 3; missed ['q-025', 'q-027'])
- run 2: PM-3 at k=10 (1 of 3, need 3; missed ['q-025', 'q-027'])
- run 2: PM-4 at k=5 (1 of 2, need 2; missed ['q-027'])
- run 2: PM-4 at k=10 (1 of 2, need 2; missed ['q-027'])

## Pass marks per run

| Run | PM-1 k5 | PM-1 k10 | PM-2 k5 | PM-2 k10 | PM-3 | PM-4 | PM-5 | PM-6 |
|---|---|---|---|---|---|---|---|---|
| 1 | 25/27 | 25/27 FAIL | 9/9 | 9/9 | FAIL | FAIL | pass | pass |
| 2 | 25/27 | 25/27 FAIL | 9/9 | 9/9 | FAIL | FAIL | pass | pass |
