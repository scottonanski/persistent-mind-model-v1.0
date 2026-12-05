"""Derive v2 scoring categories from label structure (expected_status, required_groups, profile catalogue). Read-only.
Usage: python3 derive_categories.py <path-to-v2-dir>"""
import json, sys, collections
root = sys.argv[1]
L = json.load(open(f"{root}/oracle/labels.json"))
C = {d["definition_ref"]: d for d in json.load(open(f"{root}/inputs/catalogue.json"))["definitions"]}
P = json.load(open(f"{root}/inputs/profiles.json"))
Q = {q["query_id"]: q for q in json.load(open(f"{root}/inputs/queries.json"))["queries"]}
budgets = L["candidate_budgets"]
cats = collections.defaultdict(list)
print("qid split status profile n_groups group_sizes structure version_specific zero_ov cov_feasible_k retention_full_k tags")
for r in L["labels"]:
    qid, st, g = r["query_id"], r["expected_status"], r["required_groups"]
    prof = Q[qid]["profile"]; elig = set(P[prof]["definition_refs"])
    # versions per handle within profile
    vers = collections.defaultdict(set)
    for ref in elig: vers[C[ref]["concept_handle"]].add(ref)
    vs = False
    for grp in g:
        handles = {C[x]["concept_handle"] for x in grp}
        for h in handles:
            if len(vers[h]) > 1 and not vers[h] <= set(grp): vs = True
    if st in ("no_match", "unresolved_reference", "incomplete_catalogue"):
        struct = "negative:" + st
    elif st == "ambiguous":
        struct = "ambiguity(OR-senses)" if len(g) == 1 else "ambiguity(multi-group)"
    elif len(g) > 1:
        struct = "multi-group"
    elif len(g[0]) > 1:
        same = len({C[x]["concept_handle"] for x in g[0]}) == 1
        struct = "single-group,version-alternatives" if same else "single-group,meaning-alternatives"
    else:
        struct = "single-group,single-member"
    covk = [k for k in budgets if g and k >= len(g)]
    retk = [k for k in budgets if st == "ambiguous" and k >= len(g[0])] if st == "ambiguous" else "-"
    print(qid, r["split"], st, prof, len(g), [len(x) for x in g], struct, vs, len(r["zero_overlap_checks"]), covk if g else "-", retk, r["tags"])
    cats[struct].append(qid)
    if vs: cats["version-specific"].append(qid)
    if r["zero_overlap_checks"]: cats["zero-overlap-checked"].append(qid)
    if r["known_distractors"]: cats["has-known-distractor"].append(qid)
    if "multiple_required" in r["tags"] and len(g) < 2: cats["STALE multiple_required tag"].append(qid)
print()
for k, v in cats.items(): print(f"{k}: {len(v)} {v}")
