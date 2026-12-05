"""DIAGNOSTIC ONLY, not a scored evaluation. One call of the frozen gemma4 adapter on q-018 at k=5.
Run under an external hard wall-clock limit (see the shell command in the report); no retries."""
import datetime, json, sys, time
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(E), str(E / "candidates")]
from common import Corpus, canonical_bytes, sha256_bytes
import gemma4_reads_catalogue as g
t0 = time.perf_counter()
corpus = Corpus(sys.argv[1])
inp = corpus.build_input("q-018", 5)
idx = g.prepare(inp["catalogue"], inp["profile"]["name"])  # checks the frozen model digest
out = g.discover(json.loads(json.dumps(inp)), idx, {})
rec = {"diagnostic_only": True, "query_id": "q-018", "k": 5, "mechanism_id": g.MECHANISM_ID,
       "config_sha256": sha256_bytes(canonical_bytes(g.CONFIG)), "corpus_manifest_sha256": corpus.manifest_sha256,
       "finished_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "script_wall_seconds": time.perf_counter() - t0, **out}
Path(sys.argv[2]).write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
print(rec["status"], [c["definition_ref"] for c in rec["candidates"]], round(rec["script_wall_seconds"], 1))
