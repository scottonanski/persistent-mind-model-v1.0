"""Structural check of the three adapters with Ollama MOCKED. Uses calibration question q-003 and the empty
profile (q-024) only, plus the unavailable and missing-entries paths. Produces no evaluation result."""
import io, json, random, sys, types, urllib.error
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import _shared
from common import Corpus, canonical_bytes, sha256_bytes, RECORD_FORMAT
from score import Checker

corpus = Corpus(sys.argv[1]); _, ids = corpus.load_oracle()
FAKE_DIGEST = "mockdigest0000"
def fake_stream(host, payload, timeout):
    r = fake_ollama(host, "/api/chat", payload, timeout)
    r["message"]["thinking"] = "mock thinking"
    r["streamed_pieces"] = {"thinking": 3, "answer": 5}
    return r
def fake_ollama(host, path, payload, timeout):
    if host == _shared.UNAVAILABLE_HOST: raise ConnectionRefusedError("mock closed port")
    if path == "/api/embed":
        return {"embeddings": [[random.Random(t).random() for _ in range(8)] for t in payload["input"]]}
    if path == "/api/chat":
        refs = [l.split(":")[0] for l in payload["messages"][1]["content"].splitlines() if l.startswith("c_")]
        k = int(payload["messages"][1]["content"].split("up to ")[1].split()[0])
        mode = MODE.get("chat", "ok")
        if mode == "overflow":  # what Ollama 0.32.1 returns with truncate=false and a prompt longer than num_ctx
            msg = b'{"error":"request (12019 tokens) exceeds the available context size (8192 tokens)"}'
            raise urllib.error.HTTPError(host + path, 400, "Bad Request", {}, io.BytesIO(msg))
        out = refs[:k] if mode != "bad" else refs[:k] + ["c_notreal@1"]
        return {"message": {"content": json.dumps({"refs": out, "number_relevant": k + 2})}, "eval_count": 1,
                "prompt_eval_count": 16384 if mode == "no_room" else 1, "done_reason": "length" if mode == "cutoff" else "stop"}
MODE = {}
_shared.ollama = fake_ollama
_shared.ollama_chat_stream = fake_stream
_shared.installed_digest = lambda h, m, timeout=30: FAKE_DIGEST
import importlib
fails = 0
for name in ("bm25_reference", "embeddinggemma_exact", "gemma4_reads_catalogue"):
    mod = importlib.import_module(name)
    for attr in ("ollama", "ollama_chat_stream", "installed_digest"):
        if hasattr(mod, attr): setattr(mod, attr, getattr(_shared, attr))
    if "model_digest" in mod.CONFIG: mod.CONFIG["model_digest"] = FAKE_DIGEST
    mod_check = types.SimpleNamespace(**{"check_digest": None})
    reg = {"mechanism_id": mod.MECHANISM_ID, "config_sha256": sha256_bytes(canonical_bytes(mod.CONFIG))}
    chk = Checker(corpus, None, ids, reg, None)
    def rec(q, k, idx, opts, control=None):
        inp = corpus.build_input(q, k)
        body = mod.discover(json.loads(json.dumps(inp)), idx, opts)
        p = inp["profile"]
        r = {"record_format": RECORD_FORMAT, "control": control,
             "attempt": {"query_id": q, "k": k, "run_index": 1, **reg, "corpus_manifest_sha256": corpus.manifest_sha256,
                         "profile": p["name"], "watermark": p["watermark"]},
             "input": {"sha256": sha256_bytes(canonical_bytes(inp)), "copy": "x"}, **body}
        r["replay"] = {"reproduced": mod.replay(r["raw_output"], k) == [c["definition_ref"] for c in r["candidates"]]}
        return r
    def prof(p): return mod.prepare([d for d in corpus.definitions if d["definition_ref"] in set(corpus.profile_refs(p))], p)
    cases = [("q-003", k, prof("crowded"), {}, None) for k in (1, 3, 5, 10)] + [("q-024", 5, prof("empty"), {}, None),
             ("q-003", 5, prof("crowded"), {"unavailable": True}, "unavailable")]
    drop = {"c_b17743b16056@1"}
    reduced = mod.prepare([d for d in corpus.definitions if d["definition_ref"] in set(corpus.profile_refs("crowded")) - drop], "crowded")
    cases.append(("q-003", 5, reduced, {}, "missing_entries"))
    for q, k, idx, opts, ctl in cases:
        r = rec(q, k, idx, opts, ctl)
        f = chk.structural(r)
        ok = not f
        if ctl == "unavailable" and name != "bm25_reference": ok = ok and r["status"] == ["unavailable"]
        if ctl == "missing_entries": ok = ok and "catalogue_incomplete" in r["status"]
        if q == "q-024": ok = ok and r["status"] == ["catalogue_empty"]
        fails += not ok
        print(f"{'ok ' if ok else 'BAD'} {name:24} {q} k={k:<2} {ctl or '':16} status={r['status']} n={len(r['candidates'])} {f}")
    if name == "gemma4_reads_catalogue":
        for mode, label in (("bad", "bad model output"), ("overflow", "prompt too long"),
                            ("no_room", "context overrun"), ("cutoff", "reply cut off")):
            MODE["chat"] = mode
            r = rec("q-003", 3, prof("crowded"), {}); f = chk.structural(r)
            ok = r["status"] == ["invalid_result"] and not f; fails += not ok
            print(f"{'ok ' if ok else 'BAD'} {name:24} q-003 k=3  {label:20} status={r['status']} {f}")
print("ALL OK" if not fails else f"{fails} problems")
