"""Candidate 4 (evaluation-informed): gemma4:12b reads every eligible definition and picks choice NUMBERS.

Same model, thinking and context settings as gemma4_reads_catalogue, but the model never copies IDs. Each
definition it is shown gets a local choice number 1..N, in the order the harness supplied it. The reply is
constrained by a JSON schema (integers in 1..N, at most k, unique), then checked again strictly here: a number
outside 1..N, a repeat, more than k, or anything that is not a plain integer makes the call invalid_result with
no candidates (contract §9). Valid numbers map to exact definition_refs through choice_map, which is saved in
raw_output so replay needs no model. Nothing is fuzzy-corrected. Truncation and thinking handling are as in
gemma4_reads_catalogue (config "context_rule", "thinking_record").

This candidate was designed after seeing diagnostic results on corpus v2 (config "evaluation_informed"), so its
v2 results are not independent evidence.
"""
import json
import sys
import time
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _shared import UNAVAILABLE_HOST, check_digest, coverage, finish, load_config, ollama_chat_stream, unavailable  # noqa: E402

CONFIG = load_config("gemma4_numbered_choices")
MECHANISM_ID = CONFIG["mechanism_id"]


def prepare(definitions, profile_name):
    check_digest(CONFIG)
    defs = list(definitions)
    return {"profile": profile_name, "defs": defs,
            "choice_map": {str(i): d["definition_ref"] for i, d in enumerate(defs, 1)}}


def _prompt(inp, defs):
    lines = "\n".join(f"{i}: {d['definition']}" for i, d in enumerate(defs, 1))
    return CONFIG["prompt_template"].format(k=inp["k"], question=inp["query"]["text"], definitions=lines)


def _schema(n, k):
    return {"type": "object", "properties": {
        "choices": {"type": "array", "items": {"type": "integer", "enum": list(range(1, n + 1))},
                    "maxItems": k, "uniqueItems": True},
        "number_relevant": {"type": "integer"}}, "required": ["choices", "number_relevant"]}


def _plain_int(x):
    return type(x) is int  # excludes bool, float, str


def check_choices(parsed, n, k):
    """(choices, number_relevant, None) when the reply follows the rules exactly; else (None, None, why)."""
    if not isinstance(parsed, dict) or "choices" not in parsed or "number_relevant" not in parsed:
        return None, None, "reply lacks choices or number_relevant"
    ch, n_rel = parsed["choices"], parsed["number_relevant"]
    if not isinstance(ch, list) or not all(_plain_int(x) for x in ch):
        return None, None, "choices must be a list of plain integers"
    if not _plain_int(n_rel) or n_rel < 0:
        return None, None, "number_relevant must be a non-negative integer"
    if any(x < 1 or x > n for x in ch):
        return None, None, f"choice outside 1..{n}"
    if len(set(ch)) != len(ch):
        return None, None, "repeated choice"
    if len(ch) > k:
        return None, None, f"{len(ch)} choices, more than k={k}"
    return ch, n_rel, None


def discover(inp, index, options):
    catalogue = [d["definition_ref"] for d in inp["catalogue"]]
    indexed = [d["definition_ref"] for d in index["defs"]]
    cmap = index["choice_map"]
    build = f"gemma4nc-{CONFIG['model_digest'][:12]}-{index['profile']}-{len(indexed)}"
    k = inp["k"]
    rule = "model lists up to k choice numbers; candidate_limit_applied when it reports more relevant than k"
    if not catalogue:
        cov = coverage(catalogue, indexed, build, rule=rule, qualified=0)
        return finish([], catalogue, indexed, cov, {"ranking": [], "choices": [], "choice_map": cmap, "response": None},
                      {}, k, 0)
    host = UNAVAILABLE_HOST if options.get("unavailable") else CONFIG["ollama_host"]
    t = time.perf_counter()
    try:
        r = ollama_chat_stream(host, {
            "model": CONFIG["model"], "format": _schema(len(indexed), k), "options": CONFIG["options"],
            "think": CONFIG["think"], "truncate": CONFIG["truncate"], "shift": CONFIG["shift"],
            "messages": [{"role": "system", "content": CONFIG["system_prompt"]},
                         {"role": "user", "content": _prompt(inp, index["defs"])}]}, CONFIG["timeout_seconds"])
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        if e.code == 400 and "exceed" in body and "context" in body:
            cov = coverage(catalogue, indexed, build, rule=rule)
            return _invalid(catalogue, cov, {"ranking": [], "choices": [], "choice_map": cmap, "response": None,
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
    base = {"ranking": [], "choices": [], "choice_map": cmap, "response": text, "thinking": thinking}
    fit = _context_problem(r)
    if fit:
        return _invalid(catalogue, cov, dict(base, error=fit), res)
    try:
        parsed = json.loads(text)
    except ValueError as e:
        return _invalid(catalogue, cov, dict(base, error=repr(e)), res)
    choices, n_rel, why = check_choices(parsed, len(indexed), k)
    if why:
        return _invalid(catalogue, cov, dict(base, error=why), res)
    refs = [cmap[str(c)] for c in choices]
    cov["admission"]["qualified_count"] = max(n_rel, len(refs))
    cands = [{"definition_ref": x} for x in refs]
    return finish(cands, catalogue, indexed, cov, dict(base, ranking=refs, choices=choices), res, k,
                  max(n_rel, len(refs)))


def _context_problem(r):
    """None if the call finished inside num_ctx without truncation; else why not."""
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
    """Re-derive candidates from the saved choices and choice_map, without the model."""
    cmap = raw_output.get("choice_map") or {}
    return [cmap[str(c)] for c in raw_output.get("choices") or []][:k]
