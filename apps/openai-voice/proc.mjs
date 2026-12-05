import { readFileSync } from "node:fs";

export function processStartTime(pid) {
  const stat = readFileSync(`/proc/${pid}/stat`, "utf8");
  const end = stat.lastIndexOf(")");
  if (end < 0) throw new Error("Unreadable process stat.");
  const starttime = stat.slice(end + 2).split(" ")[19];
  if (!starttime) throw new Error("Unreadable process start time.");
  return starttime;
}

export function processAlive(pid, starttime) {
  if (!Number.isInteger(pid) || pid <= 0 || starttime == null) return false;
  try { return processStartTime(pid) === String(starttime); }
  catch { return false; }
}
