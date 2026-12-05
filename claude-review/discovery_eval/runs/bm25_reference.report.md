# Scoring report: bm25-reference-v1

**Verdict: DOES NOT QUALIFY.** Qualifying means the mechanism met the v2 floor and may go on to further evaluation. It does not show that production semantic memory is fixed.

Corpus manifest `6bd40e2e68e020e252a36c722a1f43c1af10e616838da56097f9d6e864cf01a1`. Runs scored: [1, 2] (required 2).

## Failed pass marks

- run 1: PM-1 at k=5 (13 of 27, need 24; missed ['q-001', 'q-002', 'q-004', 'q-005', 'q-006', 'q-007', 'q-009', 'q-010', 'q-011', 'q-025', 'q-027', 'q-028', 'q-032', 'q-035'])
- run 1: PM-1 at k=10 (14 of 27, need 26; missed ['q-001', 'q-002', 'q-004', 'q-005', 'q-006', 'q-007', 'q-009', 'q-010', 'q-011', 'q-025', 'q-028', 'q-032', 'q-035'])
- run 1: PM-2 at k=5 (0 of 9, need 8; missed ['q-001', 'q-002', 'q-004', 'q-005', 'q-006', 'q-007', 'q-009', 'q-010', 'q-011'])
- run 1: PM-2 at k=10 (0 of 9, need 9; missed ['q-001', 'q-002', 'q-004', 'q-005', 'q-006', 'q-007', 'q-009', 'q-010', 'q-011'])
- run 1: PM-3 at k=5 (1 of 3, need 3; missed ['q-025', 'q-027'])
- run 1: PM-3 at k=10 (2 of 3, need 3; missed ['q-025'])
- run 1: PM-4 at k=5 (0 of 2, need 2; missed ['q-027', 'q-028'])
- run 1: PM-4 at k=10 (1 of 2, need 2; missed ['q-028'])
- run 1: PM-5 at k=3 (A1 {'q-017': True, 'q-018': False})
- run 1: PM-5 at k=5 (A1 {'q-017': True, 'q-018': False})
- run 1: PM-5 at k=10 (A1 {'q-017': True, 'q-018': False})
- run 2: PM-1 at k=5 (13 of 27, need 24; missed ['q-001', 'q-002', 'q-004', 'q-005', 'q-006', 'q-007', 'q-009', 'q-010', 'q-011', 'q-025', 'q-027', 'q-028', 'q-032', 'q-035'])
- run 2: PM-1 at k=10 (14 of 27, need 26; missed ['q-001', 'q-002', 'q-004', 'q-005', 'q-006', 'q-007', 'q-009', 'q-010', 'q-011', 'q-025', 'q-028', 'q-032', 'q-035'])
- run 2: PM-2 at k=5 (0 of 9, need 8; missed ['q-001', 'q-002', 'q-004', 'q-005', 'q-006', 'q-007', 'q-009', 'q-010', 'q-011'])
- run 2: PM-2 at k=10 (0 of 9, need 9; missed ['q-001', 'q-002', 'q-004', 'q-005', 'q-006', 'q-007', 'q-009', 'q-010', 'q-011'])
- run 2: PM-3 at k=5 (1 of 3, need 3; missed ['q-025', 'q-027'])
- run 2: PM-3 at k=10 (2 of 3, need 3; missed ['q-025'])
- run 2: PM-4 at k=5 (0 of 2, need 2; missed ['q-027', 'q-028'])
- run 2: PM-4 at k=10 (1 of 2, need 2; missed ['q-028'])
- run 2: PM-5 at k=3 (A1 {'q-017': True, 'q-018': False})
- run 2: PM-5 at k=5 (A1 {'q-017': True, 'q-018': False})
- run 2: PM-5 at k=10 (A1 {'q-017': True, 'q-018': False})

## Pass marks per run

| Run | PM-1 k5 | PM-1 k10 | PM-2 k5 | PM-2 k10 | PM-3 | PM-4 | PM-5 | PM-6 |
|---|---|---|---|---|---|---|---|---|
| 1 | 13/27 FAIL | 14/27 FAIL | 0/9 FAIL | 0/9 FAIL | FAIL | FAIL | FAIL | pass |
| 2 | 13/27 FAIL | 14/27 FAIL | 0/9 FAIL | 0/9 FAIL | FAIL | FAIL | FAIL | pass |
