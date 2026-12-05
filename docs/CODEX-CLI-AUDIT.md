# Codex CLI connection audit

Repository state: `main`, starting HEAD
`539f8930f8a87b5f2d7b76e7f88adde848402a5a`. The pre-existing untracked
`PMM-MACHINE-COGNITION-REPORT.md` was left untouched. This audit covers the
working-tree MCP and connection-helper changes.

Claimed guarantee: Codex can explicitly inspect PMM history without invoking
a model or writing canonical state, and existing MCP turns continue through
the managed PMM runtime.

Actual mechanism: Before this change, `mcp_server.pmm_turn` was already
registered in Codex and executed `oneshot_cli` in a subprocess. New tools use
`EventLog(mode="reader")`. The helper configures a STDIO registration, checks
its real protocol connection, and launches Codex with a suitable tool timeout.

Production paths: `codex_cli.main` -> Codex MCP registration ->
`mcp_server.pmm_status`, `pmm_read_events`, or `pmm_get_event` -> reader
EventLog -> SQLite reads. The unchanged write path is `pmm_turn` ->
`oneshot_cli.run_one_turn` -> writer EventLog -> `RuntimeLoop.run_turn` ->
retrieval/context rendering -> configured model -> terminal event and existing
extraction/validation/promotion paths.

Validation paths: Read bounds and IDs are checked before access. SQLite reader
mode opens an existing database without initialization or a writer lease.
`pmm_get_event` rejects missing IDs. MCP validates tool input schemas. The
connection checker rejects disabled or incomplete tool registrations and
MCP error responses. Existing turns retain budget checks, process admission,
database writer ownership checks, terminal recording, claim validation, and
commitment/identity handling.

Bypass or degradation paths: Calling the Python functions directly still
enforces bounds and reader mode. Explicit `pmm_turn` writes by design; shell
access outside these tools is out of scope. Previews omit metadata and truncate
content, with an explicit flag and full-source retrieval path. Separate read
calls need not share a snapshot. A successful connection check does not test
generation. Ordinary `codex` launches do not inherit the helper's timeout.
Current PMM claim/reference validation remains conditional and does not establish
semantic truth. No new universal validation claim is made.

Preserved form: Full events are returned unchanged by `pmm_get_event`; previews
retain source IDs and event kinds. MCP turns preserve assistant output or a
generation failure through the existing terminal-outcome mechanism.

Promoted form: None for read tools. For turns, only the existing runtime's
extraction, validation, governed append, and projection mechanisms apply.

Integrity tier: Referential validation for exact reads; governance integrity
for nonwriting access. Relationship metadata is exposed, not adjudicated.
Semantic adequacy remains outside the guarantee.

Coverage status: Every new read-tool entry point uses reader mode. No read tool
constructs RuntimeLoop, invokes a provider, or appends an event. The existing
MCP turn producer remains routed through oneshot and RuntimeLoop.

Enforcement status: Reader mode is backed by SQLite `mode=ro`, not just MCP
annotations. Bounds and existence checks are mandatory in the new handlers.
The connection checker respects tool allow/deny lists. Tool descriptions guide
Codex usage but do not guarantee Codex will retrieve history on every turn.

Strongest supported conclusion: Read-only source-history access is implemented
and mandatory within the new read tools. Persistent memory use by Codex is
implemented only when explicitly invoked. Automatic capture, semantic search,
and a Codex model adapter are not implemented by this change.

Implementation evidence: `pmm/runtime/mcp_server.py`,
`pmm/runtime/codex_cli.py`, and the `pmm-codex` project entry point.

Relevant tests: `pmm/tests/test_codex_integration.py` exercises bounds,
pagination, truncation/full-source parity, missing-ledger rejection, reads
alongside an active writer, real STDIO managed turns against a temporary ledger,
source retrieval, server restart persistence, and CLI argument handling.
Existing MCP and oneshot tests cover subprocess failures, contention, and
normal managed-turn behavior.

Post-change verification: The full suite passed (595 tests). After a final CLI
override syntax correction, all 12 integration tests passed again. Ruff, Black,
and `git diff --check` passed for the changed scope. The installed helper
initialized the real registered server and read ledger status successfully.
An isolated Codex home exercised real registration and protocol checking from
outside the checkout, with a database path containing spaces. Codex CLI 0.153.2
confirmed the launcher's effective tool timeout as 300 seconds. No live-model
turn was sent to the user's ledger, and no claim is made that Codex autonomously
chose a PMM tool in an interactive session.

Proposed changes: None beyond this connection scope. No validation policy,
authoritative promotion rule, provider/model setting, or ledger schema changed.
