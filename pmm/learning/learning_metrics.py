# SPDX-License-Identifier: PMM-1.0
# Copyright (c) 2025 Scott O'Nanski

# Path: pmm/learning/learning_metrics.py
"""Learning metrics aggregation from outcome observations."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Dict, List

from pmm.learning.outcome_tracker import OutcomeObservation


def aggregate_outcomes(observations: List[OutcomeObservation]) -> Dict[str, Any]:
    """Count recognized outcomes per action, with rates over rated outcomes."""
    stats = defaultdict(lambda: {"success": 0, "failure": 0, "partial": 0})
    no_delta = Counter()
    for obs in observations:
        kind = obs.action_kind
        result = obs.observed_result
        if result == "no_delta":
            no_delta[kind] += 1
        elif result in ("success", "failure", "partial"):
            stats[kind][result] += 1

    result = {}
    # Keep rated actions in their original order for stable policy payloads.
    for kind in dict.fromkeys((*stats, *no_delta)):
        counts = stats[kind]
        rated = counts["success"] + counts["failure"] + counts["partial"]
        if rated:
            success_rate = counts["success"] / rated
            failure_rate = counts["failure"] / rated
        else:
            success_rate = failure_rate = 0.0
        result[kind] = {
            "success_count": counts["success"],
            "failure_count": counts["failure"],
            "partial_count": counts["partial"],
            "no_delta_count": no_delta[kind],
            "total_count": rated + no_delta[kind],
            "rated_count": rated,
            "success_rate": success_rate,
            "failure_rate": failure_rate,
        }
    return dict(result)
