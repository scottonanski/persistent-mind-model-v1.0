"""Candidate 1: BM25 word-matching REFERENCE. Never eligible as PMM's semantic mechanism.

Scores each eligible definition by BM25 over word tokens. Its result is reported as measured,
whatever it is; if it passes, that says something about the benchmark, not that word matching
is acceptable as the memory route.
"""
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _shared import coverage, finish, load_config, unavailable  # noqa: E402

CONFIG = load_config("bm25_reference")
MECHANISM_ID = CONFIG["mechanism_id"]
TOKEN = re.compile(r"[^\W_]+")


def tok(text):
    return [t.casefold() for t in TOKEN.findall(text)]


def prepare(definitions, profile_name):
    docs = {d["definition_ref"]: tok(d["definition"]) for d in definitions}
    n = len(docs)
    df = Counter(t for toks in docs.values() for t in set(toks))
    avg = (sum(len(t) for t in docs.values()) / n) if n else 0.0
    order = [d["definition_ref"] for d in definitions]
    return {"profile": profile_name, "order": order, "docs": docs, "df": df, "n": n, "avg": avg}


def _score(index, q):
    k1, b = CONFIG["k1"], CONFIG["b"]
    out = {}
    for ref in index["order"]:
        d = index["docs"][ref]
        tf = Counter(d)
        s = 0.0
        for t in set(q):
            if t not in tf:
                continue
            idf = math.log(1 + (index["n"] - index["df"][t] + 0.5) / (index["df"][t] + 0.5))
            s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / index["avg"]))
        out[ref] = s
    return out


def discover(inp, index, options):
    catalogue = [d["definition_ref"] for d in inp["catalogue"]]
    build = f"bm25-{index['profile']}-{index['n']}"
    if options.get("unavailable"):
        return unavailable(catalogue, index["order"], build, RuntimeError("index withheld for unavailable control"))
    k = inp["k"]
    scores = _score(index, tok(inp["query"]["text"]))
    pos = {r: i for i, r in enumerate(index["order"])}
    ranked = sorted((r for r in index["order"] if scores[r] > CONFIG["min_score"]), key=lambda r: (-scores[r], pos[r]))
    cands = [{"definition_ref": r, "score": round(scores[r], 6)} for r in ranked[:k]]
    cov = coverage(catalogue, index["order"], build, rule="top-k by BM25 score; only scores above min_score qualify",
                   qualified=len(ranked))
    raw = {"ranking": ranked, "scores": {r: round(scores[r], 6) for r in index["order"]}}
    return finish(cands, catalogue, index["order"], cov, raw, {"query_tokens": len(tok(inp["query"]["text"]))}, k, len(ranked))


def replay(raw_output, k):
    return list(raw_output["ranking"])[:k]
