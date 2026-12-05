# PMM conversational embodiment

Run `./nuance-launch` from the repository. It starts the local server and opens
http://127.0.0.1:8732 in your browser. Use `--no-open` to start only the server.
The launcher uses Node 20+ and the repo's installed PMM Python environment
(`.venv/bin/python`, or set `PMM_NUANCE_PYTHON`).

Set `NUANCE_API_KEY` in the ignored root `.env` or in the launch environment.
Start Ollama with at least one local model installed. The picker uses the same
local `OLLAMA_BASE_URL` as PMM and prefers `PMM_OLLAMA_MODEL` when installed,
then Granite. The browser needs network access to Nuance and the pinned SDK.

Select a model and experimental ledger, click **Connect**, and allow microphone
access. The local camera is disabled. Connecting uses your Nuance credit
allowance. Calls default to five minutes. Set `PMM_NUANCE_SESSION_SECONDS` to
adjust the cap or `PMM_NUANCE_PORT` to change the port. Click **Transcript** to
read both sides, or use the stage's fullscreen button to focus on Mira.

## Speech and persistence

The app uses Nuance's structured responses delegation. An application-side
speech adapter exchanges tool results and can be replaced independently from
the interface and PMM bridge. It submits the delegated request to the managed
one-shot command with the selected Ollama model. It forwards PMM's visible
`assistant` result when the managed turn completes, omitting explicitly marked
provider reasoning. The live transcript tracks
Nuance's transcript and applies corrections to the previous displayed turn.
The delegated request and Nuance's transcript can differ.

Only app-created or app-local experimental ledgers in `data/ledgers/` appear
in the picker. The app passes the selected ledger by an explicit path. The
MCP ledger setting, the normal one-shot default database, and external ledger
paths are outside this selection. App-local session logs in `data/sessions/`
contain generation IDs, PMM event ranges, visible output, outbound commands
and Nuance transcript and delivery observations. The logs include conversational
text and are ignored by Git. Delivery observations are separate from PMM
generation, and the app does not assert that the vendor said the result verbatim.

[Nuance SDK](https://docs.nuancelabs.ai/js-sdk) ·
[Responses delegation](https://docs.nuancelabs.ai/tools) ·
[Transcript and delivery events](https://docs.nuancelabs.ai/follow)

<details>
<summary>Managed-turn boundary verification</summary>

| Field | Finding |
| --- | --- |
| Repository state | PMM baseline `7495a59` with the separate Nuance app in the working tree. |
| Claimed guarantee | App requests for PMM replies use the existing managed turn with the selected experimental ledger. |
| Actual mechanism | The app resolves a named app-local ledger and invokes the managed CLI with the selected Ollama model and the request on stdin. |
| Production paths | `app.mjs` → `delegation.mjs` → `server.mjs` → `pmm.mjs` → `pmm.runtime.oneshot_cli`. |
| Validation paths | The server checks ledger location, installed model and delegation identifiers. Completed PMM output must contain visible conversational text. |
| Bypass or degradation paths | Nuance can speak independently or fail to invoke the tool. Failed PMM turns produce no app-generated answer. |
| Preserved form | Managed PMM events and a separate app session log with the visible reply, proposed speech and observed delivery events. |
| Promoted form | The proposed speech becomes a Nuance tool result. The bridge adds no PMM event types or promotions. |
| Integrity tier | Managed generation and app-side correlation. Audible delivery is unverified. |
| Coverage status | All app-generated replies use this path. Independent Nuance speech is outside it. |
| Enforcement status | The app requires a completed managed result and scopes ledger selection on the server. It cannot enforce what the vendor says aloud. |
| Strongest supported conclusion | The managed-turn path is mandatory for app-generated replies. Live delegation and audible delivery remain unverified. |
| Implementation evidence | The app assigns a generation ID and records the managed event range under the original delegation ID. |
| Relevant tests | Delegation retry and disconnect tests, transcript correction tests, and a local Granite smoke test. |
| Post-change verification | Granite recalled an earlier turn on a fresh ledger. An HTTP test with simulated Nuance returned a real Granite reply, linked it to events 4–14, and reused the result on retry. |
| Proposed changes | None. |

</details>
