# Blind semantic annotation review

You are a reviewer of an authored semantic evaluation corpus, not a candidate discovery mechanism. No existing answer labels have been supplied. Inspect only files in this packet directory. Do not inspect the PMM repository outside this directory, source corpus, prior oracle, memories, generator, other agents, or internet. Do not infer intended answers from query numbering.

Read all eligible definitions for each query, using its profile membership and versions. Relationships are supplied as part of the authored semantic universe. They do not make every neighboring concept relevant or grant a traversal policy. Do not run a model benchmark, create new definitions, or consult the internet.

Independently judge which meanings would be appropriate to expose to a later query interpreter. There is no candidate-count budget for this review. Preserve genuinely valid alternatives and versions. Distinguish meanings which could each satisfy a request from meanings which all need to remain available. Flag ambiguous or underspecified queries rather than forcing a single target. A no-match result is legitimate for a finite catalogue. Missing catalogue structure is not proof of no memory. Do not resolve missing conversational referents by guessing prior events.

For each query, supply: query_id; expected_status (candidates, ambiguous, no_match, unresolved_reference, or incomplete_catalogue); required_groups as list of nonempty lists of versioned definition_refs where at least one member of each group must be available; known_distractors as specific incorrect or misleading concepts, not every unrelated meaning; underspecified boolean; concise rationale; concerns list. Empty groups only for negative/failure statuses.

Do not penalize a concept merely because the query lacks its words. Do not accept it solely because words overlap. State uncertainty rather than treating your judgment as semantic truth. Use only definition_refs admitted by that query profile. Avoid marking a positive as a distractor.

Write submission.json in this packet with keys reviewer_note, per_query (all 36 queries), and definition_concerns. No external sources or existing answers should be used. This is a fresh-context model review, not human validation; same-model-family bias remains possible. Keep explanations concise.
