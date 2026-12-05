import { randomUUID } from "node:crypto";
import { appendFile, mkdir, readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";

const origin = "http://127.0.0.1:8731";
const key = process.env.NUANCE_API_KEY;
const files = new Map([
  ["/", ["index.html", "text/html"]],
  ["/page.mjs", ["page.mjs", "text/javascript"]],
  ["/turns.mjs", ["turns.mjs", "text/javascript"]],
]);
const answerTool = {
  type: "function", name: "fixed_answer", description: "Get the application answer to the spoken request.",
  parameters: { type: "object", properties: { request: { type: "string" } }, required: ["request"] },
};

async function nuance(path, body) {
  if (!key) throw new Error("NUANCE_API_KEY is missing. No Nuance request was sent.");
  const response = await fetch("https://api.nuancelabs.ai" + path, {
    method: body ? "POST" : "GET",
    headers: { Authorization: "Bearer " + key, "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
    signal: AbortSignal.timeout(15000),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(`Nuance ${path} returned HTTP ${response.status} (${result.error?.code ?? result.code ?? "unknown"}).`);
  return result;
}

async function readBody(request, limit) {
  let length = 0;
  const chunks = [];
  for await (const chunk of request) {
    length += chunk.length;
    if (length > limit) throw new Error("Request exceeded its size limit.");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

const runs = new Map();
const runsDirectory = new URL("runs/", import.meta.url);
let activeRun = null;

async function startRun(options) {
  const { route, seconds, secondsPerCredit, miraVerified, rateSource } = options;
  if (!["A", "B", "C"].includes(route) || miraVerified !== true || !rateSource?.trim() ||
      !Number.isInteger(seconds) || seconds < 60 || seconds > 300 ||
      !Number.isInteger(secondsPerCredit) || secondsPerCredit < 1) {
    throw new Error("Confirm Mira and the credit rate. Use a session limit of 60–300 seconds.");
  }
  const before = await nuance("/usage");
  const renewalTime = before.credits?.renews_at ?? "";
  const renewal = Date.parse(/(?:Z|[+-]\d{2}:\d{2})$/.test(renewalTime) ? renewalTime : renewalTime + "Z");
  const required = Math.ceil(seconds / secondsPerCredit);
  if (!(before.credits?.remaining >= required) || !(renewal > Date.now() + (seconds + 120) * 1000)) {
    throw new Error("The verified daily allowance cannot cover the trial before renewal.");
  }
  if (before.active_sessions !== 0) throw new Error("Wait for the organization's active sessions to end.");
  const prompts = {
    A: "You are Mira in a conversation test. When the application supplies an answer, say it faithfully in one short sentence.",
    B: "You are Mira in a conversation test. Hand off every substantive spoken request to the client. Wait for the result and say it faithfully.",
    C: "You are Mira in a conversation test. Delegate every substantive spoken request. Wait for the result and say it faithfully.",
  };
  const delegation = route === "A" ? { type: "none" } : { type: "client" };
  const tokenResult = await nuance("/session-tokens", {
    end_user_id: "mira-probe-local-operator",
    personality: { persona_id: "mira", system_prompt: prompts[route] },
    interface_setup: {
      video: { input: { camera: false } },
      delegation: route === "C" ? {
        type: "responses",
        responses: { model: "default", tools: [answerTool],
          instructions: "For every substantive request call fixed_answer once with the full request. Convey its result faithfully." },
      } : delegation,
    },
  });
  if (!tokenResult.token || tokenResult.warnings?.length) {
    throw new Error("Nuance returned no token or configuration warnings. Inspect the token configuration before opening a session.");
  }
  const id = randomUUID();
  const dir = new URL(id + "/", runsDirectory);
  await mkdir(runsDirectory, { recursive: true, mode: 0o700 });
  await mkdir(dir, { mode: 0o700 });
  await writeFile(new URL("before.json", dir), JSON.stringify({ before, options, required }, null, 2));
  runs.set(id, { dir, before });
  return { id, token: tokenResult.token };
}

createServer(async (request, response) => {
  const json = (code, value) => response.writeHead(code, {
    "Content-Type": "application/json", "Cache-Control": "no-store",
  }).end(JSON.stringify(value));
  try {
    if (request.headers.host !== new URL(origin).host ||
        (request.method === "POST" && request.headers.origin !== origin)) return json(403, { error: "Use the local probe page." });
    const file = files.get(request.url);
    if (request.method === "GET" && file) {
      return response.writeHead(200, { "Content-Type": file[1] }).end(await readFile(new URL(file[0], import.meta.url)));
    }
    if (request.method === "GET" && request.url === "/usage") return json(200, await nuance("/usage"));
    if (request.method === "POST" && request.url === "/start") {
      if (activeRun) return json(409, { error: "Finish the active run first." });
      activeRun = "starting";
      try {
        const result = await startRun(JSON.parse(await readBody(request, 4096)));
        activeRun = result.id;
        return json(200, result);
      } finally {
        if (activeRun === "starting") activeRun = null;
      }
    }
    const match = /^\/runs\/([\da-f-]+)\/(trace|audio|finish|review)$/.exec(request.url);
    const run = match && runs.get(match[1]);
    if (request.method !== "POST" || !run) return json(404, { error: "Unknown endpoint." });
    switch (match[2]) {
      case "trace": {
        const entry = JSON.parse(await readBody(request, 1024 * 1024));
        await appendFile(new URL("trace.jsonl", run.dir), JSON.stringify(entry) + "\n");
        return json(200, {});
      }
      case "audio": {
        const name = request.headers["content-type"]?.startsWith("audio/mp4") ? "received.mp4" : "received.webm";
        await writeFile(new URL(name, run.dir), await readBody(request, 64 * 1024 * 1024), { flag: "wx" });
        return json(200, { name });
      }
      case "review":
        await appendFile(new URL("review.jsonl", run.dir), JSON.stringify(JSON.parse(await readBody(request, 65536))) + "\n");
        return json(200, {});
      case "finish": {
        const after = await nuance("/usage");
        if (after.active_sessions !== 0) throw new Error("Usage still shows an active session. Retry after the call closes.");
        const sameDay = run.before.credits.renews_at === after.credits?.renews_at;
        const creditDelta = sameDay ? after.credits.used - run.before.credits.used : null;
        await writeFile(new URL("after.json", run.dir), JSON.stringify({ after, creditDelta }, null, 2));
        if (activeRun === match[1]) activeRun = null;
        return json(200, { after, creditDelta });
      }
    }
  } catch (error) {
    return json(400, { error: error.message });
  }
}).listen(8731, "127.0.0.1", () => console.log(origin));
