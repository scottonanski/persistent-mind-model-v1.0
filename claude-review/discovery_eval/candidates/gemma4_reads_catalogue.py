"""Candidate 3: gemma4:12b through local Ollama reads every eligible definition and lists candidate meanings.

It returns definition refs only. Its output is checked strictly: any ref not in the catalogue, a
repeated ref, or more than k refs makes the call invalid_result with no candidates (contract §9),
rather than being quietly cleaned up. Thinking is on (think=true). The prompt is never truncated: Ollama is
called with truncate=false and shift=false, and a prompt rejected for length, or thinking or an answer cut off
before it finished, also makes the call invalid_result (config "context_rule"; prompt fit is checked before
scored runs by context_check.py). Thinking text is kept only in raw_output, an experiment artifact; it never
goes to PMM (config "thinking_record").
"""
import json
import sys
import time
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _shared import UNAVAILABLE_HOST, check_digest, coverage, finish, load_config, ollama_chat_stream, unavailable  # noqa: E402

CONFIG = load_config("gemma4_reads_catalogue")
MECHANISM_ID = CONFIG["mechanism_id"]


def prepare(definitions, profile_name):
    check_digest(CONFIG)
    return {"profile": profile_name, "defs": list(definitions)}


def _prompt(inp, defs):
    lines = "\n".join(f"{d['definition_ref']}: {d['definition']}" for d in defs)
    return CONFIG["prompt_template"].format(k=inp["k"], question=inp["query"]["text"], definitions=lines)


def discover(inp, index, options):
    catalogue = [d["definition_ref"] for d in inp["catalogue"]]
    indexed = [d["definition_ref"] for d in index["defs"]]
    build = f"gemma4-{CONFIG['model_digest'][:12]}-{index['profile']}-{len(indexed)}"
    k = inp["k"]
    rule = "model lists up to k refs; candidate_limit_applied when it reports more relevant than k"
    if not catalogue:
        cov = coverage(catalogue, indexed, build, rule=rule, qualified=0)
        return finish([], catalogue, indexed, cov, {"ranking": [], "response": None}, {}, k, 0)
    host = UNAVAILABLE_HOST if options.get("unavailable") else CONFIG["ollama_host"]
    schema = {"type": "object", "properties": {
        "refs": {"type": "array", "items": {"type": "string"}},
        "number_relevant": {"type": "integer"}}, "required": ["refs", "number_relevant"]}
    t = time.perf_counter()
    try:
        r = ollama_chat_stream(host, {
            "model": CONFIG["model"], "format": schema, "options": CONFIG["options"], "think": CONFIG["think"],
            "truncate": CONFIG["truncate"], "shift": CONFIG["shift"],
            "messages": [{"role": "system", "content": CONFIG["system_prompt"]},
                         {"role": "user", "content": _prompt(inp, index["defs"])}]}, CONFIG["timeout_seconds"])
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        if e.code == 400 and "exceed" in body and "context" in body:
            cov = coverage(catalogue, indexed, build, rule=rule)
            return _invalid(catalogue, cov, {"ranking": [], "response": None,
                                             "error": f"prompt rejected as too long for num_ctx: {body}"}, {})
        return unavailable(catalogue, indexed, build, e)
    except Exception as e:
        return unavailable(catalogue, indexed, build, e)
    text = r.get("message", {}).get("content", "")
    thinking = r.get("message", {}).get("thinking", "")
    pieces = r.get("streamed_pieces") or {}
    res = {"query_seconds": time.perf_counter() - t,
           # Ollama's counters describe the answer phase: its prompt includes the thinking it just produced.
           "answer_phase_prompt_tokens": r.get("prompt_eval_count"),
           "answer_tokens": r.get("eval_count"),
           # Ollama reports no thinking-token count here. These are streamed chunk counts, an estimate of tokens,
           # not a tokenizer count.
           "thinking_stream_chunks": pieces.get("thinking"),
           "answer_stream_chunks": pieces.get("answer"),
           "thinking_chars": len(thinking),
           "answer_seconds": (r.get("eval_duration") or 0) / 1e9 or None,
           "total_seconds_reported": (r.get("total_duration") or 0) / 1e9 or None}
    cov = coverage(catalogue, indexed, build, rule=rule)
    fit = _context_problem(r)
    if fit:
        return _invalid(catalogue, cov, {"ranking": [], "response": text, "thinking": thinking, "error": fit}, res)
    try:
        parsed = json.loads(text)
        refs = list(parsed["refs"])
        n_rel = int(parsed["number_relevant"])
    except Exception as e:
        return _invalid(catalogue, cov, {"ranking": [], "response": text, "thinking": thinking, "error": repr(e)}, res)
    if len(refs) > k or len(set(refs)) != len(refs) or any(x not in indexed for x in refs):
        return _invalid(catalogue, cov, {"ranking": [], "response": text, "thinking": thinking,
                                         "error": "unknown, duplicate or too many refs"}, res)
    cov["admission"]["qualified_count"] = max(n_rel, len(refs))
    cands = [{"definition_ref": x} for x in refs]
    return finish(cands, catalogue, indexed, cov, {"ranking": refs, "response": text, "thinking": thinking}, res, k, max(n_rel, len(refs)))


def _context_problem(r):
    """None if the call finished inside num_ctx without truncation; else why not. Prompt + num_predict fitting
    num_ctx is checked before scored runs (context_check.py), since the answer phase's prompt includes thinking."""
    num_ctx = CONFIG["options"]["num_ctx"]
    used = r.get("prompt_eval_count")
    if not isinstance(used, int):
        return "prompt_eval_count missing; cannot show the whole prompt was read"
    if used + (r.get("eval_count") or 0) > num_ctx:
        return f"answer phase used {used} + {r.get('eval_count')} tokens, more than num_ctx {num_ctx}"
    if r.get("done_reason") != "stop":
        return f"reply did not finish (done_reason={r.get('done_reason')!r})"
    return None


def _invalid(catalogue, cov, raw, res):
    st = ["invalid_result"] + (["catalogue_incomplete"] if cov["missing_from_index"] else [])
    return {"candidates": [], "status": st, "limits": {"candidate_limit_applied": False, "work_exhausted": False},
            "coverage": cov, "raw_output": raw, "resources": res}


def replay(raw_output, k):
    return list(raw_output["ranking"])[:k]
