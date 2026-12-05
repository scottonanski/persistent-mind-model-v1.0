"""Checks run_harness.py checkpoint/resume with a fake adapter. Calls no model and produces no evaluation result.

Usage: python3 -I resume_test.py --corpus <v2 dir>

The fake is non-deterministic in registration (5 runs, like gemma4) and returns invalid_result for some
queries, so saved failures can be checked too. Scenarios:
  1. a clean uninterrupted run (reference);
  2. the same run interrupted mid-way, with a half-written last line left behind;
  3. resuming without --resume, or with a changed frozen config, is refused;
  4. --resume keeps every saved byte, failures included, drops only the half-written line, runs only the
     unfinished trials (each exactly once), and ends with the same trials and results as the reference;
  5. a second interruption inside the controls, then resume, then resuming a finished run calls nothing.
"""
import argparse
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_harness  # noqa: E402
from common import REGISTRATION_FORMAT, canonical_bytes, sha256_bytes  # noqa: E402

FAKE = '''
TEST_DOUBLE = True
MECHANISM_ID = "resume-test-fake"
CONFIG = {"kind": "first k refs; invalid_result on FAIL_QUERIES", "fail": ["q-004", "q-017"]}
CALLS = []
STOP_AFTER = None


def prepare(definitions, profile_name):
    return {"defs": [d["definition_ref"] for d in definitions]}


def discover(inp, index, options):
    key = (inp["query"]["query_id"], inp["k"], bool(options.get("unavailable")))
    if STOP_AFTER is not None and len(CALLS) >= STOP_AFTER:
        raise KeyboardInterrupt("simulated interruption")
    CALLS.append(key)
    cat = [d["definition_ref"] for d in inp["catalogue"]]
    cov = {"catalogue_membership": cat, "indexed_membership": index["defs"], "index_build_id": "fake",
           "search_mode": "exact", "approximation": None, "searched_extent": {"kind": "all_indexed"},
           "unsearched": [], "missing_from_index": sorted(set(cat) - set(index["defs"])),
           "admission": {"rule": "first k", "qualified_count": None}}
    lim = {"candidate_limit_applied": False, "work_exhausted": False}
    if options.get("unavailable"):
        return {"candidates": [], "status": ["unavailable"], "limits": lim, "coverage": cov,
                "raw_output": {"ranking": []}, "resources": {}}
    if inp["query"]["query_id"] in CONFIG["fail"]:
        return {"candidates": [], "status": ["invalid_result"], "limits": lim, "coverage": cov,
                "raw_output": {"ranking": [], "error": "fake failure"}, "resources": {}}
    refs = index["defs"][:inp["k"]]
    st = ["catalogue_empty"] if not cat else (["exposed"] if refs else ["none_exposed"])
    if cov["missing_from_index"]:
        st.append("catalogue_incomplete")
    return {"candidates": [{"definition_ref": r} for r in refs] if cat else [], "status": st, "limits": lim,
            "coverage": cov, "raw_output": {"ranking": refs if cat else []}, "resources": {}}


def replay(raw, k):
    return list(raw["ranking"])[:k]
'''

TIMING = ("harness_wall_seconds", "catalogue_preparation_seconds")


def load(path):
    spec = importlib.util.spec_from_file_location(f"fake_{path.parent.name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def records(out):
    """(file, key) -> record with timings removed, plus raw file bytes."""
    recs, raw = {}, {}
    for p in sorted((out / "records").glob("*.jsonl")):
        raw[p.name] = p.read_bytes()
        for line in raw[p.name].splitlines():
            r = json.loads(line)
            for t in TIMING:
                r["resources"].pop(t, None)
            a = r["attempt"]
            recs[(p.name, a["run_index"], a["query_id"], a["k"], r.get("control"))] = r
    return recs, raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    corpus = ap.parse_args().corpus
    base = Path(tempfile.mkdtemp(prefix="pmm-cd-resume-"))
    adapter_path = base / "fake_adapter.py"
    adapter_path.write_text(FAKE)
    probe = load(adapter_path)
    reg = {"registration_format": REGISTRATION_FORMAT, "mechanism_id": probe.MECHANISM_ID,
           "config_sha256": sha256_bytes(canonical_bytes(probe.CONFIG)), "deterministic": False,
           "early_stop_path": False}
    reg_path = base / "registration.json"
    reg_path.write_text(json.dumps(reg))
    results = []

    def check(name, cond, detail=""):
        results.append(cond)
        print(f"{'PASS' if cond else 'FAIL'}  {name}{'  ' + detail if detail else ''}")

    # 1. reference
    ref_ad = load(adapter_path)
    run_harness.run(corpus, str(adapter_path), reg_path, base / "ref", adapter=ref_ad)
    ref, _ = records(base / "ref")
    n_total = len(ref)
    check("reference run completes", n_total == len(set(ref)) and n_total > 0, f"{n_total} trials")
    check("reference contains failures", sum("invalid_result" in r["status"] for r in ref.values()) > 0)

    # 2. interrupted run, then a half-written line
    out = base / "run"
    ad = load(adapter_path)
    ad.STOP_AFTER = 200  # inside run-2 (144 trials per run)
    try:
        run_harness.run(corpus, str(adapter_path), reg_path, out, adapter=ad)
        check("interruption happened", False)
    except KeyboardInterrupt:
        check("interruption happened", True, f"after {len(ad.CALLS)} trials")
    first_calls = list(ad.CALLS)
    with open(out / "records" / "run-2.jsonl", "ab") as fh:
        fh.write(b'{"attempt": {"run_index": 2, "query_')
    saved, raw_before = records_without_partial(out)
    check("every finished trial was saved", len(saved) == len(first_calls), f"{len(saved)} saved")
    saved_failures = [k for k, r in saved.items() if "invalid_result" in r["status"]]
    check("saved trials include failures", len(saved_failures) > 0, f"{len(saved_failures)} failures")

    # 3. refusals
    try:
        run_harness.run(corpus, str(adapter_path), reg_path, out, adapter=load(adapter_path))
        check("refuses an existing folder without --resume", False)
    except SystemExit:
        check("refuses an existing folder without --resume", True)
    changed = load(adapter_path)
    changed.CONFIG = dict(changed.CONFIG, fail=["q-004"])
    reg2 = dict(reg, config_sha256=sha256_bytes(canonical_bytes(changed.CONFIG)))
    reg2_path = base / "registration-changed.json"
    reg2_path.write_text(json.dumps(reg2))
    try:
        run_harness.run(corpus, str(adapter_path), reg2_path, out, adapter=changed, resume=True)
        check("refuses to resume under a changed frozen config", False)
    except SystemExit as e:
        check("refuses to resume under a changed frozen config", "differs" in str(e))
    check("refusals left saved records untouched",
          (out / "records" / "run-2.jsonl").read_bytes() == raw_before["run-2.jsonl"] + b'{"attempt": {"run_index": 2, "query_')

    # 4. resume
    ad2 = load(adapter_path)
    ad2.STOP_AFTER = n_total - len(first_calls) - 4  # stop again inside the controls
    try:
        run_harness.run(corpus, str(adapter_path), reg_path, out, adapter=ad2, resume=True)
        check("second interruption happened", False)
    except KeyboardInterrupt:
        check("second interruption happened", True)
    after, raw_after = records(out)
    check("half-written line was dropped, nothing else",
          all(raw_after[f].startswith(raw_before[f]) for f in raw_before),
          "every saved byte kept")
    check("saved failures kept, not retried",
          all(after[k] == saved[k] for k in saved_failures))
    resumed_keys = [k for k in after if k not in saved]
    check("resume ran only unfinished trials", len(resumed_keys) == len(ad2.CALLS))
    log = (out / "resume_log.jsonl").read_text().splitlines()
    check("resume logged the dropped partial line", json.loads(log[0])["partial_lines_dropped"][0]["file"] == "run-2.jsonl")

    ad3 = load(adapter_path)
    run_harness.run(corpus, str(adapter_path), reg_path, out, adapter=ad3, resume=True)
    final, raw_final = records(out)
    check("second resume kept every earlier byte", all(raw_final[f].startswith(raw_after[f]) for f in raw_after))
    check("each trial ran exactly once overall", len(first_calls) + len(ad2.CALLS) + len(ad3.CALLS) == n_total,
          f"{len(first_calls)} + {len(ad2.CALLS)} + {len(ad3.CALLS)} = {n_total}")
    check("same trials as the uninterrupted run", set(final) == set(ref))
    check("same results as the uninterrupted run", all(final[k] == ref[k] for k in ref))
    check("same record order as the uninterrupted run",
          [list(records_order(base / "ref", f)) for f in sorted(raw_final)] ==
          [list(records_order(out, f)) for f in sorted(raw_final)])

    ad4 = load(adapter_path)
    run_harness.run(corpus, str(adapter_path), reg_path, out, adapter=ad4, resume=True)
    check("resuming a finished run calls nothing", ad4.CALLS == [] and records(out)[1] == raw_final)

    print(f"\n{sum(results)} of {len(results)} checks passed. Outputs under {base}")
    sys.exit(0 if all(results) else 1)


def records_without_partial(out):
    """Like records(), ignoring a trailing partial line (what a resume will drop)."""
    recs, raw = {}, {}
    for p in sorted((out / "records").glob("*.jsonl")):
        b = p.read_bytes()
        raw[p.name] = b[:b.rfind(b"\n") + 1] if not b.endswith(b"\n") else b
        for line in raw[p.name].splitlines():
            r = json.loads(line)
            for t in TIMING:
                r["resources"].pop(t, None)
            a = r["attempt"]
            recs[(p.name, a["run_index"], a["query_id"], a["k"], r.get("control"))] = r
    return recs, raw


def records_order(out, fname):
    for line in (out / "records" / fname).read_bytes().splitlines():
        r = json.loads(line)
        a = r["attempt"]
        yield (a["run_index"], a["query_id"], a["k"], r.get("control"))


if __name__ == "__main__":
    main()
