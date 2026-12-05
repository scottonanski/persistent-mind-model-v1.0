import json
from pmm.core.event_log import EventLog
from pmm.core.concept_graph import ConceptGraph
from pmm.core.meme_graph import MemeGraph
from pmm.retrieval.pipeline import RetrievalConfig, run_retrieval_pipeline
from pmm.runtime.ctl_injector import CTLLookupInjector
from pmm.runtime.indexer import Indexer
from pmm.runtime.loop import RuntimeLoop

source = "Verify zirconium transducers before trusting polarity."
query = "Lessons concerning instrumentation assumptions?"
assert not set(source.lower().rstrip(".").split()) & set(
    query.lower().rstrip("?").split()
)
with EventLog(":memory:") as log:
    for token, definition in [
        ("meaning.a", "Assumptions about the reliability of measuring equipment"),
        ("meaning.b", "Check electrical orientation before relying on a probe"),
    ]:
        log.append(
            kind="concept_define",
            content=json.dumps(
                {
                    "token": token,
                    "concept_kind": "topic",
                    "definition": definition,
                    "attributes": {},
                    "version": "1",
                }
            ),
            meta={},
        )
    old = log.append(kind="reflection", content=source, meta={})
    log.append(
        kind="concept_bind_event",
        content=json.dumps(
            {"event_id": old, "tokens": ["meaning.b"], "relation": "exemplifies"}
        ),
        meta={},
    )
    log.append(
        kind="concept_relate",
        content=json.dumps(
            {"from": "meaning.a", "to": "meaning.b", "relation": "requires"}
        ),
        meta={},
    )
    cg = ConceptGraph(log)
    mg = MemeGraph(log)

    def probe():
        cg.rebuild()
        mg.rebuild(log.read_all())

        def retrieval(seed):
            return run_retrieval_pipeline(
                query_text=query,
                eventlog=log,
                concept_graph=cg,
                meme_graph=mg,
                config=RetrievalConfig(
                    always_include_concepts=[seed],
                    sticky_concepts=[],
                    enable_vector_search=False,
                    include_summary_events=False,
                    summary_event_kinds=[],
                ),
            ).event_ids

        return {
            "source_exists": log.exists(old),
            "semantic_edge": cg.neighbors("meaning.a"),
            "bound_source": cg.events_for_concept("meaning.b"),
            "query_injected_concepts": CTLLookupInjector(cg).extract_tokens(query),
            "selected_from_related_seed": retrieval("meaning.a"),
            "selected_from_exact_bound_seed": retrieval("meaning.b"),
        }

    before = probe()
    for i in range(750):
        log.append(kind="user_message", content=f"unrelated noise {i}", meta={})
    after = probe()
    assert (
        not before["selected_from_related_seed"]
        and not after["selected_from_related_seed"]
    )
    assert old in after["selected_from_exact_bound_seed"]
    print(
        json.dumps(
            {
                "case": "zero-overlap semantic relation",
                "source": source,
                "query": query,
                "before_growth": before,
                "after_750_events": after,
            }
        )
    )


class Adapter:
    def generate_reply(self, system_prompt, user_prompt):
        return "Acknowledged."


with EventLog(":memory:") as log:
    runtime = RuntimeLoop(eventlog=log, adapter=Adapter(), autonomy=False)
    runtime.run_turn("I will review python code.")
    user = log.read_by_kind("user_message")[0]
    indexer = runtime.indexer
    before = runtime.concept_graph.concepts_for_event(user["id"])
    eligible = indexer.extractor.extract_fuzzy_concepts(user["content"])
    indexer.run_indexing_cycle()
    after = runtime.concept_graph.concepts_for_event(user["id"])
    assert before == after == ["identity.continuity"] and eligible
    print(
        json.dumps(
            {
                "case": "continuity binding suppresses topic backfill",
                "available_keyword_topics": eligible,
                "bindings_before": before,
                "bindings_after": after,
            }
        )
    )
