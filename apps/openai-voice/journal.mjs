import { createHash, randomUUID } from "node:crypto";
import { spawnSync } from "node:child_process";
import { closeSync, fsyncSync, mkdirSync, openSync, readFileSync, readdirSync, renameSync, statSync, unlinkSync, writeSync } from "node:fs";
import { dirname, join } from "node:path";
import { processAlive } from "./proc.mjs";
import { classifyCliResult, publishable } from "./presentation.mjs";

const idPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export function hashText(text) {
  return createHash("sha256").update(text, "utf8").digest("hex");
}

function persist(dir, record) {
  if (!idPattern.test(record.id)) throw new Error("Invalid operation id.");
  const finalPath = join(dir, record.id + ".json");
  const temporary = join(dir, `.${record.id}.${process.pid}.tmp`);
  const fd = openSync(temporary, "w", 0o600);
  try {
    writeSync(fd, JSON.stringify(record) + "\n");
    fsyncSync(fd);
  } finally { closeSync(fd); }
  renameSync(temporary, finalPath);
  const directory = openSync(dir, "r");
  try { fsyncSync(directory); }
  finally { closeSync(directory); }
  return record;
}

export function lockHeld(lockPath) {
  mkdirSync(dirname(lockPath), { recursive: true, mode: 0o700 });
  const probe = spawnSync("flock", ["-n", lockPath, "true"], { encoding: "utf8" });
  if (probe.error) throw probe.error;
  if (probe.status === 0) return false;
  if (probe.status === 1) return true;
  throw new Error(probe.stderr || "Could not probe the process lock.");
}

export function openJournal(dir) {
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  const file = (id) => join(dir, id + ".json");
  const read = (id) => {
    if (!idPattern.test(id)) throw new Error("Invalid operation id.");
    return JSON.parse(readFileSync(file(id), "utf8"));
  };
  return {
    dir,
    lockPath: (id) => join(dir, id + ".lock"),
    reserve(fields) {
      const id = fields.id || randomUUID();
      return persist(dir, {
        id,
        ledger: fields.ledger,
        provider: fields.provider,
        model: fields.model,
        transcriptHash: fields.transcriptHash,
        itemId: fields.itemId,
        epoch: fields.epoch,
        tailAtReserve: fields.tailAtReserve,
        state: "reserved",
        pid: null,
        starttime: null,
        result: null,
        reason: null,
      });
    },
    markSpawnRequested(id) {
      const current = read(id);
      if (current.state !== "reserved") throw new Error("Reservation is not awaiting spawn.");
      return persist(dir, { ...current, state: "spawn_requested" });
    },
    recordIdentity(id, pid, starttime) {
      const current = read(id);
      if (current.state !== "spawn_requested") throw new Error("Process identity is not expected for this reservation.");
      if (!Number.isInteger(pid) || pid <= 0 || starttime == null) {
        throw new Error("Process identity is incomplete.");
      }
      return persist(dir, { ...current, state: "running", pid, starttime: String(starttime) });
    },
    recordResult(id, parsed, presentable) {
      const current = read(id);
      if (current.state !== "running" && current.state !== "spawn_requested") {
        throw new Error("This reservation cannot accept a CLI result.");
      }
      const result = classifyCliResult(parsed, presentable);
      return persist(dir, {
        ...current,
        state: result.outcome === "complete" ? "complete" : "incomplete",
        result,
        reason: result.outcome === "complete" ? null : "Durable CLI output is not a completed visible reply.",
      });
    },
    markCancelled(id, reason) {
      return persist(dir, { ...read(id), state: "cancelled", reason });
    },
    markUncertain(id, reason) {
      return persist(dir, { ...read(id), state: "uncertain", reason });
    },
    read,
    list() {
      return readdirSync(dir).filter((name) => name.endsWith(".json")).map((name) => JSON.parse(readFileSync(join(dir, name), "utf8")));
    },
    reconcile(tailOf = () => null) {
      const records = [];
      for (const record of this.list()) {
        records.push(persist(dir, reconcileRecord(record, this.lockPath(record.id), tailOf)));
      }
      return records;
    },
    blocksLedger(ledger) {
      return this.list().some((record) => record.ledger === ledger && blocks(record, this.lockPath(record.id)));
    },
  };
}

export function reconcileRecord(record, lockPath, tailOf = () => null) {
  if (["complete", "incomplete", "uncertain", "failed", "cancelled", "abandoned"].includes(record.state)) {
    return record;
  }
  if (record.state === "reserved") {
    return { ...record, state: "abandoned", reason: "Reservation ended before a process was requested." };
  }
  const held = lockHeld(lockPath);
  const alive = processAlive(record.pid, record.starttime);
  if (record.state === "spawn_requested") {
    if (held || alive) {
      return { ...record, blocked: true, reason: "A process may be alive without a durable identity." };
    }
    return { ...record, state: "uncertain", blocked: false, reason: "Spawn was requested before its process identity was durable. Recovery will not assume that no process was launched." };
  }
  if (record.state === "running") {
    if (held || alive) {
      return { ...record, blocked: true, reason: "The originating process may still write." };
    }
    let tail = null;
    try { tail = tailOf(record.ledger); }
    catch { tail = null; }
    if (tail !== null && tail === record.tailAtReserve) {
      return { ...record, state: "failed", blocked: false, reason: "The recorded process is gone and the ledger tail is unchanged." };
    }
    return {
      ...record,
      state: "uncertain",
      blocked: false,
      reason: "The recorded process is gone, but its result was not durable. Recovery will not invent a successful turn.",
    };
  }
  return { ...record, state: "uncertain", reason: "Unrecognized operation state." };
}

function blocks(record, lockPath) {
  if (record.state === "spawn_requested" || record.state === "running") {
    return Boolean(record.blocked) || lockHeld(lockPath) || processAlive(record.pid, record.starttime);
  }
  return false;
}

export function mayRedispatch() {
  return false;
}

export { publishable };

export function removeJournalFile(dir, id) {
  if (!idPattern.test(id)) throw new Error("Invalid operation id.");
  unlinkSync(join(dir, id + ".json"));
  statSync(dir);
}
