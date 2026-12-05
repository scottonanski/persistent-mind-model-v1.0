# SPDX-License-Identifier: PMM-1.0
"""Capture a managed turn after reopening a synthetic file-backed ledger.

Run from the checkout with:
    PYTHONPATH="$PWD" .venv/bin/python experiments/semantic_retrieval_audit/reproduce_prompt_boundary.py
"""

import json
from pathlib import Path
from shutil import copy2
import subprocess
import sys
from tempfile import TemporaryDirectory

from pmm.core.event_log import EventLog
from pmm.runtime.loop import RuntimeLoop

SOURCE_PREFIX = "Verify zirconium transducers before trusting polarity."
SOURCE_RESULT = "Exact old calibration result: 0.031 volts."
SOURCE = f"{SOURCE_PREFIX} " + "Context detail. " * 22 + SOURCE_RESULT
PARAPHRASE = "Lessons concerning instrumentation assumptions?"
RELATED_TOKEN = "meaning.a"
BOUND_TOKEN = "meaning.b"


class CountingLedger(EventLog):
    full_reads = 0

    def read_all(self):
        self.full_reads += 1
        return super().read_all()


class CaptureAdapter:
    def generate_reply(self, system_prompt, user_prompt):
        self.prompt = system_prompt
        return "Acknowledged."


def seed(path):
    with EventLog(str(path)) as ledger:
        runtime = RuntimeLoop(eventlog=ledger, adapter=CaptureAdapter(), autonomy=False)
        for token, definition in (
            (RELATED_TOKEN, "Assumptions about the reliability of measuring equipment"),
            (BOUND_TOKEN, "Check electrical orientation before relying on a probe"),
        ):
            ledger.append(
                kind="concept_define",
                content=json.dumps(
                    {
                        "token": token,
                        "definition": definition,
                        "concept_kind": "topic",
                        "attributes": {},
                        "version": "1",
                    }
                ),
            )
        source = ledger.append(kind="reflection", content=SOURCE)
        ledger.append(
            kind="concept_bind_event",
            content=json.dumps(
                {"event_id": source, "tokens": [BOUND_TOKEN], "relation": "exemplifies"}
            ),
        )
        ledger.append(
            kind="concept_relate",
            content=json.dumps(
                {"from": RELATED_TOKEN, "to": BOUND_TOKEN, "relation": "requires"}
            ),
        )
        for index in range(750):
            ledger.append(kind="user_message", content=f"unrelated noise {index}")
        assert source in runtime.concept_graph.events_for_concept(BOUND_TOKEN)
        assert runtime.concept_graph.outgoing_neighbors(RELATED_TOKEN, "requires") == [
            BOUND_TOKEN
        ]
        return source


def probe(path, source, query):
    with CountingLedger(path) as ledger:
        adapter = CaptureAdapter()
        runtime = RuntimeLoop(eventlog=ledger, adapter=adapter, autonomy=False)
        startup_reads = ledger.full_reads
        assert ledger.get(source)["content"] == SOURCE
        assert source in runtime.concept_graph.events_for_concept(BOUND_TOKEN)
        assert runtime.concept_graph.outgoing_neighbors(RELATED_TOKEN, "requires") == [
            BOUND_TOKEN
        ]

        runtime.run_turn(query)
        selected = json.loads(ledger.last_of_kind("retrieval_selection")["content"])
        return {
            "query": query,
            "source_id": source,
            "full_source_preserved": True,
            "binding_and_relation_preserved": True,
            "source_selected": source in selected["selected"],
            "source_prefix_in_prompt": SOURCE_PREFIX in adapter.prompt,
            "source_result_in_prompt": SOURCE_RESULT in adapter.prompt,
            "startup_full_reads": startup_reads,
            "turn_full_reads": ledger.full_reads - startup_reads,
        }


def main():
    assert not set(PARAPHRASE.lower().strip("?").split()) & set(SOURCE.lower().split())
    assert SOURCE.index(SOURCE_RESULT) > 300
    with TemporaryDirectory(prefix="pmm-prompt-boundary-") as tmp:
        path = Path(tmp, "seed.db")
        source = seed(path)
        for index, (query, exact) in enumerate(
            (
                (PARAPHRASE, False),
                (f"Recall {RELATED_TOKEN}", False),
                (f"Recall {BOUND_TOKEN}", True),
            )
        ):
            trial = Path(tmp, f"trial-{index}.db")
            copy2(path, trial)
            child = subprocess.run(
                [sys.executable, __file__, str(trial), str(source), query],
                capture_output=True,
                text=True,
                check=True,
                timeout=20,
            )
            record = json.loads(child.stdout)
            assert record["source_selected"] == exact, record
            assert record["source_prefix_in_prompt"] == exact, record
            assert not record["source_result_in_prompt"], record
            print(json.dumps(record))


if __name__ == "__main__":
    if len(sys.argv) == 4:
        print(json.dumps(probe(sys.argv[1], int(sys.argv[2]), sys.argv[3])))
    else:
        main()
