"""Pre-run context check for gemma4_reads_catalogue. Runs NO evaluation and records no candidates.

  python3 -I claude-review/discovery_eval/candidates/context_check.py <corpus v2 dir>

For every query and budget the harness will send (plus the missing-entries control prompts), it builds the
exact formatted prompt the adapter sends and asks local Ollama to read it with the frozen think setting,
truncate=false and a one-token reply, which is discarded. Ollama's prompt_eval_count is the model's own token count for that prompt. The
check passes only if every prompt was accepted untruncated and prompt tokens + the frozen reply budget
(num_predict) fit inside num_ctx. Writes registrations/gemma4_context_check.json.
"""
import datetime
import json
import sys
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from common import BUDGETS, Corpus, canonical_bytes, sha256_bytes  # noqa: E402
from run_harness import MISSING_ENTRIES_CONTROL  # noqa: E402
import gemma4_reads_catalogue as g  # noqa: E402
from _shared import check_digest, ollama  # noqa: E402


def measure(cfg, prompt):
    opts = dict(cfg["options"], num_predict=1)
    try:
        r = ollama(cfg["ollama_host"], "/api/chat", {
            "model": cfg["model"], "stream": False, "truncate": False, "shift": False, "think": cfg["think"],
            "options": opts,
            "messages": [{"role": "system", "content": cfg["system_prompt"]}, {"role": "user", "content": prompt}]},
            cfg["timeout_seconds"])
    except urllib.error.HTTPError as e:
        return None, e.read().decode(errors="replace")
    return r.get("prompt_eval_count"), None


def main():
    corpus = Corpus(sys.argv[1])
    cfg = g.CONFIG
    check_digest(cfg)
    num_ctx, budget = cfg["options"]["num_ctx"], cfg["options"]["num_predict"]
    cases = []
    for qid in sorted(corpus.queries):
        for k in BUDGETS:
            inp = corpus.build_input(qid, k)
            cases.append((qid, k, inp["profile"]["name"], inp, inp["catalogue"], None))
    drop = set(MISSING_ENTRIES_CONTROL["drop"])
    reduced = [d for d in corpus.definitions if d["definition_ref"] in set(corpus.profile_refs("crowded")) - drop]
    for qid, k in MISSING_ENTRIES_CONTROL["queries"]:
        inp = corpus.build_input(qid, k)
        cases.append((qid, k, "crowded", inp, reduced, "missing_entries"))
    rows, failures = [], []
    for qid, k, prof, inp, defs, control in cases:
        if not defs:
            rows.append({"query_id": qid, "k": k, "profile": prof, "control": control, "definitions": 0,
                         "prompt_tokens": None, "note": "empty catalogue; the adapter sends no prompt"})
            continue
        prompt = g._prompt(inp, defs)
        used, err = measure(cfg, prompt)
        ok = err is None and isinstance(used, int) and used + budget <= num_ctx
        row = {"query_id": qid, "k": k, "profile": prof, "control": control, "definitions": len(defs),
               "prompt_sha256": sha256_bytes(prompt.encode()), "prompt_tokens": used,
               "headroom_after_reply_budget": None if used is None else num_ctx - budget - used, "fits": ok}
        if err:
            row["error"] = err
        rows.append(row)
        if not ok:
            failures.append(row)
        print(f"{'ok ' if ok else 'BAD'} {qid} k={k:<2} {prof:9} {control or '':16} defs={len(defs):<3} tokens={used}")
    measured = [r["prompt_tokens"] for r in rows if r.get("prompt_tokens") is not None]
    out = {
        "check": "gemma4 prompt fits num_ctx untruncated with room for the reply",
        "checked_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mechanism_id": g.MECHANISM_ID,
        "config_sha256": sha256_bytes(canonical_bytes(cfg)),
        "corpus_manifest_sha256": corpus.manifest_sha256,
        "model": cfg["model"], "model_digest": cfg["model_digest"],
        "num_ctx": num_ctx, "reply_budget_num_predict": budget, "truncate": False,
        "method": "Ollama /api/chat, truncate=false, num_predict=1, reply discarded; prompt_eval_count is the model's token count",
        "prompts_measured": len(measured),
        "max_prompt_tokens": max(measured) if measured else None,
        "min_headroom_after_reply_budget": num_ctx - budget - max(measured) if measured else None,
        "passed": not failures,
        "rows": rows,
    }
    (HERE / "registrations" / "gemma4_context_check.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{'PASSED' if not failures else 'FAILED'}: {len(measured)} prompts, max {out['max_prompt_tokens']} tokens, "
          f"num_ctx {num_ctx}, reply budget {budget}, min headroom {out['min_headroom_after_reply_budget']}")
    sys.exit(0 if not failures else 1)


if __name__ == "__main__":
    main()
