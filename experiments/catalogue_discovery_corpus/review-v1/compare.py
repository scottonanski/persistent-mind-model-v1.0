"""Mechanically compare frozen labels with a sealed blind review.

This does not adjudicate semantic truth and never writes to the source corpus.
"""

import argparse
import hashlib
import json
from pathlib import Path


def minimum_selections(groups):
    """Preserve AND between groups and OR within groups, including redundancy."""
    selections = {frozenset()}
    for group in groups:
        if not group or len(group) != len(set(group)):
            raise ValueError("Empty or duplicate-containing meaning group")
        expanded = {selection | {ref} for selection in selections for ref in group}
        if len(expanded) > 100000:
            raise ValueError("Group expansion too large; explicit review required")
        selections = {a for a in expanded if not any(b < a for b in expanded)}
    return sorted([sorted(s) for s in selections])


def compare(corpus, submission):
    def read(path):
        return json.loads(path.read_text())

    manifest_path = corpus / "manifest.json"
    manifest = read(manifest_path)
    for name, expected in manifest["sha256"].items():
        if hashlib.sha256((corpus / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Source corpus changed: {name}")
    queries = {q["query_id"]: q for q in read(corpus / "inputs/queries.json")["queries"]}
    profiles = read(corpus / "inputs/profiles.json")
    baseline = {q["query_id"]: q for q in read(corpus / "oracle/labels.json")["labels"]}
    review_document = read(submission)
    review_rows = review_document["per_query"]
    reviewed = {q["query_id"]: q for q in review_rows}
    if len(reviewed) != len(review_rows) or reviewed.keys() != baseline.keys():
        raise ValueError("Review must contain exactly one entry for every query")

    output = []
    for qid, original in baseline.items():
        review = reviewed[qid]
        eligible = set(profiles[queries[qid]["profile"]]["definition_refs"])
        positive = {ref for group in review["required_groups"] for ref in group}
        negative = set(review["known_distractors"])
        if (positive | negative) - eligible:
            raise ValueError(f"Review names ineligible definitions: {qid}")
        if positive & negative:
            raise ValueError(f"Review marks same meaning positive and negative: {qid}")
        if type(review["underspecified"]) is not bool:
            raise ValueError(f"Review needs boolean underspecified: {qid}")
        if review["expected_status"] not in {"candidates", "ambiguous", "no_match", "unresolved_reference", "incomplete_catalogue"}:
            raise ValueError(f"Unknown review status: {qid}")
        if bool(positive) != (review["expected_status"] in {"candidates", "ambiguous"}):
            raise ValueError(f"Inconsistent review status/meanings: {qid}")
        if not isinstance(review["concerns"], list) or not isinstance(review["rationale"], str):
            raise ValueError(f"Missing review explanations: {qid}")

        original_positive = {ref for group in original["required_groups"] for ref in group}
        original_negative = set(original["known_distractors"])
        status_agrees = original["expected_status"] == review["expected_status"]
        groups_agree = minimum_selections(original["required_groups"]) == minimum_selections(review["required_groups"])
        conflicts = sorted((positive & original_negative) | (negative & original_positive))
        reasons = []
        if not status_agrees:
            reasons.append("status_disagreement")
        if not groups_agree:
            reasons.append("meaning_group_disagreement")
        if conflicts:
            reasons.append("positive_negative_conflict")
        if review["underspecified"] and original["expected_status"] not in {"ambiguous", "unresolved_reference", "incomplete_catalogue"}:
            reasons.append("additional_underspecification_concern")

        output.append({
            "query_id": qid,
            "query": queries[qid]["text"],
            "profile": queries[qid]["profile"],
            "baseline": {key: original[key] for key in ["expected_status", "required_groups", "known_distractors"]},
            "blind_review": review,
            "status_agrees": status_agrees,
            "meaning_groups_equivalent": groups_agree,
            "positive_negative_conflicts": conflicts,
            "human_adjudication_reasons": reasons,
            "reviewer_comments": review["concerns"],
            "supplemental_negative_annotations": sorted(negative - original_negative - original_positive),
            "baseline_negatives_not_explicitly_assessed": sorted(original_negative - negative - positive),
        })

    return {
        "corpus_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "blind_submission_sha256": hashlib.sha256(submission.read_bytes()).hexdigest(),
        "comparison_kind": "mechanical annotation comparison, not semantic adjudication or a discovery benchmark",
        "summary": {
            "queries": len(output),
            "status_agreements": sum(r["status_agrees"] for r in output),
            "meaning_group_agreements": sum(r["meaning_groups_equivalent"] for r in output),
            "queries_requiring_human_adjudication": sum(bool(r["human_adjudication_reasons"]) for r in output),
            "queries_with_supplemental_negative_annotations": sum(bool(r["supplemental_negative_annotations"]) for r in output),
            "queries_with_unassessed_baseline_negatives": sum(bool(r["baseline_negatives_not_explicitly_assessed"]) for r in output),
        },
        "definition_concerns": review_document["definition_concerns"],
        "queries": output,
        "selection_or_revision_performed": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--submission", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.corpus, args.submission), indent=2, sort_keys=True))
