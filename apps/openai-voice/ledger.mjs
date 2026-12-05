import { lstat, mkdir, readdir } from "node:fs/promises";
import { join } from "node:path";
import { spawnSync } from "node:child_process";

export const validName = /^[a-z0-9][a-z0-9-]{0,39}$/;

export async function ensureDirectory(path) {
  try { await mkdir(path, { mode: 0o700 }); }
  catch (error) { if (error.code !== "EEXIST") throw error; }
  if (!(await lstat(path)).isDirectory()) throw new Error("An app data path is not a private directory.");
}

export async function ledgerFile(ledgersDir, name) {
  if (typeof name !== "string" || !validName.test(name)) {
    const error = new Error("Choose an experimental ledger.");
    error.status = 400;
    throw error;
  }
  const folder = join(ledgersDir, name);
  if (!(await lstat(folder).catch(() => null))?.isDirectory()) {
    const error = new Error("Choose an experimental ledger.");
    error.status = 400;
    throw error;
  }
  for (const entry of await readdir(folder)) {
    const stat = await lstat(join(folder, entry));
    if (!stat.isFile() || stat.nlink !== 1) {
      const error = new Error("This ledger directory contains a linked or unsupported file.");
      error.status = 409;
      throw error;
    }
  }
  return join(folder, "ledger.sqlite3");
}

export function ledgerTail(python, db) {
  const probe = spawnSync(python, ["-c", `
import os, sqlite3, sys
path = sys.argv[1]
if not os.path.exists(path):
    print(0)
    raise SystemExit
uri = "file:" + path + "?mode=ro"
conn = sqlite3.connect(uri, uri=True)
try:
    row = conn.execute("select max(id) from events").fetchone()
except sqlite3.OperationalError:
    print(0)
else:
    print(0 if row[0] is None else int(row[0]))
`, db], { encoding: "utf8" });
  if (probe.status !== 0) {
    const error = new Error("The ledger tail could not be read.");
    error.status = 409;
    throw error;
  }
  return Number(probe.stdout.trim());
}
