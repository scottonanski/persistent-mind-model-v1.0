"""Candidate 2: embeddinggemma:300m through local Ollama, exact cosine search over every eligible definition."""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _shared import UNAVAILABLE_HOST, check_digest, coverage, finish, load_config, ollama, unavailable  # noqa: E402

CONFIG = load_config("embeddinggemma_exact")
MECHANISM_ID = CONFIG["mechanism_id"]


def _embed(host, texts):
    r = ollama(host, "/api/embed", {"model": CONFIG["model"], "input": texts, "truncate": False,
                                    "options": CONFIG.get("options", {})}, CONFIG["timeout_seconds"])
    return r["embeddings"]


def _unit(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def prepare(definitions, profile_name):
    check_digest(CONFIG)
    order = [d["definition_ref"] for d in definitions]
    t = time.perf_counter()
    vecs = _embed(CONFIG["ollama_host"], [CONFIG["document_prefix"] + d["definition"] for d in definitions]) if definitions else []
    return {"profile": profile_name, "order": order, "vecs": dict(zip(order, (_unit(v) for v in vecs))),
            "build_seconds": time.perf_counter() - t}


def discover(inp, index, options):
    catalogue = [d["definition_ref"] for d in inp["catalogue"]]
    build = f"embeddinggemma-{CONFIG['model_digest'][:12]}-{index['profile']}-{len(index['order'])}"
    host = UNAVAILABLE_HOST if options.get("unavailable") else CONFIG["ollama_host"]
    k = inp["k"]
    if not catalogue:
        cov = coverage(catalogue, index["order"], build, rule="top-k by cosine similarity", qualified=0)
        return finish([], catalogue, index["order"], cov, {"ranking": [], "scores": {}}, {}, k, 0)
    t = time.perf_counter()
    try:
        q = _unit(_embed(host, [CONFIG["query_prefix"] + inp["query"]["text"]])[0])
    except Exception as e:  # genuine failure: report it, never substitute
        return unavailable(catalogue, index["order"], build, e)
    scores = {r: sum(a * b for a, b in zip(q, v)) for r, v in index["vecs"].items()}
    pos = {r: i for i, r in enumerate(index["order"])}
    ranked = sorted(index["order"], key=lambda r: (-scores[r], pos[r]))
    cands = [{"definition_ref": r, "score": round(scores[r], 6)} for r in ranked[:k]]
    cov = coverage(catalogue, index["order"], build, rule="top-k by cosine similarity; every indexed definition qualifies",
                   qualified=len(ranked))
    raw = {"ranking": ranked, "scores": {r: round(scores[r], 6) for r in ranked}}
    res = {"query_seconds": time.perf_counter() - t, "index_build_seconds": index["build_seconds"]}
    return finish(cands, catalogue, index["order"], cov, raw, res, k, len(ranked))


def replay(raw_output, k):
    return list(raw_output["ranking"])[:k]
