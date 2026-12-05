# Installed Gemma 4 ambiguity diagnostic

The installed `gemma4:latest` build (digest `dc35e8d9c606…`) on local Ollama
`0.40.15` read all 24 definitions for each of the two fresh questions. The
run reused the numbered-choice adapter with thinking enabled, temperature
0, seed 7, and a five-choice budget. The full digest and effective settings
are in the [diagnostic registration](registration.json).

| Question | Reviewed readings found | Miss or extra choices |
| --- | --- | --- |
| Seal | 4/4. Package closure, official stamp, pressure gasket, and decorative emblem at ranks 1, 2, 3, and 5. | Authentication credential at rank 4. |
| Key | 3/4. Physical key, musical key, and authentication credential at ranks 1, 2, and 4. | Missed database-key uniqueness. Diagram legend placement was marginal at rank 3. Keynote scheduling was unrelated at rank 5. |

Both prompts passed the fit check and both results passed the adapter's
validation. The saved number-to-reference mappings replayed exactly. Total
wall time was 22.634 seconds, including model loading and verified release.
The two [review labels](../../catalogue_discovery_diagnostic/oracle.json)
remain provisional. The measured scope is one discovery pass per question
for this build. EmbeddingGemma was unavailable for this fixture.

The [summary](summary.json) points to exact ranks by concept reference.
The raw per-case results are [seal](gemma4_numbered_choices-a-001.json)
and [key](gemma4_numbered_choices-a-002.json). The [cleanup record](cleanup.json)
reports which models remained loaded after the run.

The [probe](probe.py) was run from the repository root under an external
five-minute cap, with an idle local Ollama instance. It captures the current
installed digest before generation. Repeating this command creates a new
diagnostic with the installed build recorded at the time:

```bash
timeout --signal=INT --kill-after=2s 298s .venv/bin/python \
  experiments/catalogue_discovery_diagnostic_results/2026-11-12-gemma4-local/probe.py \
  /tmp/pmm-gemma4-diagnostic-new
```
