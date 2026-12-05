"""TEST DOUBLE, NOT A CANDIDATE. It reads the oracle labels to fake outputs on purpose.

Used only by synthetic_tests.py to check that run_harness.py and score.py score known behaviour
correctly: a perfect mechanism, mechanisms that miss specific questions, and mechanisms that break
specific structural rules. Its results say nothing about any real discovery method.
"""
import json
from collections import defaultdict
from pathlib import Path

TEST_DOUBLE = True
MECHANISM_ID = "oracle-test-double"
CONFIG = {"labels_path": None, "faults": {}, "search_mode": "exact"}  # replaced per scenario

_calls = defaultdict(int)
_labels = None


def configure(config):
    global CONFIG, _labels
    CONFIG = config
    _labels = {l["query_id"]: l for l in json.loads(Path(config["labels_path"]).read_text())["labels"]}
    _calls.clear()


def prepare(definitions, profile_name):
    return {"profile": profile_name, "defs": list(definitions)}


def _superseded(defs):
    newest = {}
    for d in defs:
        h = d["concept_handle"]
        newest[h] = max(newest.get(h, 0), d["version"])
    return {d["definition_ref"] for d in defs if d["version"] < newest[d["concept_handle"]]}


def discover(inp, index, options):
    F = CONFIG.get("faults", {})
    q, k = inp["query"]["query_id"], inp["k"]
    _calls[(q, k)] += 1
    call_no = _calls[(q, k)]
    lab = _labels[q]
    catalogue = [d["definition_ref"] for d in inp["catalogue"]]
    indexed = [d["definition_ref"] for d in index["defs"]]
    missing = sorted(set(catalogue) - set(indexed))
    coverage = {
        "catalogue_membership": catalogue,
        "indexed_membership": indexed,
        "index_build_id": f"test-double-{index['profile']}-{len(indexed)}",
        "search_mode": CONFIG.get("search_mode", "exact"),
        "approximation": ({"index_type": "fake-ann", "probe_setting": 8, "known_recall_limit": "unmeasured"}
                          if CONFIG.get("search_mode") == "approximate" else None),
        "searched_extent": {"kind": F.get("extent_kind", "all_indexed")},
        "unsearched": [],
        "missing_from_index": missing,
        "admission": {"rule": "top-k by fake rank", "qualified_count": None},
    }
    if options.get("unavailable"):
        cands = [{"definition_ref": indexed[0]}] if F.get("unavailable_substitute") else []
        st = ["exposed"] if cands else ["unavailable"]
        return {"candidates": cands, "status": st, "limits": {"candidate_limit_applied": False, "work_exhausted": False},
                "coverage": coverage, "raw_output": {"ranking": [c["definition_ref"] for c in cands]}, "resources": {}}

    searched = list(indexed)
    work_exhausted = False
    if options.get("work_limit"):
        searched = indexed[: options["work_limit"]]
        coverage["unsearched"] = [] if F.get("work_exhausted_no_remainder") else indexed[options["work_limit"]:]
        coverage["searched_extent"] = {"kind": "explicit", "detail": f"first {len(searched)} of {len(indexed)}"}
        work_exhausted = True

    banned = _superseded(index["defs"]) if F.get("latest_only") else set()
    groups = lab["required_groups"]
    if lab["expected_status"] == "ambiguous":
        want = [r for g in groups for r in g]
    else:
        want = [next((r for r in g if r not in banned), g[0]) for g in groups]
    qf = F.get("per_query", {}).get(q, {})
    if k in qf.get("miss", []) or (qf.get("miss_on_call") == call_no and k in qf.get("miss_on_call_k", [])):
        want = []
    if k in qf.get("drop_last_sense", []):
        want = want[:-1]
    distract = list(lab.get("known_distractors", []))
    all_pos = {r for g in groups for r in g}
    ranked = [r for r in want if r in searched and r not in banned]
    if F.get("distractor_first") and q not in F.get("distractor_first_except", []):
        ranked = [d for d in distract if d in searched] + ranked
    fillers = [r for r in searched if r not in all_pos and r not in distract and r not in ranked and r not in banned]
    ranked += fillers
    if lab["expected_status"] == "no_match" and F.get("abstain_no_match"):
        ranked = []
    cands = ranked[:k]

    if F.get("out_of_profile") and q == "q-001":
        cands = cands[:-1] + ["c_7a2c1824ff26@1"]  # crowded-only definition
    if F.get("over_k") and q == "q-005":
        cands = ranked[: k + 1]
    if F.get("duplicate") and q == "q-006" and k >= 3:
        cands = cands[:-1] + [cands[0]]

    if not catalogue:
        st = ["none_exposed"] if F.get("none_exposed_on_empty") else ["catalogue_empty"]
    else:
        st = ["exposed"] if cands else ["none_exposed"]
    qualified = len(ranked)
    coverage["admission"]["qualified_count"] = qualified
    cla = qualified > k and not (F.get("no_limit_flag") and q == "q-014")
    if cla:
        st.append("candidate_limit_applied")
    if work_exhausted:
        st.append("work_exhausted")
    if missing and not F.get("hide_missing"):
        st.append("catalogue_incomplete")
    if F.get("hide_missing"):
        coverage["missing_from_index"] = []

    out = {
        "candidates": [{"definition_ref": r, "score": 1.0 / (i + 1)} for i, r in enumerate(cands)],
        "status": st,
        "limits": {"candidate_limit_applied": cla, "work_exhausted": work_exhausted},
        "coverage": coverage,
        "raw_output": {"ranking": list(cands)},
        "resources": {"fake": True},
    }
    if F.get("leak_source_id") and q == "q-019":
        out["candidates"] and out["candidates"][0].update({"rationale": "matches s-001"})
    if F.get("forbidden_key") and q == "q-020":
        out["coverage"]["interpretation"] = "the user means the earlier note"
    if F.get("bad_replay") and q == "q-009":
        out["raw_output"] = {"ranking": list(reversed(cands))}
    return out


def replay(raw_output, k):
    return list(raw_output["ranking"])[:k]
