# Fresh ambiguity diagnostic

This fixture tests whether a discovery shortlist can retain several supported
readings of a query at the same time. It uses 24 authored concept definitions
with opaque, versioned handles. Neither the production ledger nor corpus v2
is part of the fixture.

[Inputs](inputs.json) contain only definitions, questions and the candidate
budget. A reviewer received those inputs in a fresh context and independently
identified four readings of each question. That review found a fourth
reasonable reading of the seal question, so its candidate budget was raised
from three to five before any run. [Review labels](oracle.json) keep two
marginal readings of the key question separate for human adjudication. The
[manifest](manifest.json) fixes the reviewed bytes for this diagnostic.

## Comparison

From the repository root, use a new results directory outside the fixture.
With no `--run` flag the command only checks the environment:

```bash
.venv/bin/python experiments/catalogue_discovery_diagnostic/run.py --out /tmp/pmm-ambiguity-preflight
```

Once preflight passes, the model comparison has an external 300-second stop.
Run it against an idle Ollama instance reserved for the diagnostic:

```bash
timeout --signal=INT --kill-after=2s 298s .venv/bin/python \
  experiments/catalogue_discovery_diagnostic/run.py --run --out /tmp/pmm-ambiguity-run
```

- Use the same inputs, catalogue order and five-slot budget for both registered
  candidates. Supply the adapter with definitions and the current query only.
- Record the registration and input hashes, installed model digest and provider
  version, preparation and query time, returned candidate order, and coverage
  and failure status. Compare replayed references with the original output.
- Evaluate only after saving the candidate results. Report the positions and
  count of the four supported readings, marginal choices and any other choices.
  A result covering four out of four on each case would be a useful diagnostic
  observation. Qualification still requires a separate reviewed evaluation
  with the controls and repetitions in the adopted protocol.
- Use one five-minute wall clock limit covering preflight, loading, all calls
  and cleanup. Before starting, verify matching registered models and provider,
  and check that the runners are idle. Allow at most 260 seconds for the work
  and reserve the remaining time to stop the worker, release only the models it
  loaded, and verify release. The numbered Gemma adapter needs an exact prompt
  fit check for each case with truncation and shifting disabled. Save completed
  results as they finish. Mark a timeout or invalid result explicitly. A
  missing case record means no result was obtained for that case.

[November 12 preflight](preflight-2026-11-12.json) found neither original
registered model installed. The [installed-model diagnostic](../catalogue_discovery_diagnostic_results/2026-11-12-gemma4-local/README.md)
then used the local `gemma4:latest` build on Ollama `0.40.15` with its
own recorded configuration. It tested the same two frozen cases.

See the [selection record](../../docs/CATALOGUE-DISCOVERY-SELECTION.md) for the
saved v2 results and current production status.
