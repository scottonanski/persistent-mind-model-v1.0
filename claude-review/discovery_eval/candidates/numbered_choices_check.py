"""Model-free check of gemma4_numbered_choices: choice mapping, replay and strict rejection, with Ollama MOCKED.
Loads no model and produces no evaluation result. Uses calibration question q-003, the empty profile (q-024),
and the unavailable / missing-entries paths.

  python3 -I numbered_choices_check.py <corpus v2 dir>
"""
import io
import json
import sys
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import _shared  # noqa: E402
from common import RECORD_FORMAT, Corpus, canonical_bytes, sha256_bytes  # noqa: E402
from score import Checker  # noqa: E402

FAKE_DIGEST = "mockdigest0000"
_shared.installed_digest = lambda h, m, timeout=30: FAKE_DIGEST
import gemma4_numbered_choices as m  # noqa: E402

m.CONFIG["model_digest"] = FAKE_DIGEST
SENT = []
REPLY = {}


def fake_stream(host, payload, timeout):
    if host == _shared.UNAVAILABLE_HOST:
        raise ConnectionRefusedError("mock closed port")
    SENT.append(payload)
    if REPLY.get("overflow"):
        raise urllib.error.HTTPError(host, 400, "Bad Request", {},
                                     io.BytesIO(b'{"error":"request exceeds the available context size"}'))
    return {"message": {"content": REPLY["content"], "thinking": "mock thinking"},
            "prompt_eval_count": REPLY.get("prompt_eval_count", 100), "eval_count": 5,
            "done_reason": REPLY.get("done_reason", "stop"), "streamed_pieces": {"thinking": 3, "answer": 5}}


m.ollama_chat_stream = fake_stream

corpus = Corpus(sys.argv[1])
_, oracle_ids = corpus.load_oracle()
reg = {"mechanism_id": m.MECHANISM_ID, "config_sha256": sha256_bytes(canonical_bytes(m.CONFIG))}
chk = Checker(corpus, None, oracle_ids, reg, None)
results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'ok ' if cond else 'BAD'} {name}{'  ' + str(detail) if detail else ''}")


def prof(p, drop=()):
    refs = set(corpus.profile_refs(p)) - set(drop)
    return m.prepare([d for d in corpus.definitions if d["definition_ref"] in refs], p)


def rec(q, k, idx, opts=None, control=None, content=None, **reply):
    REPLY.clear()
    REPLY.update(reply)
    if content is not None:
        REPLY["content"] = content if isinstance(content, str) else json.dumps(content)
    inp = corpus.build_input(q, k)
    body = m.discover(json.loads(json.dumps(inp)), idx, dict(opts or {}))
    p = inp["profile"]
    r = {"record_format": RECORD_FORMAT, "control": control,
         "attempt": {"query_id": q, "k": k, "run_index": 1, **reg, "corpus_manifest_sha256": corpus.manifest_sha256,
                     "profile": p["name"], "watermark": p["watermark"]},
         "input": {"sha256": sha256_bytes(canonical_bytes(inp)), "copy": "x"}, **body}
    # replay goes through a JSON round trip, as it would from a saved record
    saved = json.loads(json.dumps(r["raw_output"]))
    r["replay"] = {"reproduced": m.replay(saved, k) == [c["definition_ref"] for c in r["candidates"]]}
    return r


crowded = prof("crowded")
defs = crowded["defs"]
n = len(defs)

# --- mapping ---------------------------------------------------------------
check("choice_map numbers every indexed definition 1..N in supplied order",
      crowded["choice_map"] == {str(i): d["definition_ref"] for i, d in enumerate(defs, 1)}, f"N={n}")
check("mapping is deterministic", prof("crowded")["choice_map"] == crowded["choice_map"])
check("mapping is one-to-one", len(set(crowded["choice_map"].values())) == n)
r = rec("q-003", 5, crowded, content={"choices": [3, 1, n], "number_relevant": 3})
p = SENT[-1]["messages"][1]["content"]
check("prompt shows numbers, not IDs", "1: " + defs[0]["definition"] in p and not any(d["definition_ref"] in p for d in defs))
sch = SENT[-1]["format"]["properties"]["choices"]
check("schema limits choices to 1..N, at most k, unique",
      sch["items"]["enum"] == list(range(1, n + 1)) and sch["maxItems"] == 5 and sch["uniqueItems"] is True)
check("valid choices map to exact refs in order",
      [c["definition_ref"] for c in r["candidates"]] == [defs[2]["definition_ref"], defs[0]["definition_ref"],
                                                         defs[-1]["definition_ref"]], r["status"])
check("valid reply passes the structural checker", not chk.structural(r), chk.structural(r))
check("raw_output keeps choices and choice_map for replay",
      r["raw_output"]["choices"] == [3, 1, n] and r["raw_output"]["choice_map"] == crowded["choice_map"])
check("replay reproduces candidates from the saved record without the model", r["replay"]["reproduced"])
r = rec("q-003", 3, crowded, content={"choices": [2, 4, 6], "number_relevant": 9})
check("number_relevant > k sets candidate_limit_applied",
      r["status"] == ["exposed", "candidate_limit_applied"] and not chk.structural(r), r["status"])
r = rec("q-003", 5, crowded, content={"choices": [], "number_relevant": 0})
check("empty choice list is none_exposed", r["status"] == ["none_exposed"] and not chk.structural(r), r["status"])

# --- strict rejection (each must be invalid_result with no candidates, nothing corrected) ------------------
bad = {
    "choice 0": {"choices": [0, 1], "number_relevant": 2},
    "choice N+1": {"choices": [1, n + 1], "number_relevant": 2},
    "negative choice": {"choices": [-1], "number_relevant": 1},
    "repeated choice": {"choices": [2, 2], "number_relevant": 2},
    "more than k (k=3)": {"choices": [1, 2, 3, 4], "number_relevant": 4},
    "string number": {"choices": ["3"], "number_relevant": 1},
    "zero-padded string '05'": {"choices": ["05"], "number_relevant": 1},
    "float 3.0": {"choices": [3.0], "number_relevant": 1},
    "float 2.5": {"choices": [2.5], "number_relevant": 1},
    "boolean true": {"choices": [True], "number_relevant": 1},
    "a definition_ref instead of a number": {"choices": [defs[0]["definition_ref"]], "number_relevant": 1},
    "an invented ID": {"choices": ["c_05e440be29d2d@1"], "number_relevant": 1},
    "old refs field instead of choices": {"refs": [defs[0]["definition_ref"]], "number_relevant": 1},
    "missing number_relevant": {"choices": [1]},
    "negative number_relevant": {"choices": [1], "number_relevant": -1},
    "choices not a list": {"choices": 3, "number_relevant": 1},
    "malformed JSON": '{"choices": [1, 2',
}
for label, content in bad.items():
    r = rec("q-003", 3, crowded, content=content)
    ok = r["status"] == ["invalid_result"] and r["candidates"] == [] and r["raw_output"]["choices"] == [] \
        and r["replay"]["reproduced"] and not chk.structural(r)
    check(f"rejects {label}", ok, f"{r['status']} {r['raw_output'].get('error')}")
r = rec("q-003", 3, crowded, content={"choices": [1], "number_relevant": 1}, done_reason="length")
check("rejects a reply cut off (done_reason=length)", r["status"] == ["invalid_result"], r["raw_output"].get("error"))
r = rec("q-003", 3, crowded, content={"choices": [1], "number_relevant": 1}, prompt_eval_count=16384)
check("rejects a context overrun", r["status"] == ["invalid_result"], r["raw_output"].get("error"))
r = rec("q-003", 3, crowded, overflow=True)
check("rejects a prompt too long for num_ctx", r["status"] == ["invalid_result"] and not chk.structural(r),
      r["raw_output"].get("error"))
r = rec("q-003", 3, crowded, content={"choices": [1], "number_relevant": 1})
check("rejected replies keep the raw response, thinking and choice_map",
      all(k in rec("q-003", 3, crowded, content={"choices": [0], "number_relevant": 1})["raw_output"]
          for k in ("response", "thinking", "choice_map", "error")))

# --- harness paths -----------------------------------------------------------
r = rec("q-024", 5, prof("empty"))
check("empty profile gives catalogue_empty without calling the model",
      r["status"] == ["catalogue_empty"] and not chk.structural(r), r["status"])
r = rec("q-003", 5, crowded, {"unavailable": True}, "unavailable")
check("unavailable control", r["status"] == ["unavailable"] and not chk.structural(r), r["status"])
drop = ["c_b17743b16056@1"]
reduced = prof("crowded", drop)
check("missing-entries: numbering covers only indexed definitions",
      len(reduced["choice_map"]) == n - 1 and drop[0] not in reduced["choice_map"].values())
r = rec("q-003", 5, reduced, None, "missing_entries", content={"choices": [1, 2], "number_relevant": 2})
check("missing-entries control flags catalogue_incomplete",
      "catalogue_incomplete" in r["status"] and not chk.structural(r), r["status"])
r = rec("q-003", 5, reduced, None, "missing_entries", content={"choices": [n], "number_relevant": 1})
check("missing-entries: old number N is now out of range and rejected", r["status"][0] == "invalid_result", r["status"])

print(f"\n{sum(results)} of {len(results)} checks passed" + ("" if all(results) else " -- PROBLEMS"))
sys.exit(0 if all(results) else 1)
