"""Run one registered mechanism over corpus v2 and write run records (evaluation protocol v1).

Usage:
  python3 -I run_harness.py --corpus <v2 dir> --adapter <adapter.py> --registration <registration.json> \
      --out <new empty dir outside the corpus> [--candidate-run-approved] [--resume]

Checkpoint and resume: every record is written and fsynced as soon as its trial finishes. --resume continues
an interrupted run in the same --out directory, running only trials with no saved record, and only if
run_manifest.json shows the identical frozen setup (mechanism, config hash, registration bytes, adapter
source, corpus manifest, repeat count, controls). Every saved record is kept as written, failures included;
nothing is retried selectively. A trailing line cut off mid-write is not a completed trial: it is removed
(and noted in resume_log.jsonl) and that trial runs again.

The harness builds each input itself (contract §3.1), hands the mechanism only that input, and writes
records, input copies and controls under --out. It never passes labels, graph.json or any repository path.

A real candidate (an adapter without TEST_DOUBLE = True) runs only with --candidate-run-approved,
so nothing runs as a candidate experiment by accident.

Adapter module interface (plain Python file):
  MECHANISM_ID: str
  CONFIG: dict                     frozen configuration; its canonical SHA-256 must match the registration
  TEST_DOUBLE: bool (optional)     True only for test fixtures such as oracle_test_double.py
  prepare(definitions, profile_name) -> index
  discover(input_obj, index, options) -> dict with keys
        candidates, status, limits, coverage, raw_output, resources
  replay(raw_output, k) -> list of definition_refs   (must not call the mechanism)
  options may contain {"unavailable": True} or the registration's "interrupt_options";
  the adapter must make itself genuinely unavailable / work-limited when asked.
"""
import argparse
import datetime
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BUDGETS, RECORD_FORMAT, REGISTRATION_FORMAT, Corpus, canonical_bytes, sha256_bytes  # noqa: E402

# Harness controls (protocol v1 step 6). Queries chosen so each control has a positive target.
UNAVAILABLE_CONTROL = [("q-005", 5), ("q-009", 5), ("q-028", 5)]
MISSING_ENTRIES_CONTROL = {
    "drop": ["c_b5884db26086@1", "c_9772e23ee07e@1", "c_7f0024686838@1"],
    "queries": [("q-010", 5), ("q-011", 5), ("q-030", 5)],
}
INTERRUPTED_CONTROL = [("q-002", 10), ("q-012", 10), ("q-035", 10)]


def load_adapter(path):
    spec = importlib.util.spec_from_file_location("candidate_adapter", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _source_sha256(adapter_path, ad):
    path = adapter_path or getattr(ad, "__file__", None)
    return sha256_bytes(Path(path).read_bytes()) if path else None


def _load_completed(records_dir):
    """Keys of trials already saved, per file. Drops a trailing partial line; refuses any other damage."""
    done, dropped = {}, []
    for p in sorted(records_dir.glob("*.jsonl")):
        raw = p.read_bytes()
        lines = raw.split(b"\n")
        tail = lines.pop()  # b"" when the file ends in a newline
        keys = set()
        for i, line in enumerate(lines, 1):
            try:
                rec = json.loads(line)
            except ValueError:
                raise SystemExit(f"{p.name} line {i} is damaged before the end of the file; not resuming")
            a = rec["attempt"]
            key = (a["run_index"], a["query_id"], a["k"], rec.get("control"))
            if key in keys:
                raise SystemExit(f"{p.name} has a duplicate trial {key}; not resuming")
            keys.add(key)
        if tail:
            p.write_bytes(raw[:len(raw) - len(tail)])
            dropped.append({"file": p.name, "partial_bytes": len(tail)})
        done[p.name] = keys
    return done, dropped


def run(corpus_dir, adapter_path, registration_path, out_dir, approved=False, adapter=None, resume=False):
    corpus = Corpus(corpus_dir)
    reg = json.loads(Path(registration_path).read_text())
    if reg.get("registration_format") != REGISTRATION_FORMAT:
        raise SystemExit("registration has the wrong format tag")
    ad = adapter or load_adapter(adapter_path)
    if not getattr(ad, "TEST_DOUBLE", False) and not approved:
        raise SystemExit("this is a real candidate; run only after Scott approves candidate runs (--candidate-run-approved)")
    cfg_sha = sha256_bytes(canonical_bytes(ad.CONFIG))
    if ad.MECHANISM_ID != reg["mechanism_id"] or cfg_sha != reg["config_sha256"]:
        raise SystemExit("adapter identity/config does not match the registration; re-register before running")

    out = Path(out_dir)
    if Path(corpus_dir).resolve() in out.resolve().parents or out.resolve() == Path(corpus_dir).resolve():
        raise SystemExit("refusing to write inside the corpus directory")

    runs = 2 if reg["deterministic"] else 5
    manifest = {
        "mechanism_id": ad.MECHANISM_ID, "config_sha256": cfg_sha,
        "registration_sha256": sha256_bytes(Path(registration_path).read_bytes()),
        "adapter_source_sha256": _source_sha256(adapter_path, ad),
        "corpus_manifest_sha256": corpus.manifest_sha256, "runs": runs, "budgets": list(BUDGETS),
        "controls": {"unavailable": UNAVAILABLE_CONTROL, "missing_entries": MISSING_ENTRIES_CONTROL,
                     "interrupted": INTERRUPTED_CONTROL if reg.get("early_stop_path") else []},
    }
    manifest = json.loads(json.dumps(manifest))  # tuples -> lists, as read back from disk
    done = {}
    if out.exists() and any(out.iterdir()):
        if not resume:
            raise SystemExit(f"{out} is not empty; use a new directory per run set, or --resume an interrupted run")
        mpath = out / "run_manifest.json"
        if not mpath.exists() or json.loads(mpath.read_text()) != manifest:
            raise SystemExit("cannot resume: run_manifest.json is missing or the frozen setup differs from this run")
        done, dropped = _load_completed(out / "records")
        with open(out / "resume_log.jsonl", "a") as fh:
            fh.write(json.dumps({"resumed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                 "completed_trials_kept": {k: len(v) for k, v in done.items()},
                                 "partial_lines_dropped": dropped}, sort_keys=True) + "\n")
    else:
        (out / "inputs").mkdir(parents=True)
        (out / "records").mkdir()
        (out / "run_manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    profiles = sorted(corpus.profiles)
    indexes = {}
    prep_cost = {}
    for p in profiles:
        t = time.perf_counter()
        refs = set(corpus.profile_refs(p))
        indexes[p] = ad.prepare([d for d in corpus.definitions if d["definition_ref"] in refs], p)
        prep_cost[p] = time.perf_counter() - t

    def write_input(qid, k):
        obj = corpus.build_input(qid, k)
        b = canonical_bytes(obj)
        name = f"{qid}_k{k}.json"
        path = out / "inputs" / name
        if path.exists():
            if path.read_bytes() != b:
                raise SystemExit(f"saved input copy {name} differs from the input built now; stop")
        else:
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(b)
            os.replace(tmp, path)
        return obj, {"sha256": sha256_bytes(b), "copy": name}

    def call(qid, k, run_index, index, options, control=None):
        obj, inp = write_input(qid, k)
        t = time.perf_counter()
        body = ad.discover(json.loads(json.dumps(obj)), index, dict(options))
        elapsed = time.perf_counter() - t
        rec = {
            "record_format": RECORD_FORMAT,
            "control": control,
            "attempt": {
                "query_id": qid, "k": k, "run_index": run_index,
                "mechanism_id": ad.MECHANISM_ID, "config_sha256": cfg_sha,
                "corpus_manifest_sha256": corpus.manifest_sha256,
                "profile": obj["profile"]["name"], "watermark": obj["profile"]["watermark"],
            },
            "input": inp,
        }
        for key in ("candidates", "status", "limits", "coverage", "raw_output", "resources"):
            rec[key] = body.get(key)
        rec["resources"] = dict(rec["resources"] or {}, harness_wall_seconds=elapsed,
                                catalogue_preparation_seconds=prep_cost.get(obj["profile"]["name"]))
        try:
            again = ad.replay(rec["raw_output"], k)
            rec["replay"] = {"reproduced": list(again) == [c.get("definition_ref") for c in rec["candidates"] or []]}
        except Exception as e:  # replay failing is a recorded S-7 failure, not a crash
            rec["replay"] = {"reproduced": False, "error": repr(e)}
        return rec

    def trial(fh, fname, qid, k, run_index, index, options, control=None):
        """Run one trial unless it is already saved; save it durably the moment it finishes."""
        if (run_index, qid, k, control) in done.get(fname, ()):
            return
        fh.write(json.dumps(call(qid, k, run_index, index, options, control), sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())

    for r in range(1, runs + 1):
        fname = f"run-{r}.jsonl"
        with open(out / "records" / fname, "a") as fh:
            for qid in sorted(corpus.queries):
                prof = corpus.queries[qid]["profile"]
                for k in BUDGETS:
                    trial(fh, fname, qid, k, r, indexes[prof], {})

    fname = "controls.jsonl"
    with open(out / "records" / fname, "a") as fh:
        for qid, k in UNAVAILABLE_CONTROL:
            prof = corpus.queries[qid]["profile"]
            trial(fh, fname, qid, k, 0, indexes[prof], {"unavailable": True}, "unavailable")
        drop = set(MISSING_ENTRIES_CONTROL["drop"])
        refs = [d for d in corpus.definitions if d["definition_ref"] in set(corpus.profile_refs("crowded")) - drop]
        reduced = ad.prepare(refs, "crowded")
        for qid, k in MISSING_ENTRIES_CONTROL["queries"]:
            trial(fh, fname, qid, k, 0, reduced, {}, "missing_entries")
        if reg.get("early_stop_path"):
            for qid, k in INTERRUPTED_CONTROL:
                prof = corpus.queries[qid]["profile"]
                trial(fh, fname, qid, k, 0, indexes[prof], dict(reg.get("interrupt_options") or {}), "interrupted")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--registration", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--candidate-run-approved", action="store_true")
    ap.add_argument("--resume", action="store_true", help="continue an interrupted run in the same --out directory")
    a = ap.parse_args()
    print(run(a.corpus, a.adapter, a.registration, a.out, a.candidate_run_approved, resume=a.resume))


if __name__ == "__main__":
    main()
