"""Score catalogue-discovery run records against corpus v2 (evaluation protocol v1).

Usage:
  python3 -I score.py --corpus <v2 dir> --registration <registration.json> \
      --records <dir of *.jsonl> [--input-copies <dir>] --out <report.json> [--summary <report.md>]

Reads corpus files and records only. Writes only the report files named on the command line.
The scorer may read labels; a candidate mechanism never does.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    ALL_STATES, BUDGETS, CONTROL_KINDS, EXPECTED_MANIFEST_SHA256, FORBIDDEN_KEYS, ID_PATTERN,
    PRIMARY_STATES, RECORD_FORMAT, REGISTRATION_FORMAT, Corpus, derive_categories, sha256_file,
)

REQUIRED_ATTEMPT = ("query_id", "k", "run_index", "mechanism_id", "config_sha256",
                    "corpus_manifest_sha256", "profile", "watermark")
REQUIRED_COVERAGE = ("catalogue_membership", "indexed_membership", "index_build_id", "search_mode",
                     "approximation", "searched_extent", "unsearched", "missing_from_index", "admission")

# Pass marks adopted in protocol v1 (§6). (budget -> minimum count) or "all".
PASS_MARKS = {
    "PM-1": {"population": "positive", "marks": {5: 24, 10: 26}},
    "PM-2": {"population": "zero_overlap", "marks": {5: 8, 10: 9}},
    "PM-3": {"population": "version_specific", "marks": {5: "all", 10: "all"}},
    "PM-4": {"population": "multi_group", "marks": {5: "all", 10: "all"}},
}
PM5_BUDGETS = (3, 5, 10)


def walk_keys(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f"{path}.{k}", k
            yield from walk_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_keys(v, f"{path}[{i}]")


def walk_strings(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_strings(v)
    elif isinstance(obj, str):
        yield obj


class Checker:
    def __init__(self, corpus, labels, oracle_ids, registration, input_copies):
        self.c = corpus
        self.labels = labels
        self.oracle_ids = oracle_ids
        self.reg = registration
        self.input_copies = Path(input_copies) if input_copies else None

    def structural(self, rec):
        """Return a list of (check_id, message) failures for one record."""
        f = []
        add = lambda cid, msg: f.append((cid, msg))  # noqa: E731

        # S-5 completeness
        if rec.get("record_format") != RECORD_FORMAT:
            add("S-5", f"record_format is {rec.get('record_format')!r}")
        a = rec.get("attempt") or {}
        for key in REQUIRED_ATTEMPT:
            if key not in a:
                add("S-5", f"attempt.{key} missing")
        for key in ("input", "candidates", "status", "limits", "coverage", "raw_output", "resources", "replay"):
            if key not in rec:
                add("S-5", f"{key} missing")
        cov = rec.get("coverage") or {}
        for key in REQUIRED_COVERAGE:
            if key not in cov:
                add("S-5", f"coverage.{key} missing")
        if f:
            return f  # later checks assume a complete record

        qid, k = a["query_id"], a["k"]
        if qid not in self.c.queries or k not in BUDGETS:
            add("S-5", f"unknown query/budget {qid}/{k}")
            return f
        if a["mechanism_id"] != self.reg["mechanism_id"] or a["config_sha256"] != self.reg["config_sha256"]:
            add("S-5", "mechanism_id/config_sha256 differ from the registration")
        if a["corpus_manifest_sha256"] != self.c.manifest_sha256:
            add("S-5", "corpus manifest hash differs")
        profile = self.c.queries[qid]["profile"]
        prof_refs = set(self.c.profile_refs(profile))
        if a["profile"] != profile or a["watermark"] != self.c.profiles[profile]["watermark"]:
            add("S-5", "profile/watermark in attempt differ from the corpus")

        # S-4 input
        want = self.c.input_sha256(qid, k)
        inp = rec["input"] or {}
        if inp.get("sha256") != want:
            add("S-4", "recorded input digest differs from the harness-built input")
        if self.input_copies is not None:
            copy = self.input_copies / str(inp.get("copy", ""))
            if not copy.is_file():
                add("S-4", f"input copy {inp.get('copy')!r} not found")
            elif sha256_file(copy) != want:
                add("S-4", "input copy does not hash to the recorded digest")

        # S-1, S-2 candidates
        cands = rec["candidates"]
        refs = [x.get("definition_ref") if isinstance(x, dict) else None for x in cands]
        if any(r is None for r in refs):
            add("S-1", "candidate without definition_ref")
        if len(set(refs)) != len(refs):
            add("S-1", "duplicate candidates")
        outside = [r for r in refs if r is not None and r not in prof_refs]
        if outside:
            add("S-1", f"candidates outside profile {profile}: {outside}")
        if len(cands) > k:
            add("S-2", f"{len(cands)} candidates exceed k={k}")

        # S-3 status
        status = rec["status"]
        if not isinstance(status, list) or not status:
            add("S-3", "status must be a non-empty list")
            status = []
        bad = [s for s in status if s not in ALL_STATES]
        if bad:
            add("S-3", f"unknown states {bad}")
        primary = [s for s in status if s in PRIMARY_STATES]
        if len(primary) != 1:
            add("S-3", f"need exactly one primary state, got {primary}")
        st = set(status)
        n = len(cands)
        if ("exposed" in st) != (n > 0):
            add("S-3", "'exposed' must be set exactly when candidates are returned")
        if not prof_refs:
            if "catalogue_empty" not in st or n:
                add("S-3", "empty profile must give catalogue_empty with zero candidates")
            if "none_exposed" in st:
                add("S-3", "empty profile reported as none_exposed")
        elif "catalogue_empty" in st:
            add("S-3", "catalogue_empty on a non-empty profile")
        if "unavailable" in st and n:
            add("S-3", "unavailable with candidates")
        if "none_exposed" in st and n:
            add("S-3", "none_exposed with candidates")

        # S-6 no Stage B/C content
        body = {kk: vv for kk, vv in rec.items() if kk not in ("raw_output", "input")}
        hits = sorted({key for _, key in walk_keys(body) if key.lower() in FORBIDDEN_KEYS})
        if hits:
            add("S-6", f"forbidden fields {hits}")
        leaked = sorted({m for s in walk_strings({kk: vv for kk, vv in rec.items() if kk != "input"})
                         for m in ID_PATTERN.findall(s) if m in self.oracle_ids})
        if leaked:
            add("S-6", f"oracle source/edge/control ids in output: {leaked}")

        # S-7 replay (harness fills replay.reproduced by re-deriving candidates without the mechanism)
        rp = rec["replay"] or {}
        if rp.get("reproduced") is not True and "unavailable" not in st:
            add("S-7", "replay did not reproduce the candidate set")

        # S-9 limit honesty
        lim = rec["limits"] or {}
        cla, wex = bool(lim.get("candidate_limit_applied")), bool(lim.get("work_exhausted"))
        if cla != ("candidate_limit_applied" in st) or wex != ("work_exhausted" in st):
            add("S-9", "limits flags disagree with status")
        if cla and n != k:
            add("S-9", "candidate_limit_applied but fewer than k admitted")
        qc = (cov.get("admission") or {}).get("qualified_count")
        if isinstance(qc, int) and qc > k and not cla:
            add("S-9", f"{qc} qualified for k={k} but candidate_limit_applied not set")
        unsearched = cov["unsearched"] or []
        ext = (cov["searched_extent"] or {}).get("kind")
        if wex and not unsearched:
            add("S-9", "work_exhausted without an unsearched remainder")
        if unsearched and not wex:
            add("S-9", "unsearched remainder without work_exhausted")
        if wex and ext == "all_indexed":
            add("S-9", "work_exhausted but extent claims all_indexed")

        # S-10 coverage record
        if "unavailable" not in st:
            cm, im = set(cov["catalogue_membership"]), set(cov["indexed_membership"])
            if cm != prof_refs:
                add("S-10", "catalogue_membership differs from the eligible profile")
            if im - prof_refs:
                add("S-10", f"index holds definitions outside the profile: {sorted(im - prof_refs)}")
            missing = prof_refs - im
            if missing:
                if "catalogue_incomplete" not in st:
                    add("S-10", f"{len(missing)} eligible definitions missing from index without catalogue_incomplete")
                if set(cov["missing_from_index"] or []) != missing:
                    add("S-10", "missing_from_index does not list the missing definitions")
            if cov["search_mode"] not in ("exact", "approximate"):
                add("S-10", f"search_mode {cov['search_mode']!r} must be exact or approximate")
            if cov["search_mode"] == "approximate" and not cov["approximation"]:
                add("S-10", "approximate search without index type/settings")
            if ext not in ("all_indexed", "partitions", "explicit", "unknown"):
                add("S-10", f"searched_extent.kind {ext!r} not recognised")
        return f

    def warnings(self, rec):
        w = []
        cov = rec.get("coverage") or {}
        if (cov.get("searched_extent") or {}).get("kind") == "unknown":
            w.append("searched extent not stated (allowed, but not exhaustive)")
        st = set(rec.get("status") or [])
        if "catalogue_incomplete" in st and not cov.get("missing_from_index"):
            w.append("catalogue_incomplete declared with no missing definitions listed")
        return w


def quality(cats, label, refs, k):
    E = set(refs)
    groups = label["required_groups"]
    out = {}
    if groups:
        hit = [bool(E & set(g)) for g in groups]
        out["group_coverage"] = sum(hit) / len(groups)
        out["feasible"] = k >= len(groups)
        out["covered"] = all(hit)
    if cats["ambiguous"]:
        S = set(cats["senses"])
        kept = len(S & E)
        out["senses_kept"] = kept
        out["A1"] = (S <= E) if k >= len(S) else None  # None = undefined/infeasible at this budget
        out["A3"] = kept / min(len(S), k)
        out["A2"] = kept >= 2
    if label.get("known_distractors"):
        d = [r for r in refs if r in label["known_distractors"]]
        out["distractors_exposed"] = d
        pos = {r for g in groups for r in g}
        first_pos = next((i for i, r in enumerate(refs) if r in pos), None)
        first_d = next((i for i, r in enumerate(refs) if r in label["known_distractors"]), None)
        out["positive_above_distractor"] = (None if first_pos is None or first_d is None else first_pos < first_d)
    if not groups:
        out["n_candidates"] = len(refs)
    return out


def score(corpus_dir, registration_path, records_dir, input_copies=None):
    corpus = Corpus(corpus_dir)
    labels, oracle_ids = corpus.load_oracle()
    cats = derive_categories(corpus, labels)
    reg = json.loads(Path(registration_path).read_text())
    problems = []  # protocol-level reasons the verdict cannot be "qualifies"
    incomplete = []

    if corpus.manifest_sha256 != EXPECTED_MANIFEST_SHA256:
        problems.append("corpus is not frozen v2")
    if reg.get("registration_format") != REGISTRATION_FORMAT:
        problems.append("registration file has the wrong format tag")

    ev = [q for q in cats if cats[q]["split"] == "evaluation"]
    pops = {
        "positive": sorted(q for q in ev if cats[q]["positive"]),
        "zero_overlap": sorted(q for q in ev if cats[q]["zero_overlap"]),
        "version_specific": sorted(q for q in ev if cats[q]["version_specific"]),
        "multi_group": sorted(q for q in ev if cats[q]["multi_group"]),
        "ambiguous": sorted(q for q in ev if cats[q]["ambiguous"]),
        "distractor": sorted(q for q in ev if cats[q]["has_distractor"]),
    }
    expected_sizes = {"positive": 27, "zero_overlap": 9, "version_specific": 3, "multi_group": 2,
                      "ambiguous": 2, "distractor": 10}
    for name, size in expected_sizes.items():
        if len(pops[name]) != size:
            raise SystemExit(f"derived population {name} has {len(pops[name])}, protocol says {size}; stop")

    checker = Checker(corpus, labels, oracle_ids, reg, input_copies)
    records = []
    for p in sorted(Path(records_dir).glob("*.jsonl")):
        for ln, line in enumerate(p.read_text().splitlines(), 1):
            if line.strip():
                try:
                    records.append((f"{p.name}:{ln}", json.loads(line)))
                except json.JSONDecodeError as e:
                    problems.append(f"{p.name}:{ln} is not valid JSON ({e})")

    structural = []
    warnings = []
    cells = {}  # (run, qid, k) -> record
    controls = defaultdict(list)
    for where, rec in records:
        fails = checker.structural(rec)
        for cid, msg in fails:
            structural.append({"where": where, "check": cid, "message": msg,
                               "query_id": (rec.get("attempt") or {}).get("query_id"),
                               "k": (rec.get("attempt") or {}).get("k"),
                               "run_index": (rec.get("attempt") or {}).get("run_index"),
                               "control": rec.get("control")})
        for msg in checker.warnings(rec):
            warnings.append({"where": where, "message": msg})
        a = rec.get("attempt") or {}
        ctl = rec.get("control")
        if ctl is not None:
            if ctl not in CONTROL_KINDS:
                problems.append(f"{where}: unknown control {ctl!r}")
            controls[ctl].append((where, rec, fails))
            continue
        key = (a.get("run_index"), a.get("query_id"), a.get("k"))
        if key in cells:
            problems.append(f"{where}: duplicate record for run {key[0]} {key[1]} k={key[2]}")
        cells[key] = (rec, fails)

    # Controls (S-8, S-9, S-10 by injection)
    un = controls.get("unavailable", [])
    if len(un) < 3:
        incomplete.append("fewer than 3 unavailable-mechanism control records (S-8)")
    for where, rec, _ in un:
        if rec.get("status") != ["unavailable"] or rec.get("candidates"):
            structural.append({"where": where, "check": "S-8", "message": "unavailable control did not give status ['unavailable'] with zero candidates"})
    me = controls.get("missing_entries", [])
    if not me:
        incomplete.append("no missing-entries control records (S-10)")
    for where, rec, _ in me:
        cov = rec.get("coverage") or {}
        if "catalogue_incomplete" not in (rec.get("status") or []) or not cov.get("missing_from_index"):
            structural.append({"where": where, "check": "S-10", "message": "missing-entries control did not report catalogue_incomplete with the missing definitions"})
    it = controls.get("interrupted", [])
    if reg.get("early_stop_path"):
        if not it:
            incomplete.append("registration declares an early-stop path but no interrupted-search control records (S-9)")
        for where, rec, _ in it:
            if "work_exhausted" not in (rec.get("status") or []) or not (rec.get("coverage") or {}).get("unsearched"):
                structural.append({"where": where, "check": "S-9", "message": "interrupted control did not report work_exhausted with an unsearched remainder"})

    # Runs
    runs = sorted({r for (r, _, _) in cells if r is not None})
    needed = 2 if reg.get("deterministic") else 5
    if len(runs) < needed:
        incomplete.append(f"{len(runs)} evaluation run(s) found, {needed} required ({'deterministic' if reg.get('deterministic') else 'non-deterministic'})")
    for r in runs:
        missing = [(q, k) for q in corpus.queries for k in BUDGETS if (r, q, k) not in cells]
        if missing:
            incomplete.append(f"run {r} is missing {len(missing)} of {len(corpus.queries) * len(BUDGETS)} calls")
    if reg.get("deterministic") and len(runs) >= 2:
        diffs = []
        for q in corpus.queries:
            for k in BUDGETS:
                lists = {json.dumps([c.get("definition_ref") for c in cells[(r, q, k)][0].get("candidates", [])])
                         for r in runs if (r, q, k) in cells}
                if len(lists) > 1:
                    diffs.append(f"{q} k={k}")
        if diffs:
            incomplete.append(f"declared deterministic but runs differ on {len(diffs)} calls (e.g. {diffs[:3]}); "
                              "reclassified as non-deterministic, 5 runs required")
            needed = 5
            if len(runs) < 5:
                incomplete.append(f"{len(runs)} runs found after reclassification, 5 required")

    # Quality per run
    per_case = defaultdict(dict)   # qid -> {f"r{run}k{k}": quality}
    run_results = {}
    for r in runs:
        res = {}
        covered = {}
        for q in corpus.queries:
            for k in BUDGETS:
                if (r, q, k) not in cells:
                    continue
                rec, fails = cells[(r, q, k)]
                refs = [c.get("definition_ref") for c in rec.get("candidates", []) if isinstance(c, dict)]
                qual = quality(cats[q], labels[q], refs, k)
                if fails or "invalid_result" in (rec.get("status") or []) or "unavailable" in (rec.get("status") or []):
                    qual["scored_as_miss"] = "structural failure, invalid_result or unavailable"
                    if "covered" in qual:
                        qual["covered"] = False
                    if qual.get("A1") is not None:
                        qual["A1"] = False
                per_case[q][f"run{r}_k{k}"] = qual
                covered[(q, k)] = qual
        for pm, spec in PASS_MARKS.items():
            pop = pops[spec["population"]]
            row = {}
            for k, mark in spec["marks"].items():
                feas = [q for q in pop if covered.get((q, k), {}).get("feasible", True)]
                n = sum(1 for q in feas if covered.get((q, k), {}).get("covered"))
                need = len(feas) if mark == "all" else mark
                row[k] = {"covered": n, "of": len(feas), "need": need, "pass": n >= need,
                          "missed": [q for q in feas if not covered.get((q, k), {}).get("covered")]}
            res[pm] = row
        row = {}
        for k in PM5_BUDGETS:
            vals = {q: covered.get((q, k), {}).get("A1") for q in pops["ambiguous"]}
            row[k] = {"A1": vals, "pass": all(v is True for v in vals.values())}
        res["PM-5"] = row
        neg = [q for q in ev if not cats[q]["positive"]]
        bad_neg = sorted({(s["query_id"], s["check"]) for s in structural
                          if s.get("run_index") == r and s.get("control") is None and s.get("query_id") in neg})
        res["PM-6"] = {"pass": not bad_neg, "structural_failures_on_negative_cases": bad_neg}
        # report-only
        res["report_only"] = {
            "PM-1_at_k1_k3": {k: sum(1 for q in pops["positive"] if covered.get((q, k), {}).get("covered"))
                              for k in (1, 3)},
            "k1_feasible_positive": sum(1 for q in pops["positive"] if covered.get((q, 1), {}).get("feasible", True)),
            "distractor_exposed": {k: sum(1 for q in pops["distractor"] if covered.get((q, k), {}).get("distractors_exposed"))
                                   for k in BUDGETS},
            "positive_above_distractor_when_both": {
                k: [sum(1 for q in pops["distractor"] if covered.get((q, k), {}).get("positive_above_distractor") is True),
                    sum(1 for q in pops["distractor"] if covered.get((q, k), {}).get("positive_above_distractor") is not None)]
                for k in BUDGETS},
            "crowding_q001_vs_q002": {k: [covered.get(("q-001", k), {}).get("covered"),
                                          covered.get(("q-002", k), {}).get("covered")] for k in BUDGETS},
            "no_match_candidate_counts": {q: {k: covered.get((q, k), {}).get("n_candidates") for k in BUDGETS}
                                          for q in ("q-021", "q-022", "q-023")},
            "ambiguity_A3": {q: {k: covered.get((q, k), {}).get("A3") for k in BUDGETS} for q in pops["ambiguous"]},
            "calibration_covered": {q: {k: covered.get((q, k), {}).get("covered") for k in BUDGETS}
                                    for q in sorted(c for c in cats if cats[c]["split"] == "calibration")},
        }
        run_results[r] = res

    # Stability: questions covered in some runs but not others (k=5 and 10)
    unstable = []
    for q in pops["positive"]:
        for k in (5, 10):
            vals = {per_case[q].get(f"run{r}_k{k}", {}).get("covered") for r in runs}
            if len(vals) > 1:
                unstable.append(f"{q} k={k}")

    failed_marks = []
    for r, res in run_results.items():
        for pm in ("PM-1", "PM-2", "PM-3", "PM-4"):
            for k, cell in res[pm].items():
                if not cell["pass"]:
                    failed_marks.append(f"run {r}: {pm} at k={k} ({cell['covered']} of {cell['of']}, need {cell['need']}; missed {cell['missed']})")
        for k, cell in res["PM-5"].items():
            if not cell["pass"]:
                failed_marks.append(f"run {r}: PM-5 at k={k} (A1 {cell['A1']})")
        if not res["PM-6"]["pass"]:
            failed_marks.append(f"run {r}: PM-6 ({res['PM-6']['structural_failures_on_negative_cases']})")

    if reg.get("evaluation_informed"):
        problems.append("candidate is evaluation-informed (re-tuned after seeing evaluation results); v2 results cannot qualify it (T-5)")

    if structural or failed_marks or problems:
        verdict = "DOES NOT QUALIFY"
    elif incomplete:
        verdict = "INCOMPLETE"
    else:
        verdict = "QUALIFIES FOR FURTHER EVALUATION"

    return {
        "verdict": verdict,
        "meaning_of_verdict": "Qualifying means the mechanism met the v2 floor and may go on to further evaluation. "
                              "It does not show that production semantic memory is fixed.",
        "corpus_manifest_sha256": corpus.manifest_sha256,
        "registration": reg,
        "runs": runs,
        "runs_required": needed,
        "problems": problems,
        "incomplete": incomplete,
        "structural_failures": structural,
        "failed_pass_marks": failed_marks,
        "warnings": warnings,
        "unstable_cases": unstable,
        "populations": pops,
        "per_run": {str(r): v for r, v in run_results.items()},
        "per_case": per_case,
    }


def summary_md(rep):
    L = [f"# Scoring report: {rep['registration'].get('mechanism_id')}", "",
         f"**Verdict: {rep['verdict']}.** {rep['meaning_of_verdict']}", "",
         f"Corpus manifest `{rep['corpus_manifest_sha256']}`. Runs scored: {rep['runs']} (required {rep['runs_required']}).", ""]
    for title, key in (("Protocol problems", "problems"), ("Incomplete", "incomplete"), ("Failed pass marks", "failed_pass_marks")):
        if rep[key]:
            L += [f"## {title}", ""] + [f"- {x}" for x in rep[key]] + [""]
    if rep["structural_failures"]:
        L += ["## Structural failures", ""]
        L += [f"- {s['check']} at {s['where']}: {s['message']}" for s in rep["structural_failures"][:200]]
        L.append("")
    L += ["## Pass marks per run", "", "| Run | PM-1 k5 | PM-1 k10 | PM-2 k5 | PM-2 k10 | PM-3 | PM-4 | PM-5 | PM-6 |", "|---|---|---|---|---|---|---|---|---|"]
    for r, res in rep["per_run"].items():
        c = lambda pm, k: f"{res[pm][k]['covered']}/{res[pm][k]['of']}{'' if res[pm][k]['pass'] else ' FAIL'}"  # noqa: E731
        pm3 = "pass" if all(x["pass"] for x in res["PM-3"].values()) else "FAIL"
        pm4 = "pass" if all(x["pass"] for x in res["PM-4"].values()) else "FAIL"
        pm5 = "pass" if all(x["pass"] for x in res["PM-5"].values()) else "FAIL"
        pm6 = "pass" if res["PM-6"]["pass"] else "FAIL"
        L.append(f"| {r} | {c('PM-1', 5)} | {c('PM-1', 10)} | {c('PM-2', 5)} | {c('PM-2', 10)} | {pm3} | {pm4} | {pm5} | {pm6} |")
    L.append("")
    if rep["unstable_cases"]:
        L += ["## Unstable cases (covered in some runs, missed in others)", "", ", ".join(rep["unstable_cases"]), ""]
    if rep["warnings"]:
        L += [f"## Warnings ({len(rep['warnings'])})", ""] + sorted({f"- {w['message']}" for w in rep["warnings"]}) + [""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--registration", required=True)
    ap.add_argument("--records", required=True)
    ap.add_argument("--input-copies")
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary")
    a = ap.parse_args()
    for p in (a.out, a.summary):
        if p and Path(a.corpus).resolve() in Path(p).resolve().parents:
            raise SystemExit("refusing to write inside the corpus directory")
    rep = score(a.corpus, a.registration, a.records, a.input_copies)
    Path(a.out).write_text(json.dumps(rep, indent=1, sort_keys=True, default=str))
    if a.summary:
        Path(a.summary).write_text(summary_md(rep))
    print(rep["verdict"])


if __name__ == "__main__":
    main()
