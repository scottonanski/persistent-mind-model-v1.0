import { execFile } from "node:child_process";

const ollamaUrl = (process.env.OLLAMA_BASE_URL || "http://localhost:11434").replace(/\/$/, "");

export async function installedModels() {
  // PMM's adapter and the model picker must use the same local Ollama instance.
  const endpoint = new URL(ollamaUrl);
  if (!["localhost", "127.0.0.1", "[::1]"].includes(endpoint.hostname)) {
    throw new Error("Set OLLAMA_BASE_URL to a local Ollama instance.");
  }
  const response = await fetch(ollamaUrl + "/api/tags", { signal: AbortSignal.timeout(2500), redirect: "error" });
  if (!response.ok) throw new Error("Ollama did not return its installed models.");
  const { models } = await response.json();
  return models.filter(({ name, remote_host, remote_model }) =>
    name && !remote_host && !remote_model && !/[:\-]cloud$/i.test(name)).map(({ name }) => name);
}

export function managedTurn({ ledger, prompt, model }) {
  const args = ["-m", "pmm.runtime.oneshot_cli", "--db", ledger, "--provider", "ollama", "--model", model];
  return new Promise((resolve, reject) => {
    const child = execFile(process.env.PMM_NUANCE_PYTHON, args,
      { timeout: 240_000, maxBuffer: 2 * 1024 * 1024 }, (error, stdout) => {
        if (error) {
          reject(new Error(error.killed ? "PMM timed out." : "The PMM managed turn failed. Check the local runtime."));
          return;
        }
        try { resolve(JSON.parse(stdout)); }
        catch { reject(new Error("PMM returned an invalid managed-turn result.")); }
      });
    child.stdin.on("error", () => {}); // execFile reports process failures.
    child.stdin.end(prompt);
  });
}

export function conversationalText(visible) {
  if (typeof visible !== "string") return "";
  return visible
    .replace(/<think\b[^>]*>[\s\S]*?<\/think\s*>/gi, "")
    .replace(/^[\s\S]*<\/think\s*>/i, "")
    .replace(/<think\b[^>]*>[\s\S]*$/i, "")
    .trim();
}
