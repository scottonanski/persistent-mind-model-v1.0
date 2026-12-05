import { spawn } from "node:child_process";
import { processStartTime } from "./proc.mjs";
import { presentableText, publishable } from "./presentation.mjs";
import { cliInvocation, resolveSelection } from "./providers.mjs";
import { hashText, mayRedispatch } from "./journal.mjs";

export function spawnLocked({ lockPath, command, args, input }) {
  const child = spawn("flock", ["--no-fork", lockPath, command, ...args], { stdio: ["pipe", "pipe", "pipe"] });
  child.stdin.on("error", () => {});
  child.stdin.end(input);
  return child;
}

function collect(child, timeoutMs) {
  return new Promise((resolve, reject) => {
    const stdout = [];
    const stderr = [];
    const timer = setTimeout(() => {
      child.kill("SIGKILL");
      reject(new Error("PMM timed out."));
    }, timeoutMs);
    child.stdout.on("data", (chunk) => stdout.push(chunk));
    child.stderr.on("data", (chunk) => stderr.push(chunk));
    child.once("error", (error) => {
      clearTimeout(timer);
      reject(error);
    });
    child.once("exit", (status) => {
      clearTimeout(timer);
      resolve({ status, stdout: Buffer.concat(stdout).toString("utf8"), stderr: Buffer.concat(stderr).toString("utf8") });
    });
  });
}

export async function runTurn({
  journal, ledger, provider, model, transcript, itemId, epoch, command, db, tail, spawnProcess = spawnLocked, timeoutMs = 240_000,
}) {
  if (journal.blocksLedger(ledger)) {
    const error = new Error("This ledger has an unresolved voice operation.");
    error.status = 409;
    throw error;
  }
  const resolved = resolveSelection(provider, model);
  const invocation = cliInvocation({ command, db, provider: resolved.provider, model: resolved.model });
  const record = journal.reserve({
    ledger, provider: resolved.provider, model: resolved.model,
    transcriptHash: hashText(transcript), itemId, epoch, tailAtReserve: tail,
  });
  journal.markSpawnRequested(record.id);
  let child;
  try {
    child = spawnProcess({ lockPath: journal.lockPath(record.id), command: invocation.command, args: invocation.args, input: transcript });
  } catch (error) {
    journal.markUncertain(record.id, "Process creation did not yield an identity. Recovery will not launch another turn.");
    throw error;
  }
  if (!child?.pid) {
    journal.markUncertain(record.id, "Process creation did not yield an identity. Recovery will not launch another turn.");
    const error = new Error("CLI process identity was not available.");
    error.status = 502;
    throw error;
  }
  let starttime;
  try { starttime = processStartTime(child.pid); }
  catch (error) {
    journal.markUncertain(record.id, "Process identity could not be recorded. Recovery will not assume the process is absent.");
    throw error;
  }
  const running = journal.recordIdentity(record.id, child.pid, starttime);
  let finished;
  try { finished = await collect(child, timeoutMs); }
  catch (error) {
    journal.markUncertain(record.id, "The CLI process ended without a collected result.");
    throw error;
  }
  let parsed;
  try { parsed = JSON.parse(finished.stdout); }
  catch {
    journal.markUncertain(record.id, "The CLI result was not parseable.");
    const error = new Error("PMM returned an unreadable result.");
    error.status = 502;
    throw error;
  }
  const recorded = journal.recordResult(record.id, parsed, presentableText(parsed.assistant));
  return { ...recorded, exitStatus: finished.status, publishable: publishable(recorded), mayRedispatch: mayRedispatch() };
}
