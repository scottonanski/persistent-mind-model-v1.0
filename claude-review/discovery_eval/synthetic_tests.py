"""Check run_harness.py + score.py against synthetic outputs with known right answers.

Usage: python3 -I synthetic_tests.py --corpus <v2 dir> [--keep <dir>]

Every scenario uses oracle_test_double.py (a fake that reads labels on purpose) to produce a
behaviour whose correct verdict is known in advance, then checks the scorer reaches that verdict
for the right reason. No real candidate runs. Nothing is written inside the corpus directory.
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oracle_test_double as td  # noqa: E402
import run_harness  # noqa: E402
import score  # noqa: E402
from common import REGISTRATION_FORMAT, canonical_bytes, sha256_bytes  # noqa: E402

Q = "QUALIFIES FOR FURTHER EVALUATION"
NQ = "DOES NOT QUALIFY"
INC = "INCOMPLETE"


def per_query(**kw):
    return {"per_query": kw}


S = [
    # name, faults, registration overrides, post-process, expected verdict, expected text fragments
    ("perfect mechanism, deterministic", {}, {}, None, Q, []),
    ("perfect, approximate search, has early-stop path", {}, {"early_stop_path": True, "interrupt_options": {"work_limit": 20}},
     None, Q, [], "approximate"),
    ("boundary: 24/27 at k5, 26/27 at k10, zero-overlap 8/9 at k5",
     per_query(**{"q-009": {"miss": [5]}, "q-012": {"miss": [5, 10]}, "q-014": {"miss": [5]}}), {}, None, Q, []),
    ("one below: 23/27 at k5",
     per_query(**{"q-009": {"miss": [5]}, "q-012": {"miss": [5]}, "q-014": {"miss": [5]}, "q-015": {"miss": [5]}}), {}, None, NQ,
     ["PM-1 at k=5 (23 of 27, need 24"]),
    ("25/27 at k10", per_query(**{"q-012": {"miss": [10]}, "q-014": {"miss": [10]}}), {}, None, NQ, ["PM-1 at k=10 (25 of 27"]),
    ("zero-overlap miss at k10", per_query(**{"q-009": {"miss": [10]}}), {}, None, NQ, ["PM-2 at k=10 (8 of 9"]),
    ("latest-version-only bias", {"latest_only": True}, {}, None, NQ, ["PM-3 at k=5", "PM-4 at k=5"]),
    ("q-018 keeps only two senses at k3", per_query(**{"q-018": {"drop_last_sense": [3]}}), {}, None, NQ, ["PM-5 at k=3"]),
    ("q-017 keeps one sense at k10", per_query(**{"q-017": {"drop_last_sense": [10]}}), {}, None, NQ, ["PM-5 at k=10"]),
    ("worst-run rule: one of five runs drops to 25/27",
     per_query(**{"q-012": {"miss_on_call": 3, "miss_on_call_k": [10]}, "q-014": {"miss_on_call": 3, "miss_on_call_k": [10]}}),
     {"deterministic": False}, None, NQ, ["run 3: PM-1 at k=10 (25 of 27"]),
    ("declared deterministic but runs differ",
     per_query(**{"q-012": {"miss_on_call": 2, "miss_on_call_k": [10]}}), {}, None, INC, ["reclassified as non-deterministic"]),
    ("calibration misses only", per_query(**{q: {"miss": [1, 3, 5, 10]} for q in ("q-003", "q-008", "q-036")}), {}, None, Q, []),
    ("distractor ranked first, except q-018 (report only)", {"distractor_first": True, "distractor_first_except": ["q-018"]},
     {}, None, Q, []),
    ("distractor ranked first on q-018 too: pushes a sense out at k3", {"distractor_first": True}, {}, None, NQ,
     ["PM-5 at k=3"]),
    ("no-match abstention", {"abstain_no_match": True}, {}, None, Q, []),
    ("search extent not stated", {"extent_kind": "unknown"}, {}, None, Q, []),
    ("evaluation-informed candidate", {}, {"evaluation_informed": True}, None, NQ, ["evaluation-informed"]),
    ("out-of-profile candidate", {"out_of_profile": True}, {}, None, NQ, ["S-1"]),
    ("more than k candidates", {"over_k": True}, {}, None, NQ, ["S-2"]),
    ("duplicate candidate", {"duplicate": True}, {}, None, NQ, ["S-1"]),
    ("empty catalogue reported as none_exposed", {"none_exposed_on_empty": True}, {}, None, NQ, ["S-3", "PM-6"]),
    ("source id leaked", {"leak_source_id": True}, {}, None, NQ, ["S-6", "s-001"]),
    ("interpretation field in output", {"forbidden_key": True}, {}, None, NQ, ["S-6", "interpretation"]),
    ("missing index entries hidden", {"hide_missing": True}, {}, None, NQ, ["S-10"]),
    ("trimmed but no limit flag", {"no_limit_flag": True}, {}, None, NQ, ["S-9"]),
    ("stopped early without remainder", {"work_exhausted_no_remainder": True},
     {"early_stop_path": True, "interrupt_options": {"work_limit": 20}}, None, NQ, ["S-9"]),
    ("replay mismatch", {"bad_replay": True}, {}, None, NQ, ["S-7"]),
    ("unavailable mechanism returns a substitute", {"unavailable_substitute": True}, {}, None, NQ, ["S-8"]),
    ("tampered input digest", {}, {}, "tamper_digest", NQ, ["S-4"]),
    ("tampered input copy", {}, {}, "tamper_copy", NQ, ["S-4"]),
    ("missing calls", {}, {}, "drop_lines", INC, ["missing"]),
    ("controls missing", {}, {}, "drop_controls", INC, ["unavailable-mechanism control"]),
]


def post(kind, out):
    rec_dir = out / "records"
    if kind == "tamper_digest":
        p = rec_dir / "run-1.jsonl"
        lines = p.read_text().splitlines()
        r = json.loads(lines[10]); r["input"]["sha256"] = "0" * 64; lines[10] = json.dumps(r)
        p.write_text("\n".join(lines) + "\n")
    elif kind == "tamper_copy":
        p = out / "inputs" / "q-002_k5.json"
        obj = json.loads(p.read_text()); obj["catalogue"].append({"note": "extra"})
        p.write_text(json.dumps(obj))
    elif kind == "drop_lines":
        p = rec_dir / "run-2.jsonl"
        p.write_text("\n".join(p.read_text().splitlines()[:-5]) + "\n")
    elif kind == "drop_controls":
        (rec_dir / "controls.jsonl").unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--keep")
    a = ap.parse_args()
    labels = str(Path(a.corpus) / "oracle/labels.json")
    base = Path(a.keep) if a.keep else Path(tempfile.mkdtemp(prefix="pmm-cd-synth-"))
    results = []
    for i, sc in enumerate(S, 1):
        name, faults, reg_over, pp, want, frags = sc[:6]
        mode = sc[6] if len(sc) > 6 else "exact"
        cfg = {"labels_path": labels, "faults": faults, "search_mode": mode}
        td.configure(cfg)
        reg = {"registration_format": REGISTRATION_FORMAT, "mechanism_id": td.MECHANISM_ID,
               "config_sha256": sha256_bytes(canonical_bytes(cfg)), "deterministic": True,
               "early_stop_path": False, "evaluation_informed": False, "test_double": True}
        reg.update(reg_over)
        d = base / f"s{i:02d}"
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        (d / "registration.json").write_text(json.dumps(reg, indent=1))
        out = run_harness.run(a.corpus, None, d / "registration.json", d / "run", adapter=td)
        if pp:
            post(pp, out)
        rep = score.score(a.corpus, d / "registration.json", out / "records", out / "inputs")
        (d / "report.json").write_text(json.dumps(rep, indent=1, sort_keys=True, default=str))
        (d / "report.md").write_text(score.summary_md(rep))
        text = json.dumps({k: rep[k] for k in ("problems", "incomplete", "structural_failures", "failed_pass_marks")})
        ok = rep["verdict"] == want and all(f in text for f in frags)
        extra = ""
        if i == 1:  # sanity checks on the perfect run's report
            r1 = rep["per_run"]["1"]
            checks = [r1["report_only"]["k1_feasible_positive"] == 25,
                      r1["PM-1"][10]["of"] == 27, r1["PM-2"][10]["of"] == 9,
                      r1["PM-5"][3]["pass"], rep["runs"] == [1, 2]]
            ok = ok and all(checks)
            extra = f" (k=1 feasible 25, populations 27/9, runs {rep['runs']})"
        if name.startswith("distractor ranked first, except"):
            pa = rep["per_run"]["1"]["report_only"]["positive_above_distractor_when_both"][10]
            ok = ok and pa[0] == 0 and pa[1] == 9
            extra = f" (right meaning above distractor at k=10: {pa[0]} of {pa[1]})"
        if name.startswith("no-match"):
            c = rep["per_run"]["1"]["report_only"]["no_match_candidate_counts"]["q-021"]
            ok = ok and all(v == 0 for v in c.values())
        if name.startswith("search extent"):
            ok = ok and any("not stated" in w["message"] for w in rep["warnings"])
        if name.startswith("worst-run"):
            ok = ok and "q-012 k=10" in rep["unstable_cases"]
            extra = f" (unstable: {rep['unstable_cases']})"
        results.append((ok, name, want, rep["verdict"], extra))

    # Guard: a real candidate cannot run without explicit approval.
    import types
    fake = types.SimpleNamespace(MECHANISM_ID="x", CONFIG={}, TEST_DOUBLE=False)
    g = base / "guard"; g.mkdir(exist_ok=True)
    (g / "registration.json").write_text(json.dumps({"registration_format": REGISTRATION_FORMAT, "mechanism_id": "x",
                                                     "config_sha256": sha256_bytes(canonical_bytes({})), "deterministic": True}))
    try:
        run_harness.run(a.corpus, None, g / "registration.json", g / "run", adapter=fake)
        results.append((False, "real candidate blocked without approval", "refused", "ran", ""))
    except SystemExit as e:
        results.append(("approves candidate runs" in str(e), "real candidate blocked without approval", "refused", "refused", ""))

    width = max(len(r[1]) for r in results)
    for ok, name, want, got, extra in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<{width}}  expected {want:<33} got {got}{extra}")
    n_ok = sum(1 for r in results if r[0])
    print(f"\n{n_ok} of {len(results)} scenarios behaved as expected. Outputs under {base}")
    sys.exit(0 if n_ok == len(results) else 1)


if __name__ == "__main__":
    main()
