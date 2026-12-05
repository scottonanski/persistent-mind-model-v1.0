import { randomUUID } from "node:crypto";
import { spawn } from "node:child_process";
import { appendFile, lstat, mkdir, readFile, readdir } from "node:fs/promises";
import { createServer } from "node:http";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { responsesDelegation } from "./delegation.mjs";
import { conversationalText, installedModels, managedTurn } from "./pmm.mjs";

const port = Number(process.env.PMM_NUANCE_PORT || 8732);
const origin = "http://127.0.0.1:" + port;
const seconds = Number(process.env.PMM_NUANCE_SESSION_SECONDS || 300);
if (!Number.isInteger(port) || port < 1 || port > 65535 ||
    !Number.isInteger(seconds) || seconds < 60 || seconds > 3600) {
  throw new Error("Set a valid port and a session limit of 60 to 3600 seconds.");
}
const data = fileURLToPath(new URL("./data/", import.meta.url));
const ledgersDir = join(data, "ledgers");
const sessionsDir = join(data, "sessions");
const defaultLedger = "experimental";
const validName = /^[a-z0-9][a-z0-9-]{0,39}$/;
const assets = new Map([
  ["/", ["./index.html", "text/html"]], ["/app.css", ["./app.css", "text/css"]],
  ["/app.mjs", ["./app.mjs", "text/javascript"]], ["/delegation.mjs", ["./delegation.mjs", "text/javascript"]],
  ["/turns.mjs", ["../../experiments/mira_probe/turns.mjs", "text/javascript"]],
]);
const sessions = new Map();
const activeLedgers = new Set();

class HttpError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

async function directory(path) {
  try { await mkdir(path, { mode: 0o700 }); }
  catch (error) { if (error.code !== "EEXIST") throw error; }
  if (!(await lstat(path)).isDirectory()) throw new Error("An app data path is not a private directory.");
}

await directory(data);
await directory(ledgersDir);
await directory(sessionsDir);
await directory(join(ledgersDir, defaultLedger));

async function ledgerFile(name) {
  if (typeof name !== "string" || !validName.test(name)) throw new HttpError(400, "Choose an experimental ledger.");
  const folder = join(ledgersDir, name);
  if (!(await lstat(folder).catch(() => null))?.isDirectory()) throw new HttpError(400, "Choose an experimental ledger.");
  for (const entry of await readdir(folder)) {
    const stat = await lstat(join(folder, entry));
    if (!stat.isFile() || stat.nlink !== 1) throw new HttpError(409, "This ledger directory contains a linked or unsupported file.");
  }
  return join(folder, "ledger.sqlite3");
}

async function nuance(path, payload) {
  const key = process.env.NUANCE_API_KEY;
  if (!key) throw new HttpError(503, "Add NUANCE_API_KEY to the local .env file and restart.");
  const response = await fetch("https://api.nuancelabs.ai" + path, {
    method: payload ? "POST" : "GET",
    headers: { Authorization: "Bearer " + key, "Content-Type": "application/json" },
    body: payload && JSON.stringify(payload), signal: AbortSignal.timeout(15000), redirect: "error",
  }).catch(() => { throw new HttpError(502, "Nuance is unreachable."); });
  if (!response.ok) throw new HttpError(502, "Nuance " + path + " returned HTTP " + response.status + ".");
  return response.json();
}

async function jsonBody(request) {
  const chunks = [];
  let bytes = 0;
  for await (const chunk of request) {
    bytes += chunk.length;
    if (bytes > 131072) throw new HttpError(413, "Request is too large.");
    chunks.push(chunk);
  }
  try { return JSON.parse(Buffer.concat(chunks)); }
  catch { throw new HttpError(400, "Expected JSON."); }
}

function record(session, kind, details) {
  return appendFile(join(sessionsDir, session.id + ".jsonl"), JSON.stringify({
    time: new Date().toISOString(), kind, ...details,
  }) + "\n", { mode: 0o600 });
}

async function settings() {
  const entries = await readdir(ledgersDir, { withFileTypes: true });
  const ledgers = entries.filter((entry) => entry.isDirectory() && validName.test(entry.name)).map((entry) => entry.name).sort();
  let models = [];
  let inferenceError;
  try { models = await installedModels(); }
  catch (error) { inferenceError = error.cause ? "Local Ollama is offline." : error.message; }
  const preferred = process.env.PMM_OLLAMA_MODEL;
  return { models, ledgers, seconds, defaultLedger, inferenceError, keyConfigured: Boolean(process.env.NUANCE_API_KEY),
    defaultModel: models.find((model) => model === preferred) ?? models.find((model) => /^granite/i.test(model)) ?? models[0] };
}

async function start({ model, ledger }) {
  await ledgerFile(ledger);
  if (!(await installedModels()).includes(model)) throw new HttpError(400, "Choose an installed local Ollama model.");
  const usage = await nuance("/usage");
  if (!(usage.available_credits > 0)) throw new HttpError(409, "No Nuance credits are available.");
  if (usage.active_sessions >= usage.limits?.concurrent_sessions) {
    throw new HttpError(409, "All Nuance call slots are in use.");
  }
  const { token, warnings } = await nuance("/session-tokens", {
    end_user_id: "pmm-nuance-local",
    personality: {
      persona_id: "mira",
      system_prompt: "You are Mira, the audiovisual interface for the Persistent Mind Model. Use the delegated PMM response for substantive replies. Deliver it faithfully and conversationally. When you cannot obtain a response from PMM, say so briefly.",
    },
    interface_setup: { video: { input: { camera: false } }, delegation: responsesDelegation },
  });
  if (!token || warnings?.length) throw new HttpError(502, "Nuance did not accept the requested session configuration.");
  const id = randomUUID();
  const session = { id, model, ledger, calls: new Map(), expires: Date.now() + (seconds + 60) * 1000 };
  for (const [key, old] of sessions) if (old.expires < Date.now()) sessions.delete(key);
  await record(session, "session.prepared", { model, ledger, seconds, route: responsesDelegation.type });
  sessions.set(id, session);
  return { id, token, seconds };
}

function generate(session, { callId, delegationId, prompt }) {
  if (typeof callId !== "string" || !callId || callId.length > 256 ||
      typeof delegationId !== "string" || !delegationId || delegationId.length > 256 ||
      typeof prompt !== "string" || !prompt.trim() || prompt.length > 16000) {
    throw new HttpError(400, "PMM could not read the delegated request.");
  }
  if (session.calls.has(delegationId)) {
    const previous = session.calls.get(delegationId);
    if (previous.callId === callId && previous.prompt === prompt) return previous.result;
    throw new HttpError(409, "PMM already received this handoff.");
  }
  if (activeLedgers.has(session.ledger)) throw new HttpError(409, "PMM is still processing the previous turn.");
  activeLedgers.add(session.ledger);
  const result = (async () => {
    const generationId = randomUUID();
    try {
      await record(session, "generation.started", { generationId, callId, delegationId, prompt });
      const output = await managedTurn({ ledger: await ledgerFile(session.ledger), model: session.model, prompt });
      const spokenText = conversationalText(output.assistant);
      await record(session, "generation.finished", {
        generationId, callId, delegationId, status: output.generation_status,
        eventRange: output.event_range, visible: output.assistant, proposedSpeech: spokenText,
      });
      if (output.generation_status !== "complete" || !spokenText) {
        throw new HttpError(502, "PMM did not complete a visible reply.");
      }
      return { output: spokenText, generationId };
    } catch (error) {
      await record(session, "generation.error", { generationId, callId, delegationId, message: error.message });
      throw error instanceof HttpError ? error : new HttpError(502, error.message);
    } finally { activeLedgers.delete(session.ledger); }
  })();
  session.calls.set(delegationId, { callId, prompt, result });
  return result;
}

const server = createServer(async (request, response) => {
  const reply = (status, body) => response.writeHead(status, {
    "Content-Type": "application/json", "Cache-Control": "no-store",
  }).end(JSON.stringify(body));
  try {
    if (request.headers.host !== new URL(origin).host ||
        (request.method === "POST" && request.headers.origin !== origin)) {
      throw new HttpError(403, "Open the app using its local address.");
    }
    const asset = assets.get(request.url);
    if (request.method === "GET" && asset) {
      const body = await readFile(new URL(asset[0], import.meta.url));
      return response.writeHead(200, { "Content-Type": asset[1] + "; charset=utf-8" }).end(body);
    }
    if (request.method === "GET" && request.url === "/api/settings") return reply(200, await settings());
    if (request.method === "POST") {
      const body = await jsonBody(request);
      if (!body || typeof body !== "object" || Array.isArray(body)) throw new HttpError(400, "Expected a JSON object.");
      if (request.url === "/api/ledger") {
        if (typeof body.name !== "string" || !validName.test(body.name)) throw new HttpError(400, "Use 1–40 lowercase letters, digits, or hyphens.");
        await directory(join(ledgersDir, body.name));
        return reply(200, { name: body.name });
      }
      if (request.url === "/api/session") return reply(200, await start(body));
      const match = /^\/api\/session\/([a-f\d-]+)\/(turn|trace|close)$/.exec(request.url);
      const session = match && sessions.get(match[1]);
      if (session && session.expires >= Date.now()) {
        if (match[2] === "turn" && !session.closed) return reply(200, await generate(session, body));
        if (match[2] === "trace") {
          await record(session, "interface.observation", { observation: body });
          return reply(200, {});
        }
        if (match[2] === "close") {
          session.closed = true;
          await record(session, "session.closed", {});
          return reply(200, {});
        }
      }
    }
    return reply(404, { error: "Endpoint or session unavailable." });
  } catch (error) {
    if (!(error instanceof HttpError)) console.error(error.message);
    reply(error.status || 500, { error: error.status ? error.message : "The local service could not complete that request." });
  }
});
server.listen(port, "127.0.0.1", () => {
  console.log("PMM conversational interface: " + origin);
  if (process.argv.includes("--no-open")) return;
  const opener = process.platform === "darwin" ? "open" : "xdg-open";
  const browser = spawn(opener, [origin], { stdio: "ignore", detached: true });
  browser.on("error", () => console.log("Open " + origin + " in your browser."));
  browser.unref();
});
