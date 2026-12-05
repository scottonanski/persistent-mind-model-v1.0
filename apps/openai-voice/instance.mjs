import { spawn, spawnSync } from "node:child_process";
import { closeSync, fsyncSync, mkdirSync, openSync, readFileSync, statSync, unlinkSync, writeSync } from "node:fs";
import { dirname } from "node:path";
import { processAlive, processStartTime } from "./proc.mjs";

export function claimInstance(file) {
  mkdirSync(dirname(file), { recursive: true, mode: 0o700 });
  const identity = { pid: process.pid, starttime: processStartTime(process.pid) };
  for (let attempt = 0; attempt < 3; attempt += 1) {
    try {
      const fd = openSync(file, "wx", 0o600);
      try {
        writeSync(fd, JSON.stringify(identity) + "\n");
        fsyncSync(fd);
      } finally { closeSync(fd); }
      return identity;
    } catch (error) {
      if (error.code !== "EEXIST") throw error;
      let existing = null;
      try { existing = JSON.parse(readFileSync(file, "utf8")); }
      catch { existing = null; }
      if (existing?.pid && processAlive(existing.pid, existing.starttime)) {
        const busy = new Error("Another voice server holds this data directory.");
        busy.status = 409;
        throw busy;
      }
      const age = Date.now() - statSync(file).mtimeMs;
      if (!existing?.pid && age < 2000) {
        spawnSync("sleep", ["0.05"]);
        continue;
      }
      unlinkSync(file);
    }
  }
  throw new Error("Could not claim the voice server lock.");
}

export function releaseInstance(file, identity) {
  try {
    const existing = JSON.parse(readFileSync(file, "utf8"));
    if (existing.pid === identity.pid && String(existing.starttime) === String(identity.starttime)) unlinkSync(file);
  } catch { /* the next start reconciles a stale file */ }
}

export function holdServerLock(lockPath) {
  mkdirSync(dirname(lockPath), { recursive: true, mode: 0o700 });
  const child = spawn("flock", ["-n", "--no-fork", lockPath, "sleep", "infinity"], { stdio: "ignore" });
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => resolve(child), 150);
    child.once("exit", (status) => {
      clearTimeout(timer);
      const error = new Error("Another voice server holds the process lock.");
      error.status = status;
      reject(error);
    });
  });
}
