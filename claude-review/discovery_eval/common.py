"""Shared helpers for the catalogue-discovery evaluation (protocol v1).

Reads corpus v2 files read-only. Never writes inside the corpus directory.
Standard library only.
"""
import hashlib
import json
import re
from pathlib import Path

INPUT_FORMAT = "pmm-cd-input/1"
RECORD_FORMAT = "pmm-cd-record/1"
REGISTRATION_FORMAT = "pmm-cd-registration/1"

BUDGETS = (1, 3, 5, 10)
EXPECTED_MANIFEST_SHA256 = "6bd40e2e68e020e252a36c722a1f43c1af10e616838da56097f9d6e864cf01a1"

PRIMARY_STATES = {"exposed", "none_exposed", "catalogue_empty", "unavailable", "invalid_result"}
MODIFIER_STATES = {"catalogue_incomplete", "candidate_limit_applied", "work_exhausted"}
ALL_STATES = PRIMARY_STATES | MODIFIER_STATES

CONTROL_KINDS = {"unavailable", "missing_entries", "interrupted"}

# Field names that would mean the output carries Stage B/C content (S-6).
FORBIDDEN_KEYS = {
    "seed", "seeds", "interpretation", "interpretations", "referent", "referents",
    "resolved_referent", "source_id", "source_ids", "sources", "answer", "answers",
    "bindings", "binding",
}


def canonical_bytes(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


class Corpus:
    """Read-only view of corpus v2. Mechanism-visible parts and oracle parts are kept apart."""

    def __init__(self, root):
        self.root = Path(root)
        self.manifest_sha256 = sha256_file(self.root / "manifest.json")
        manifest = json.loads((self.root / "manifest.json").read_text())
        for rel, want in manifest["sha256"].items():
            got = sha256_file(self.root / rel)
            if got != want:
                raise SystemExit(f"corpus file {rel} does not match its manifest hash; stop")
        cat = json.loads((self.root / "inputs/catalogue.json").read_text())
        self.definitions = cat["definitions"]
        self.by_ref = {d["definition_ref"]: d for d in self.definitions}
        self.profiles = json.loads((self.root / "inputs/profiles.json").read_text())
        self.queries = {q["query_id"]: q for q in json.loads((self.root / "inputs/queries.json").read_text())["queries"]}

    # ---- mechanism-visible -------------------------------------------------
    def profile_refs(self, profile):
        return list(self.profiles[profile]["definition_refs"])

    def build_input(self, query_id, k):
        """The exact input a candidate receives for one query and budget (contract §3.1)."""
        q = self.queries[query_id]
        refs = set(self.profile_refs(q["profile"]))
        catalogue = [d for d in self.definitions if d["definition_ref"] in refs]
        return {
            "input_format": INPUT_FORMAT,
            "corpus_manifest_sha256": self.manifest_sha256,
            "query": {
                "query_id": q["query_id"],
                "text": q["text"],
                "mechanical_references": q["mechanical_references"],
                "recorded_referent_interpretations": q["recorded_referent_interpretations"],
                "conversation_inputs": q["conversation_inputs"],
            },
            "profile": {"name": q["profile"], "watermark": self.profiles[q["profile"]]["watermark"]},
            "k": k,
            "catalogue": catalogue,
        }

    def input_sha256(self, query_id, k):
        return sha256_bytes(canonical_bytes(self.build_input(query_id, k)))

    # ---- oracle (scorer only) ----------------------------------------------
    def load_oracle(self):
        labels = json.loads((self.root / "oracle/labels.json").read_text())["labels"]
        graph = json.loads((self.root / "oracle/graph.json").read_text())
        ids = set()
        for s in graph["sources"]:
            ids.add(s["source_id"])
        for e in graph["relationships"]:
            ids.add(e["edge_id"])
        for c in graph["controls"]:
            ids.add(c["control_id"])
        return {l["query_id"]: l for l in labels}, ids


def derive_categories(corpus, labels):
    """Categories from expected_status, required_groups and the profile catalogue. Tags are ignored (D-7)."""
    cats = {}
    for qid, l in labels.items():
        groups = l["required_groups"]
        status = l["expected_status"]
        positive = status in ("candidates", "ambiguous")
        prof = set(corpus.profile_refs(corpus.queries[qid]["profile"]))
        versions = {}
        for r in prof:
            h = corpus.by_ref[r]["concept_handle"]
            versions.setdefault(h, set()).add(r)
        version_specific = False
        for g in groups:
            handles = {corpus.by_ref[r]["concept_handle"] for r in g}
            for h in handles:
                if len(versions.get(h, ())) > 1 and not versions[h] <= set(g):
                    version_specific = True
        cats[qid] = {
            "split": l["split"],
            "status": status,
            "positive": positive,
            "n_groups": len(groups),
            "ambiguous": status == "ambiguous",
            "multi_group": positive and len(groups) > 1,
            "version_specific": positive and version_specific,
            "zero_overlap": bool(l.get("zero_overlap_checks")),
            "has_distractor": bool(l.get("known_distractors")),
            "senses": sorted({r for g in groups for r in g}) if status == "ambiguous" else [],
        }
    return cats


ID_PATTERN = re.compile(r"\b[seg]-\d{3}\b")
