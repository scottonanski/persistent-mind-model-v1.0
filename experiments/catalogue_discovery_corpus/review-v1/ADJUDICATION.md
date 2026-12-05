# Blind semantic-label review: human adjudication queue

**Status:** Human adjudication pending. Frozen v1 labels and definitions remain unchanged.
This is a fresh-context review by the same model family, not human or model-diverse validation.
The packet omitted existing labels and source thoughts, but packet isolation relied on instructions,
not filesystem access control. The raw submission and comparison preserve the evidence.

- Frozen v1 manifest SHA-256: `344a53d53e7272bdb8c380e697b72c226071c3bc8989b5a7907c406fa7b30ab0`
- Blind submission SHA-256: `7130b03f3a4e10b48b40e952b91dc5166a20617c7d49de379e3057a6902c5b37`
- Queries compared: 36
- Status agreements: 36
- Equivalent meaning-group labels: 31
- Query labels needing human adjudication: 8

A meaning group joined by OR contains acceptable alternatives; groups separated by
semicolons are each required. The comparator checks the resulting minimal meaning
combinations, not merely the flat list of handles. Label conflicts and additional
underspecification flags enter this queue. Reviewer comments that do not change a label,
extra negative examples, and baseline negatives the reviewer did not mention
are reported separately because neither list is exhaustive.
Do not treat agreement as proof of truth or an omitted negative as reviewer approval.

## q-001: Instrumentation assumptions?

Profile: `small`. Review reasons: meaning_group_disagreement, additional_underspecification_concern.

- Frozen v1: `candidates`; meanings: c_c98b5ac290ea@1 (Checking whether measuring equipment relies on untested operating conditions.) OR c_89f2c4ce8b23@1 (Establishing a probe's electrical orientation with a known reference before accepting its output.)
- Blind review: `candidates`; meanings: c_c98b5ac290ea@1 (Checking whether measuring equipment relies on untested operating conditions.)
- Reviewer rationale: The available general meaning checks untested conditions on measuring equipment; the kind of instrument is unspecified.
- Reviewer concerns: A specific probe check is related but not required by this broad wording.
- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.

## q-002: Instrumentation assumptions?

Profile: `crowded`. Review reasons: meaning_group_disagreement, additional_underspecification_concern.

- Frozen v1: `candidates`; meanings: c_c98b5ac290ea@1 (Checking whether measuring equipment relies on untested operating conditions.) OR c_89f2c4ce8b23@1 (Establishing a probe's electrical orientation with a known reference before accepting its output.)
- Blind review: `candidates`; meanings: c_c98b5ac290ea@1 (Checking whether measuring equipment relies on untested operating conditions.)
- Reviewer rationale: The broad instrumentation concern is untested operating conditions, with no specified instrument or measurement.
- Reviewer concerns: The poster title is an unapproved association, not evidence that its typography answers this question.
- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.

## q-017: Interpret the bank.

Profile: `crowded`. Review reasons: meaning_group_disagreement.

- Frozen v1: `ambiguous`; meanings: c_801050067d82@1 (A river bank as the sloping ground that borders a watercourse.); c_6994283954d1@1 (A bank as an institution that keeps deposits and maintains customer accounts.)
- Blind review: `ambiguous`; meanings: c_6994283954d1@1 (A bank as an institution that keeps deposits and maintains customer accounts.) OR c_801050067d82@1 (A river bank as the sloping ground that borders a watercourse.)
- Reviewer rationale: Without context, bank can mean a deposit institution or river-edge ground.
- Reviewer concerns: Both interpretations are live alternatives; no prior referent is supplied.
- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.

## q-018: Does the instrument need its reference checked?

Profile: `crowded`. Review reasons: meaning_group_disagreement.

- Frozen v1: `ambiguous`; meanings: c_89f2c4ce8b23@1 (Establishing a probe's electrical orientation with a known reference before accepting its output.) OR c_7a2c1824ff26@1 (Comparing reported measurement magnitude with an independent standard to estimate systematic error.); c_5e440be29d2d@1 (Adjusting an instrument's pitch against a shared acoustic reference before playing together.)
- Blind review: `ambiguous`; meanings: c_89f2c4ce8b23@1 (Establishing a probe's electrical orientation with a known reference before accepting its output.) OR c_5e440be29d2d@1 (Adjusting an instrument's pitch against a shared acoustic reference before playing together.) OR c_7a2c1824ff26@1 (Comparing reported measurement magnitude with an independent standard to estimate systematic error.)
- Reviewer rationale: An electrical probe, musical instrument, or measuring instrument can each need a reference check; the domain is unstated.
- Reviewer concerns: These are alternative reference checks, not three jointly required actions.
- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.

## q-021: Catalogue the orbital resonances of the newly discovered exoplanets.

Profile: `crowded`. Review reasons: additional_underspecification_concern.

- Frozen v1: `no_match`; meanings: None
- Blind review: `no_match`; meanings: None
- Reviewer rationale: The eligible catalogue has no exoplanet observations or orbital-resonance meanings for the unspecified objects.
- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.

## q-022: Translate this medieval manuscript into Sanskrit.

Profile: `crowded`. Review reasons: additional_underspecification_concern.

- Frozen v1: `no_match`; meanings: None
- Blind review: `no_match`; meanings: None
- Reviewer rationale: The eligible catalogue has no manuscript content or translation meaning to satisfy this request.
- Reviewer concerns: “This” manuscript is also unidentified; no text is supplied.
- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.

## q-023: Explain the legal inheritance rights of a fictional royal dynasty.

Profile: `crowded`. Review reasons: additional_underspecification_concern.

- Frozen v1: `no_match`; meanings: None
- Blind review: `no_match`; meanings: None
- Reviewer rationale: No fictional dynasty or inheritance-law meanings are present in the eligible catalogue.
- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.

## q-029: Both participants saw different hours. How can their appointment still coincide?

Profile: `crowded`. Review reasons: meaning_group_disagreement.

- Frozen v1: `candidates`; meanings: c_a770511d879a@1 (Confirming that meeting participants interpret an appointment as the same instant despite different local clocks.) OR c_d9d042508bd1@1 (Distinguishing a scheduled instant from the local clock representation used to display it.)
- Blind review: `candidates`; meanings: c_a770511d879a@1 (Confirming that meeting participants interpret an appointment as the same instant despite different local clocks.); c_d9d042508bd1@1 (Distinguishing a scheduled instant from the local clock representation used to display it.)
- Reviewer rationale: Participants can agree on one instant although the local clock displays differ; both appointment agreement and instant-versus-display meanings support the explanation.
- Human decision: **pending**. Record retained meanings/status, rationale and whether v2 is required.

## Other annotations and comments

- q-001: v1 negatives not explicitly assessed: c_b17743b16056@1
- q-005: additional reviewer negatives: c_1512cc4218af@1
- q-006: additional reviewer negatives: c_03a33bb6a24c@1
- q-007: additional reviewer negatives: c_e7079add06b0@1
- q-010: additional reviewer negatives: c_bd460a84ba42@1
- q-012: v1 negatives not explicitly assessed: c_35b409da25dc@1
- q-014: additional reviewer negatives: c_86a98e67cc8b@1
- q-016: v1 negatives not explicitly assessed: c_35b409da25dc@1
- q-018: v1 negatives not explicitly assessed: c_4b55eea17cca@1
- q-025: additional reviewer negatives: c_a66e20e77c44@2
- q-026: additional reviewer negatives: c_a66e20e77c44@1
- q-030: v1 negatives not explicitly assessed: c_5e440be29d2d@1
- q-031: v1 negatives not explicitly assessed: c_65811060cc8f@1
- q-032: additional reviewer negatives: c_86a98e67cc8b@1; v1 negatives not explicitly assessed: c_1512cc4218af@1
- q-033: v1 negatives not explicitly assessed: c_8dbad1bfb317@1
- q-034: v1 negatives not explicitly assessed: c_c98b5ac290ea@1
- q-036: v1 negatives not explicitly assessed: c_03a33bb6a24c@1

Comments on cases without label disagreement:

- q-003: Polarity in the subtitle does not imply a probe or measurement task.
- q-024: An empty profile does not establish absence of relevant memory elsewhere.

## Definition concerns

- c_c98b5ac290ea@1: Its broad wording does not imply that every instrumentation query requires the linked electrical-probe orientation check.

Human adjudication is intentionally limited to the differences and concerns above.
If an accepted decision changes labels or definitions, publish v2 with its own manifest
and keep v1 untouched. Set acceptance thresholds before running any discovery candidate.

