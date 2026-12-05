"""Render a concise human review queue from a mechanical label comparison."""

import argparse
import json
from pathlib import Path


def render(comparison, definitions):
    lookup = {d["definition_ref"]: d["definition"] for d in definitions}

    def display(groups):
        if not groups:
            return "None"
        return "; ".join(" OR ".join(f"{ref} ({lookup[ref]})" for ref in group) for group in groups)

    summary = comparison["summary"]
    lines = [
        "# Blind semantic-label review: human adjudication queue",
        "",
        "**Status:** Human adjudication pending. Frozen v1 labels and definitions remain unchanged.",
        "This is a fresh-context review by the same model family, not human or model-diverse validation.",
        "The packet omitted existing labels and source thoughts, but packet isolation relied on instructions,",
        "not filesystem access control. The raw submission and comparison preserve the evidence.",
        "",
        f"- Frozen v1 manifest SHA-256: `{comparison['corpus_manifest_sha256']}`",
        f"- Blind submission SHA-256: `{comparison['blind_submission_sha256']}`",
        f"- Queries compared: {summary['queries']}",
        f"- Status agreements: {summary['status_agreements']}",
        f"- Equivalent meaning-group labels: {summary['meaning_group_agreements']}",
        f"- Query labels needing human adjudication: {summary['queries_requiring_human_adjudication']}",
        "",
        "A meaning group joined by OR contains acceptable alternatives; groups separated by",
        "semicolons are each required. The comparator checks the resulting minimal meaning",
        "combinations, not merely the flat list of handles. Label conflicts and additional",
        "underspecification flags enter this queue. Reviewer comments that do not change a label,",
        "extra negative examples, and baseline negatives the reviewer did not mention",
        "are reported separately because neither list is exhaustive.",
        "Do not treat agreement as proof of truth or an omitted negative as reviewer approval.",
        "",
    ]
    for row in comparison["queries"]:
        if not row["human_adjudication_reasons"]:
            continue
        baseline = row["baseline"]
        review = row["blind_review"]
        lines += [
            f"## {row['query_id']}: {row['query']}",
            "",
            f"Profile: `{row['profile']}`. Review reasons: {', '.join(row['human_adjudication_reasons'])}.",
            "",
            f"- Frozen v1: `{baseline['expected_status']}`; meanings: {display(baseline['required_groups'])}",
            f"- Blind review: `{review['expected_status']}`; meanings: {display(review['required_groups'])}",
            f"- Reviewer rationale: {review['rationale']}",
        ]
        if row["positive_negative_conflicts"]:
            lines.append(f"- Direct positive/negative conflict: {', '.join(row['positive_negative_conflicts'])}")
        if review["concerns"]:
            lines.append(f"- Reviewer concerns: {'; '.join(str(x) for x in review['concerns'])}")
        lines += ["- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.", ""]

    lines += ["## Other annotations and comments", ""]
    extras = [r for r in comparison["queries"] if r["supplemental_negative_annotations"] or r["baseline_negatives_not_explicitly_assessed"]]
    if not extras:
        lines += ["None recorded.", ""]
    else:
        for row in extras:
            bits = []
            if row["supplemental_negative_annotations"]:
                bits.append("additional reviewer negatives: " + ", ".join(row["supplemental_negative_annotations"]))
            if row["baseline_negatives_not_explicitly_assessed"]:
                bits.append("v1 negatives not explicitly assessed: " + ", ".join(row["baseline_negatives_not_explicitly_assessed"]))
            lines.append(f"- {row['query_id']}: {'; '.join(bits)}")
        lines.append("")
    aligned_comments = [r for r in comparison["queries"] if r["reviewer_comments"] and not r["human_adjudication_reasons"]]
    if aligned_comments:
        lines += ["Comments on cases without label disagreement:", ""]
        for row in aligned_comments:
            lines.append(f"- {row['query_id']}: {'; '.join(str(x) for x in row['reviewer_comments'])}")
        lines.append("")
    lines += ["## Definition concerns", ""]
    if comparison["definition_concerns"]:
        for item in comparison["definition_concerns"]:
            if isinstance(item, dict):
                lines.append(f"- {item.get('definition_ref', 'Unspecified definition')}: {item.get('concern', item)}")
            else:
                lines.append(f"- {item}")
    else:
        lines.append("None raised in the blind submission.")
    lines += [
        "",
        "Human adjudication is intentionally limited to the differences and concerns above.",
        "If an accepted decision changes labels or definitions, publish v2 with its own manifest",
        "and keep v1 untouched. Set acceptance thresholds before running any discovery candidate.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--comparison", type=Path, required=True)
    parser.add_argument("--catalogue", type=Path, required=True)
    args = parser.parse_args()
    comparison = json.loads(args.comparison.read_text())
    definitions = json.loads(args.catalogue.read_text())["definitions"]
    print(render(comparison, definitions))
