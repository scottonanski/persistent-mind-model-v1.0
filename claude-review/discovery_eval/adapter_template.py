"""Template for wrapping a real catalogue-discovery candidate for run_harness.py.

Copy this file, fill in the four functions, freeze CONFIG, then compute its hash with
  python3 -I -c "import json,hashlib,adapter; print(hashlib.sha256(json.dumps(adapter.CONFIG, sort_keys=True, separators=(',',':'), ensure_ascii=False).encode()).hexdigest())"
and put that hash in the registration file before anything runs.

Rules from the contract and protocol v1:
- discover() sees only the input the harness passes. Do not open labels, graph.json, the README,
  the repository or any other query. Run the candidate somewhere it cannot read those files.
- Return definition_refs only. No seeds, interpretations, referents, source ids or answers.
- Fill the coverage record honestly: what the index holds, whether search is exact or approximate,
  what was searched, what was left unsearched, and what is missing from the index.
- When options["unavailable"] is set, make the mechanism genuinely unavailable (for example point the
  client at a closed port) and report status ["unavailable"] with no candidates. Never fall back to
  another method.
"""

MECHANISM_ID = "REPLACE-ME"
CONFIG = {
    # Everything that defines the candidate. Changing anything here makes it a new candidate.
    "model": None,
    "model_version": None,
    "index_type": None,
    "search_mode": "exact",        # or "approximate"
    "approximation": None,          # index type and the settings that control misses, if approximate
    "prompt_template": None,
    "sampling": None,
    "temporal_use": "none",         # D-8: declare any use of version/date metadata
}


def prepare(definitions, profile_name):
    """Build the index or representation for one profile. Called once per profile, and once more
    with three definitions removed for the missing-entries control."""
    raise NotImplementedError


def discover(input_obj, index, options):
    """Return the candidate-set record body for one query and budget k = input_obj["k"]."""
    raise NotImplementedError
    # return {
    #   "candidates": [{"definition_ref": "...", "score": 0.0}],        # at most k, in order
    #   "status": ["exposed", "candidate_limit_applied"],              # contract §5.1
    #   "limits": {"candidate_limit_applied": True, "work_exhausted": False},
    #   "coverage": {
    #       "catalogue_membership": [...],   # eligible refs in input_obj["catalogue"]
    #       "indexed_membership": [...],     # refs the index actually holds
    #       "index_build_id": "...",
    #       "search_mode": "exact",
    #       "approximation": None,
    #       "searched_extent": {"kind": "all_indexed"},   # or partitions / explicit / unknown
    #       "unsearched": [],
    #       "missing_from_index": [],
    #       "admission": {"rule": "top-k by score", "qualified_count": None},
    #   },
    #   "raw_output": {...},     # enough to rebuild the candidate list without calling the mechanism
    #   "resources": {...},      # tokens, latency, cost as available
    # }


def replay(raw_output, k):
    """Rebuild the candidate list from raw_output alone, without calling the mechanism (S-7)."""
    raise NotImplementedError
