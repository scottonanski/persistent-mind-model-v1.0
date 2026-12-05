# Fixture audit

**Repository state:** `main`, `539f8930f8a87b5f2d7b76e7f88adde848402a5a`.
Pre-existing changes preserved. This corpus is isolated under `experiments/`;
the frozen architecture, production code and live ledger are unchanged.

**Claimed guarantee:** An identifiable, internally consistent shared semantic
fixture for comparing catalogue discovery without altering production history.
This is not a claim that a discovery mechanism passes its semantic cases.

**Actual mechanism:** Authored JSON definitions, profiles and queries;
separate oracle labels and graph fixtures; SHA-256 manifest; read-only verifier.

**Production paths:** None added or invoked. Candidate discovery implementations
are not included in this corpus.

**Validation paths:** `verify.py` checks manifest membership/hashes, unique
identities, definition revisions, profile membership, expected references,
declared literal-word disjointness and the fixture-only graph control sets.

**Bypass or degradation paths:** Giving an implementation oracle files, tuning
on evaluation labels, failing to filter catalogue input by profile, mutating
and resealing a corpus without a new identity, or misrepresenting authored
labels as independently reviewed. The corpus files do not enforce process
isolation around a future evaluator.

**Preserved form:** Authored artifacts identified by the manifest; candidate
results must be preserved separately alongside that manifest's own digest.

**Promoted form:** None. Fixture meanings, relationships and fictional thoughts
are not canonical PMM events, beliefs or annotation results.

**Integrity tier:** Structural consistency and byte identity are checkable.
Semantic relevance labels are assistant-authored and await independent review.

**Coverage status:** Finite fixture coverage across eight subject areas,
revisions, near neighbors and negative/failure cases. The crowded profile has
52 definitions; large-scale coverage and live ontology construction are untested.

**Enforcement status:** The standalone verifier checks the declared artifact
constraints. It is not installed as a production validator or model evaluator.

**Strongest supported conclusion:** The corpus provides a frozen comparison
input and proposed semantic oracle. Passing structural verification does not
establish semantic recall or correct catalogue construction.

**Implementation evidence:** Files enumerated by `manifest.json`; exposure and
scoring boundaries in `README.md`. No runtime imports or integration changes.

**Relevant tests:** Read-only positive verification and isolated corrupt-copy
checks. These test fixture integrity, not model quality; results are stored
outside this frozen version directory.

**Post-change verification:** Manifest, references, zero-overlap claims and
fixture controls checked. Production diff and frozen architecture unchanged.
No full production-suite rerun or model call is required to validate this data.

**Proposed changes:** Independently review semantic labels and agree quality
thresholds before choosing a mechanism. If this authored fixture needs correction,
publish another corpus version; do not alter this one to fit model results.
