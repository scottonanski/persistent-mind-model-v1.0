# Fixture audit: user-adjudicated v2

**Repository state:** `main`, `539f8930f8a87b5f2d7b76e7f88adde848402a5a`.
Pre-existing changes preserved. V2 copies v1 and applies the four user-selected
meaning-group changes plus their two dependent zero-overlap metadata removals.
The frozen architecture, production code and live ledger are unchanged.

**Claimed guarantee:** An identifiable, internally consistent fixture carrying
the user's eight-case adjudication, with only four meaning groups changed from
v1. This is not a claim that a discovery mechanism passes its semantic cases.

**Actual mechanism:** Authored JSON definitions, profiles and queries;
separate oracle labels and graph fixtures; SHA-256 manifest; read-only verifier.

**Production paths:** None added or invoked. Candidate discovery implementations
are not included in this corpus.

**Validation paths:** `verify.py` checks manifest membership/hashes, unique
identities, definition revisions, profile membership, expected references,
declared literal-word disjointness and the fixture-only graph control sets.

**Bypass or degradation paths:** Giving an implementation oracle files, tuning
on evaluation labels, failing to filter catalogue input by profile, mutating
and resealing a corpus without a new identity, or misrepresenting all labels as
independently human-reviewed. The corpus files do not enforce process
isolation around a future evaluator.

**Preserved form:** Authored artifacts identified by the manifest; candidate
results must be preserved separately alongside that manifest's own digest.

**Promoted form:** None. Fixture meanings, relationships and fictional thoughts
are not canonical PMM events, beliefs or annotation results.

**Integrity tier:** Structural consistency and byte identity are checkable.
Four disputed meaning groups were user-adjudicated; the other 32 label rows and
the authored definitions have not each received independent human review.

**Coverage status:** Finite fixture coverage across eight subject areas,
revisions, near neighbors and negative/failure cases. The crowded profile has
52 definitions; large-scale coverage and live ontology construction are untested.
Nine positive query/definition/source pairs retain declared literal disjointness.

**Enforcement status:** The standalone verifier checks the declared artifact
constraints. It is not installed as a production validator or model evaluator.

**Strongest supported conclusion:** V2 preserves v1 inputs and the 32 unchanged
label rows, applies the four human-selected meaning groups, and supplies a new
frozen comparison identity. Structural verification does not establish semantic
recall or correct catalogue construction.

**Implementation evidence:** Files enumerated by `manifest.json`; exposure and
scoring boundaries in `README.md`. No runtime imports or integration changes.

**Relevant tests:** Read-only positive verification, isolated corrupt-copy
checks, and a v1/v2 comparison of every input and label row. These test fixture
integrity and revision scope, not model quality; results are stored outside
this frozen version directory.

**Post-change verification:** Manifest, references, remaining zero-overlap
claims, fixture controls and exact v1/v2 delta checked. Production diff and
frozen architecture unchanged.
No full production-suite rerun or model call is required to validate this data.

**Proposed changes:** Agree quality thresholds before evaluating a discovery
candidate. If further review changes this fixture, publish another version;
do not alter v2 to fit model results.
