import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { runTurn } from "./dispatch.mjs";
import { claimInstance } from "./instance.mjs";
import { lockHeld, openJournal } from "./journal.mjs";
import { classifyCliResult, presentableText, publishable } from "./presentation.mjs";
import { processAlive, processStartTime } from "./proc.mjs";
import { cliInvocation, resolveSelection } from "./providers.mjs";
import { configMatches, createTranscriptQueue, interpretClientMessage, sessionUpdate } from "./transcripts.mjs";
import { createVoiceServer } from "./server.mjs";
import { connectClientSocket } from "./transcription.mjs";
import { decodeFrames, encodeClientFrame, encodeFrame } from "./ws.mjs";

test("presentation keeps prose and drops think blocks and bare structure", () => {
  assert.equal(presentableText("provider reasoning\n</think>\nThe answer."), "The answer.");
  assert.equal(presentableText("<think>hidden</think>The answer."), "The answer.");
  assert.equal(presentableText("<think>unfinished"), "");
  assert.equal(presentableText('{"event":"assistant"}'), "");
  assert.equal(presentableText("CLAIM something\nCLOSURE other"), "");
  assert.equal(presentableText("The ledger still has an awkward sentence."), "The ledger still has an awkward sentence.");
});

test("a parseable incomplete CLI result is not publishable", () => {
  const dir = mkdtempSync(join(tmpdir(), "pmm-voice-journal-"));
  const journal = openJournal(dir);
  const reserved = journal.reserve({
    ledger: "experimental", provider: "ollama", model: "qwen", transcriptHash: "abc",
    itemId: "item", epoch: "epoch", tailAtReserve: 4,
  });
  journal.markSpawnRequested(reserved.id);
  journal.recordIdentity(reserved.id, process.pid, processStartTime(process.pid));
  const recorded = journal.recordResult(reserved.id, {
    generation_status: "truncated", assistant: "partial words", event_range: { first: 4, last: 6 },
  }, presentableText("partial words"));
  assert.equal(recorded.state, "incomplete");
  assert.equal(publishable(recorded), null);
  assert.equal(classifyCliResult({ generation_status: "complete", assistant: "" }, "").outcome, "incomplete");
  assert.equal(classifyCliResult({ error: "Prompt cannot be empty" }, "").outcome, "incomplete");
  const spoken = journal.recordResult.bind(journal);
  assert.throws(() => spoken(reserved.id, { generation_status: "complete" }, "again"));
  rmSync(dir, { recursive: true, force: true });
});

test("a completed visible reply is the only synthesis input", () => {
  const classified = classifyCliResult({ generation_status: "complete", event_range: { first: 4, last: 8 } }, "Two plus two is four.");
  assert.equal(classified.outcome, "complete");
  assert.equal(classified.presentable, "Two plus two is four.");
});

test("provider prefixes are rejected when they conflict and otherwise preserved", () => {
  assert.throws(() => resolveSelection("openai", "ollama:granite4.2:8b"), /conflicts/);
  assert.deepEqual(resolveSelection("ollama", "granite4.2:8b"), { provider: "ollama", model: "granite4.2:8b" });
  assert.deepEqual(cliInvocation({ command: "python", db: "/tmp/ledger.sqlite3", provider: "openai", model: "openai:gpt-4.1" }), {
    command: "python",
    args: ["-m", "pmm.runtime.oneshot_cli", "--db", "/tmp/ledger.sqlite3", "--provider", "openai", "--model", "gpt-4.1"],
    resolved: { provider: "openai", model: "gpt-4.1" },
  });
  assert.equal(cliInvocation({ command: "python", db: "/tmp/x", provider: "dummy", model: "fixture" }).args[5], "dummy");
});

test("transcription config and commit order reject browser text", () => {
  assert.equal(configMatches({ type: "session.updated", session: sessionUpdate.session }), true);
  assert.equal(configMatches({ type: "session.updated", session: { type: "transcription", audio: { input: { turn_detection: { type: "server_vad" } } } } }), false);
  const queue = createTranscriptQueue();
  assert.deepEqual(queue.noteCompleted("b", "second"), []);
  assert.deepEqual(queue.noteCommit("a"), []);
  assert.deepEqual(queue.noteCompleted("a", " first "), [{ itemId: "a", transcript: "first" }]);
  assert.deepEqual(queue.noteCommit("b"), [{ itemId: "b", transcript: "second" }]);
  assert.deepEqual(queue.noteCompleted("a", "duplicate"), []);
  assert.equal(interpretClientMessage(JSON.stringify({ type: "transcript", text: "not from OpenAI" })).type, "rejected");
  assert.equal(interpretClientMessage(JSON.stringify({ type: "commit" })).type, "commit");
});

test("a crash after spawn and before identity fails closed while the process lives", () => {
  const dir = mkdtempSync(join(tmpdir(), "pmm-voice-spawn-"));
  const journal = openJournal(dir);
  const record = journal.reserve({
    ledger: "experimental", provider: "ollama", model: "granite", transcriptHash: "hash",
    itemId: "item-1", epoch: "epoch", tailAtReserve: 3,
  });
  journal.markSpawnRequested(record.id);
  const child = spawn("flock", ["--no-fork", journal.lockPath(record.id), "sleep", "30"], { stdio: "ignore" });
  assert.equal(lockHeld(journal.lockPath(record.id)), true);
  const [reconciled] = journal.reconcile(() => 3);
  assert.equal(reconciled.state, "spawn_requested");
  assert.equal(reconciled.blocked, true);
  assert.equal(journal.blocksLedger("experimental"), true);
  assert.throws(() => {
    if (journal.blocksLedger("experimental")) throw new Error("This ledger has an unresolved voice operation.");
  }, /unresolved/);
  child.kill("SIGKILL");
  const gone = spawnSync("flock", ["-w", "2", journal.lockPath(record.id), "true"], { encoding: "utf8" });
  assert.equal(gone.status, 0);
  const [after] = journal.reconcile(() => 3);
  assert.equal(after.state, "uncertain");
  assert.equal(journal.blocksLedger("experimental"), false);
  assert.match(after.reason, /will not assume/);
  rmSync(dir, { recursive: true, force: true });
});

test("a dead identified process with an unchanged tail is failed, and a moved tail stays uncertain", () => {
  const dir = mkdtempSync(join(tmpdir(), "pmm-voice-dead-"));
  const journal = openJournal(dir);
  const first = journal.reserve({
    ledger: "experimental", provider: "dummy", model: "fixture", transcriptHash: "h",
    itemId: "i", epoch: "e", tailAtReserve: 2,
  });
  journal.markSpawnRequested(first.id);
  journal.recordIdentity(first.id, 1, "not-this-process");
  assert.equal(processAlive(1, "not-this-process"), false);
  const [failed] = journal.reconcile(() => 2);
  assert.equal(failed.state, "failed");
  const second = journal.reserve({
    ledger: "other", provider: "dummy", model: "fixture", transcriptHash: "h2",
    itemId: "i2", epoch: "e", tailAtReserve: 2,
  });
  journal.markSpawnRequested(second.id);
  journal.recordIdentity(second.id, 1, "not-this-process");
  const records = journal.reconcile((ledger) => ledger === "other" ? 9 : 2);
  const uncertain = records.find((record) => record.id === second.id);
  assert.equal(uncertain.state, "uncertain");
  rmSync(dir, { recursive: true, force: true });
});

test("a second server instance cannot claim a live data directory", () => {
  const dir = mkdtempSync(join(tmpdir(), "pmm-voice-instance-"));
  const file = join(dir, "instance.json");
  claimInstance(file);
  assert.throws(() => claimInstance(file), /Another voice server/);
  rmSync(dir, { recursive: true, force: true });
});

test("browser text does not dispatch and hang-up closes transcription", async () => {
  const dir = mkdtempSync(join(tmpdir(), "pmm-voice-server-"));
  let opened;
  const voice = await createVoiceServer({
    port: 0, dataDir: dir, claim: true, lock: true, allowMissingKey: true,
    python: process.env.PMM_VOICE_PYTHON || "python3",
    openTranscription(options) {
      opened = { ...options, closed: false, commits: 0 };
      return {
        ready: Promise.resolve(),
        append() {},
        commit() { opened.commits += 1; },
        close() { opened.closed = true; },
      };
    },
  });
  const address = await voice.listen();
  const origin = `http://127.0.0.1:${address.port}`;
  const created = await fetch(`${origin}/api/ledger`, {
    method: "POST", headers: { Origin: origin, "Content-Type": "application/json" },
    body: JSON.stringify({ name: "sample" }),
  });
  assert.equal(created.status, 200);
  const session = await fetch(`${origin}/api/session`, {
    method: "POST", headers: { Origin: origin, "Content-Type": "application/json" },
    body: JSON.stringify({ provider: "ollama", model: "granite4.2:8b", ledger: "sample" }),
  }).then((response) => response.json());
  const socket = await connectClientSocket(
    `ws://127.0.0.1:${address.port}/api/session/${session.id}/audio?token=${session.token}`,
    { Origin: origin },
  );
  socket.write(encodeClientFrame(1, JSON.stringify({ type: "transcript", text: "pretend this was heard" })));
  socket.write(encodeClientFrame(2, Buffer.from([0, 1, 0, 1])));
  socket.write(encodeClientFrame(1, JSON.stringify({ type: "commit" })));
  await new Promise((resolve) => setTimeout(resolve, 100));
  assert.equal(opened.commits, 1);
  assert.equal(voice.journal.list().some((record) => record.state === "running" || record.state === "complete"), false);
  socket.write(encodeClientFrame(1, JSON.stringify({ type: "hangup" })));
  await new Promise((resolve) => setTimeout(resolve, 50));
  assert.equal(opened.closed, true);
  socket.destroy();
  const frame = encodeFrame(1, JSON.stringify({ type: "status", state: "offline" }));
  assert.equal(decodeFrames(frame).frames[0].opcode, 1);
  await voice.close();
  rmSync(dir, { recursive: true, force: true });
});

test("runTurn records one dummy reply and does not synthesize an error result", async () => {
  const python = process.env.PMM_VOICE_PYTHON;
  if (!python) return;
  const dir = mkdtempSync(join(tmpdir(), "pmm-voice-turn-"));
  const journal = openJournal(join(dir, "operations"));
  const db = join(dir, "ledger.sqlite3");
  const outcome = await runTurn({
    journal, ledger: "experimental", provider: "dummy", model: "fixture",
    transcript: "What is two plus two?", itemId: "item", epoch: "epoch",
    command: python, db, tail: 0, timeoutMs: 120_000,
  });
  assert.equal(outcome.state, "complete");
  assert.match(outcome.publishable, /Echo: What is two plus two\?/);
  assert.equal(outcome.mayRedispatch, false);
  const bad = journal.reserve({
    ledger: "experimental", provider: "dummy", model: "fixture", transcriptHash: "x",
    itemId: "other", epoch: "epoch", tailAtReserve: 0,
  });
  journal.markSpawnRequested(bad.id);
  journal.recordIdentity(bad.id, process.pid, processStartTime(process.pid));
  const incomplete = journal.recordResult(bad.id, { generation_status: "length", assistant: "cut off" }, "cut off");
  assert.equal(publishable(incomplete), null);
  rmSync(dir, { recursive: true, force: true });
});
