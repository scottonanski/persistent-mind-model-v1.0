"""Read-only fixture integrity checks. No PMM imports, model calls, or writes."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def words(text):
    return set(re.findall(r"[^\W_]+", text.casefold()))


def keyed(records, key):
    result = {r[key]: r for r in records}
    require(len(result) == len(records), f"duplicate {key}")
    return result


def verify(root):
    def read(name):
        return json.loads((root / name).read_text())

    manifest = read("manifest.json")
    require(manifest["corpus_id"] == "pmm-catalogue-discovery-v2", "wrong corpus")
    expected_files = set(manifest["sha256"])
    actual_files = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and p.name != "manifest.json"
    }
    require(expected_files == actual_files, "manifest file membership mismatch")
    for name, expected in manifest["sha256"].items():
        require(not Path(name).is_absolute() and ".." not in Path(name).parts, "unsafe manifest path")
        actual = hashlib.sha256((root / name).read_bytes()).hexdigest()
        require(actual == expected, f"hash mismatch: {name}")

    definitions = keyed(read("inputs/catalogue.json")["definitions"], "definition_ref")
    profiles = read("inputs/profiles.json")
    queries = keyed(read("inputs/queries.json")["queries"], "query_id")
    oracle = read("oracle/labels.json")
    labels = keyed(oracle["labels"], "query_id")
    graph = read("oracle/graph.json")
    sources = keyed(graph["sources"], "source_id")
    edges = keyed(graph["relationships"], "edge_id")
    require(queries.keys() == labels.keys(), "query/label membership mismatch")

    for key, d in definitions.items():
        require(re.fullmatch(r"c_[0-9a-f]{12}", d["concept_handle"]), "nonopaque handle")
        require(type(d["version"]) is int and d["version"] > 0, "invalid version")
        require(key == f'{d["concept_handle"]}@{d["version"]}', "definition identity mismatch")
        require(bool(d["definition"].strip()), "empty definition")
        require(d["provenance"]["kind"] == "authored_fixture", "wrong provenance")
        if d["supersedes"] is not None:
            previous = definitions[d["supersedes"]]
            require(previous["concept_handle"] == d["concept_handle"], "cross-concept revision")
            require(previous["version"] < d["version"], "invalid revision order")
            require(previous["introduced_at"] < d["introduced_at"], "revision predates source")

    for p in profiles.values():
        refs = p["definition_refs"]
        require(len(refs) == len(set(refs)), "duplicate profile member")
        require(set(refs) <= definitions.keys(), "undefined profile member")
        require(all(definitions[r]["introduced_at"] <= p["watermark"] for r in refs), "future definition")
    require(set(profiles["small"]["definition_refs"]) < set(profiles["crowded"]["definition_refs"]), "non-nested growth profiles")
    require(not profiles["empty"]["definition_refs"], "empty profile contains definitions")

    zero_pairs = 0
    for qid, q in queries.items():
        require(set(q) == {"query_id", "text", "profile", "mechanical_references", "recorded_referent_interpretations", "conversation_inputs"}, "answer metadata in query input")
        require(q["profile"] in profiles, "unknown query profile")
        label = labels[qid]
        eligible = set(profiles[q["profile"]]["definition_refs"])
        groups = label["required_groups"]
        positive = {r for group in groups for r in group}
        require(all(group and len(group) == len(set(group)) for group in groups), "invalid expected group")
        require(positive <= eligible, "expected concept absent from query catalogue")
        require(set(label["known_distractors"]) <= eligible, "distractor absent from query catalogue")
        require(not positive & set(label["known_distractors"]), "positive also marked distractor")
        require(label["split"] in {"calibration", "evaluation"}, "unknown split")
        status = label["expected_status"]
        require(status in {"candidates", "ambiguous", "no_match", "unresolved_reference", "incomplete_catalogue"}, "unknown evaluation status")
        if status in {"candidates", "ambiguous"}:
            require(bool(groups), "positive case has no target")
        else:
            require(not groups, "negative case has positive targets")
        if status == "ambiguous":
            require(
                len(groups) > 1 or any(len(group) > 1 for group in groups),
                "ambiguity requires multiple possible interpretations",
            )
        if status == "unresolved_reference":
            require(not q["mechanical_references"] and not q["recorded_referent_interpretations"], "reference is already resolved")
        if status == "incomplete_catalogue":
            require(not eligible, "empty-catalogue case is populated")
        for pair in label["zero_overlap_checks"]:
            ref = pair["definition_ref"]
            source = sources[pair["source_id"]]
            require(ref in positive and source["bound_definition"] == ref, "unrelated zero-overlap pair")
            require(not words(q["text"]) & words(definitions[ref]["definition"]), f"query/definition overlap: {qid}")
            require(not words(q["text"]) & words(source["content"]), f"query/source overlap: {qid}")
            zero_pairs += 1

    for source in sources.values():
        require(source["bound_definition"] in definitions, "undefined source binding")
        require(source["status"] == "fictional_thought_not_canonical_history", "source not labelled fictional")
    for edge in edges.values():
        require(edge["from"] in definitions and edge["to"] in definitions, "undefined edge endpoint")
    policy = graph["fixture_policy"]
    require(policy["not_pmm_policy"] is True and policy["unlisted_rules"] == "deny", "fixture policy boundary missing")
    allowed = set()
    for rule in policy["admitted_rules"]:
        require(rule["direction"] == "forward" and rule["max_hops"] == 1, "unsupported fixture rule")
        allowed.add(rule["relation"])
    for control in graph["controls"]:
        require(set(control["removed_edges"]) <= edges.keys(), "unknown removed edge")
        require(control["seed"] in definitions, "unknown control seed")
        reached = {control["seed"]}
        reached.update(e["to"] for eid, e in edges.items() if eid not in control["removed_edges"] and e["from"] == control["seed"] and e["relation"] in allowed)
        require(reached == set(control["expected_discovered_definitions"]), "graph control definitions disagree")
        expected_sources = {s["source_id"] for s in sources.values() if s["bound_definition"] in reached}
        require(expected_sources == set(control["expected_source_ids"]), "graph control source mismatch")

    summary = {
        "corpus_id": manifest["corpus_id"],
        "definition_versions": len(definitions),
        "concept_handles": len({d["concept_handle"] for d in definitions.values()}),
        "queries": len(queries),
        "calibration_queries": sum(l["split"] == "calibration" for l in labels.values()),
        "evaluation_queries": sum(l["split"] == "evaluation" for l in labels.values()),
        "zero_overlap_queries": sum(bool(l["zero_overlap_checks"]) for l in labels.values()),
        "zero_overlap_pairs": zero_pairs,
        "fixture_graph_controls": len(graph["controls"]),
        "checked": "frozen bytes, structural references, declared literal-word disjointness and fixture controls",
        "semantic_label_review": "four meaning-group labels human-adjudicated; other labels remain assistant-authored",
        "candidate_discovery_run": False,
    }
    require(summary["queries"] == manifest["query_count"], "manifest query count mismatch")
    require(summary["definition_versions"] == manifest["definition_version_count"], "manifest definition count mismatch")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.root), indent=2, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Corpus verification failed: {exc}", file=sys.stderr)
        sys.exit(1)
