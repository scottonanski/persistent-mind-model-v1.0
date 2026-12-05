"""DIAGNOSTIC ONLY, EVALUATION-INFORMED. Not a scored evaluation and not independent evidence of accuracy.
One q-018 k=5 call of gemma4_numbered_choices, preceded by a fit check of that exact prompt. Run under an
external hard 300 s wall-clock limit covering everything; no retries. Writes the result file after each step."""
import datetime, json, sys, time, urllib.error
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(E), str(E / "candidates")]
from common import Corpus, canonical_bytes, sha256_bytes
from _shared import ollama
import gemma4_numbered_choices as g
t0 = time.perf_counter()
outp = Path(sys.argv[2])
rec = {"diagnostic_only": True, "evaluation_informed": True, "query_id": "q-018", "k": 5,
       "mechanism_id": g.MECHANISM_ID, "config_sha256": sha256_bytes(canonical_bytes(g.CONFIG))}
def save(): outp.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
corpus = Corpus(sys.argv[1]); rec["corpus_manifest_sha256"] = corpus.manifest_sha256
inp = corpus.build_input("q-018", 5)
idx = g.prepare(inp["catalogue"], inp["profile"]["name"])  # checks the frozen model digest
prompt = g._prompt(inp, idx["defs"])
cfg = g.CONFIG; num_ctx, budget = cfg["options"]["num_ctx"], cfg["options"]["num_predict"]
t = time.perf_counter()
try:
    r = ollama(cfg["ollama_host"], "/api/chat", {"model": cfg["model"], "stream": False, "truncate": False, "shift": False,
               "think": cfg["think"], "options": dict(cfg["options"], num_predict=1),
               "messages": [{"role": "system", "content": cfg["system_prompt"]}, {"role": "user", "content": prompt}]}, 250)
    used, err = r.get("prompt_eval_count"), None
except urllib.error.HTTPError as e:
    used, err = None, e.read().decode(errors="replace")
fits = err is None and isinstance(used, int) and used + budget <= num_ctx
rec["prompt_fit_check"] = {"prompt_sha256": sha256_bytes(prompt.encode()), "prompt_tokens": used, "num_ctx": num_ctx,
                           "reply_budget": budget, "fits": fits, "error": err,
                           "seconds_including_model_load": time.perf_counter() - t}
save()
if not fits:
    print("prompt does not fit; no call made", used, err); sys.exit(2)
out = g.discover(json.loads(json.dumps(inp)), idx, {})
rec.update(out)
rec["validation"] = {"status": out["status"], "error": out["raw_output"].get("error"),
                     "replay": g.replay(json.loads(json.dumps(out["raw_output"])), 5),
                     "replay_reproduced": g.replay(json.loads(json.dumps(out["raw_output"])), 5) == [c["definition_ref"] for c in out["candidates"]]}
rec["finished_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
rec["script_wall_seconds"] = time.perf_counter() - t0
save()
print(out["status"], out["raw_output"].get("choices"), [c["definition_ref"] for c in out["candidates"]], round(rec["script_wall_seconds"], 1))
