import { randomBytes, randomUUID } from "node:crypto";
import { createServer } from "node:http";
import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { runTurn } from "./dispatch.mjs";
import { claimInstance, holdServerLock, releaseInstance } from "./instance.mjs";
import { hashText, openJournal } from "./journal.mjs";
import { ensureDirectory, ledgerFile, ledgerTail, validName } from "./ledger.mjs";
import { limits, pcmBytes } from "./limits.mjs";
import { configuredModels, installedOllamaModels, resolveSelection } from "./providers.mjs";
import { startSynthesizer } from "./synthesis.mjs";
import { openTranscription } from "./transcription.mjs";
import { interpretClientMessage } from "./transcripts.mjs";
import { acceptKey, decodeFrames, encodeFrame, originAllowed, sameToken } from "./ws.mjs";

const root = fileURLToPath(new URL("./", import.meta.url));
const assets = new Map([
  ["/", ["index.html", "text/html"]],
  ["/app.css", ["app.css", "text/css"]],
  ["/app.mjs", ["app.mjs", "text/javascript"]],
  ["/capture-worklet.js", ["capture-worklet.js", "text/javascript"]],
]);

export async function createVoiceServer(options = {}) {
  const port = Number(options.port ?? process.env.PMM_OPENAI_VOICE_PORT ?? limits.port);
  const data = options.dataDir ?? fileURLToPath(new URL("./data/", import.meta.url));
  const ledgersDir = join(data, "ledgers");
  const journal = openJournal(join(data, "operations"));
  const python = options.python ?? process.env.PMM_VOICE_PYTHON ?? "python3";
  const kokoroPython = options.kokoroPython ?? process.env.PMM_KOKORO_PYTHON;
  const boundHost = () => {
    const address = server.address();
    return `127.0.0.1:${address?.port ?? port}`;
  };
  const sessions = new Map();
  let synthesizer = null;
  let synthesizerUsers = 0;
  await ensureDirectory(data);
  await ensureDirectory(ledgersDir);
  await ensureDirectory(join(ledgersDir, "experimental"));
  const identity = options.claim === false ? null : claimInstance(join(data, "instance.json"));
  const serverLock = options.lock === false ? null : await holdServerLock(join(data, "server.lock"));
  journal.reconcile((ledger) => {
    try { return ledgerTail(python, join(ledgersDir, ledger, "ledger.sqlite3")); }
    catch { return null; }
  });

  function send(socket, payload) {
    if (!socket || socket.destroyed) return;
    socket.write(encodeFrame(1, JSON.stringify(payload)));
  }

  async function borrowSynthesizer() {
    if (!kokoroPython) throw new Error("Kokoro is not configured.");
    if (!synthesizer) {
      synthesizer = startSynthesizer({
        python: kokoroPython,
        worker: join(root, "kokoro_worker.py"),
        device: process.env.PMM_KOKORO_DEVICE || "cpu",
        voice: process.env.PMM_KOKORO_VOICE || "af_heart",
      });
    }
    synthesizerUsers += 1;
    try { await synthesizer.ready; }
    catch (error) {
      synthesizerUsers -= 1;
      if (synthesizerUsers <= 0) {
        synthesizer.stop();
        synthesizer = null;
        synthesizerUsers = 0;
      }
      throw error;
    }
    return synthesizer;
  }

  function releaseSynthesizer() {
    synthesizerUsers = Math.max(0, synthesizerUsers - 1);
    if (synthesizerUsers === 0 && synthesizer) {
      synthesizer.stop();
      synthesizer = null;
    }
  }

  async function speak(session, text) {
    const epoch = session.playbackEpoch;
    let engine;
    try {
      if (!session.engineHeld) {
        engine = await borrowSynthesizer();
        session.engineHeld = true;
      } else engine = synthesizer;
    }
    catch (error) {
      send(session.socket, { type: "status", state: "text-only", message: error.message });
      return;
    }
    const id = randomUUID();
    session.speechId = id;
    engine.speak(id, text, (event) => {
      if (session.playbackEpoch !== epoch || session.closed) return;
      if (event.event === "chunk") send(session.socket, { type: "audio", epoch, ...event });
      if (event.event === "done") send(session.socket, { type: "audio-done", epoch, id });
      if (event.event === "error") send(session.socket, { type: "status", state: "text-only", message: event.message });
    });
  }

  async function dispatch(session, utterance) {
    if (session.closed) return;
    if (session.inflight) {
      session.queued = utterance;
      send(session.socket, { type: "status", state: "queued", message: "The previous turn is still running." });
      return;
    }
    session.inflight = utterance;
    send(session.socket, { type: "status", state: "thinking", message: "PMM is writing the reply." });
    try {
      const db = await ledgerFile(ledgersDir, session.ledger);
      const outcome = await runTurn({
        journal, ledger: session.ledger, provider: session.provider, model: session.model,
        transcript: utterance.transcript, itemId: utterance.itemId, epoch: session.epoch,
        command: python, db, tail: ledgerTail(python, db),
      });
      if (session.socket && !session.socket.destroyed) {
        send(session.socket, {
          type: "reply", id: outcome.id, state: outcome.state,
          generationStatus: outcome.result?.generationStatus ?? null,
          text: outcome.publishable || "",
          eventRange: outcome.result?.eventRange ?? null,
        });
      }
      if (outcome.publishable && !session.closed) await speak(session, outcome.publishable);
      else if (!session.closed) {
        send(session.socket, { type: "status", state: "no-speech", message: "PMM did not produce a visible reply to speak." });
      }
    } catch (error) {
      send(session.socket, { type: "status", state: "uncertain", message: error.message });
    } finally {
      session.inflight = null;
      const queued = session.queued;
      session.queued = null;
      if (queued && !session.closed) await dispatch(session, queued);
    }
  }

  function hangup(session) {
    if (session.closed) return;
    session.closed = true;
    session.playbackEpoch += 1;
    if (session.queued) {
      const dropped = session.queued;
      session.queued = null;
      const record = journal.reserve({
        ledger: session.ledger, provider: session.provider, model: session.model,
        transcriptHash: hashText(dropped.transcript), itemId: dropped.itemId,
        epoch: session.epoch, tailAtReserve: null,
      });
      journal.markCancelled(record.id, "Queued utterance was discarded on disconnect before PMM dispatch.");
    }
    session.transcription?.close();
    if (session.speechId && synthesizer) synthesizer.cancel(session.speechId);
    clearTimeout(session.idle);
    clearTimeout(session.limit);
    if (session.engineHeld) releaseSynthesizer();
    send(session.socket, { type: "status", state: "offline", message: "The transcription session is closed." });
    session.socket?.destroy();
  }

  function touch(session) {
    clearTimeout(session.idle);
    session.idle = setTimeout(() => hangup(session), limits.idleMs);
  }

  async function settings() {
    let ollama = [];
    let inferenceError = null;
    try { ollama = await installedOllamaModels(); }
    catch (error) { inferenceError = error.message; }
    return {
      providers: [
        { id: "ollama", models: ollama },
        { id: "openai", models: configuredModels(process.env.PMM_OPENAI_VOICE_MODELS) },
        { id: "opencode-go", models: configuredModels(process.env.PMM_OPENCODE_MODELS) },
      ],
      ledgers: (await readdir(ledgersDir, { withFileTypes: true }))
        .filter((entry) => entry.isDirectory() && validName.test(entry.name)).map((entry) => entry.name).sort(),
      defaultLedger: "experimental",
      keyConfigured: Boolean(process.env.OPENAI_API_KEY),
      synthesizer: kokoroPython ? "kokoro" : "unconfigured",
      device: process.env.PMM_KOKORO_DEVICE || "cpu",
      inferenceError,
      disclosure: "Microphone audio is sent to OpenAI for transcription. The selected PMM provider writes the reply. A local Kokoro process turns that reply into audio samples. Browser speech synthesis is an explicit diagnostic fallback and does not feed the sample stream.",
    };
  }

  async function openSession(body) {
    if (!process.env.OPENAI_API_KEY && !options.allowMissingKey) {
      const error = new Error("Add OPENAI_API_KEY to the server environment and restart.");
      error.status = 503;
      throw error;
    }
    let provider;
    let model;
    try { ({ provider, model } = resolveSelection(body.provider, body.model)); }
    catch (error) { error.status = 400; throw error; }
    const ledger = body.ledger;
    await ledgerFile(ledgersDir, ledger);
    if (journal.blocksLedger(ledger)) {
      const error = new Error("This ledger has an unresolved voice operation.");
      error.status = 409;
      throw error;
    }
    const session = {
      id: randomUUID(),
      token: randomBytes(32).toString("hex"),
      provider, model, ledger,
      epoch: randomUUID(),
      playbackEpoch: 1,
      capture: Buffer.alloc(0),
      upstream: 0,
      queued: null,
      inflight: null,
      closed: false,
      socket: null,
      transcription: null,
      speechId: null,
    };
    session.limit = setTimeout(() => hangup(session), limits.sessionMs);
    session.idle = setTimeout(() => hangup(session), limits.idleMs);
    sessions.set(session.id, session);
    return { id: session.id, token: session.token };
  }

  const server = createServer(async (request, response) => {
    const reply = (status, body) => {
      response.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" }).end(JSON.stringify(body));
    };
    try {
      const expectedHost = boundHost();
      if (!originAllowed(request.headers.host, request.method === "GET" ? `http://${expectedHost}` : request.headers.origin, expectedHost)) {
        throw Object.assign(new Error("Open the app using its local address."), { status: 403 });
      }
      const asset = assets.get(request.url);
      if (request.method === "GET" && asset) {
        const body = await readFile(new URL(asset[0], import.meta.url));
        response.writeHead(200, { "Content-Type": `${asset[1]}; charset=utf-8`, "Cache-Control": "no-store" }).end(body);
        return;
      }
      if (request.method === "GET" && request.url === "/api/settings") return reply(200, await settings());
      if (request.method === "POST") {
        const chunks = [];
        let bytes = 0;
        for await (const chunk of request) {
          bytes += chunk.length;
          if (bytes > 131072) throw Object.assign(new Error("Request is too large."), { status: 413 });
          chunks.push(chunk);
        }
        const body = JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
        if (request.url === "/api/ledger") {
          if (typeof body.name !== "string" || !validName.test(body.name)) {
            throw Object.assign(new Error("Use 1–40 lowercase letters, digits, or hyphens."), { status: 400 });
          }
          await ensureDirectory(join(ledgersDir, body.name));
          return reply(200, { name: body.name });
        }
        if (request.url === "/api/session") return reply(200, await openSession(body));
        const closing = /^\/api\/session\/([0-9a-f-]+)\/close$/.exec(request.url);
        const session = closing && sessions.get(closing[1]);
        if (session && sameToken(body.token, session.token)) {
          hangup(session);
          return reply(200, {});
        }
      }
      return reply(404, { error: "Endpoint or session unavailable." });
    } catch (error) {
      reply(error.status || 500, { error: error.status ? error.message : "The local service could not complete that request." });
    }
  });

  server.on("upgrade", (request, socket) => {
    const expectedHost = boundHost();
    const url = new URL(request.url, `http://${expectedHost}`);
    const match = /^\/api\/session\/([0-9a-f-]+)\/audio$/.exec(url.pathname);
    const session = match && sessions.get(match[1]);
    if (!originAllowed(request.headers.host, request.headers.origin, expectedHost)
      || !session || session.closed || !sameToken(url.searchParams.get("token"), session.token)) {
      socket.write("HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n");
      socket.destroy();
      return;
    }
    const key = request.headers["sec-websocket-key"];
    if (!key) { socket.destroy(); return; }
    socket.write([
      "HTTP/1.1 101 Switching Protocols",
      "Upgrade: websocket",
      "Connection: Upgrade",
      `Sec-WebSocket-Accept: ${acceptKey(key)}`,
      "\r\n",
    ].join("\r\n"));
    session.socket = socket;
    const transcription = options.openTranscription ?? openTranscription;
    session.transcription = transcription({
      url: options.transcriptionUrl ?? "wss://api.openai.com/v1/realtime?intent=transcription",
      apiKey: process.env.OPENAI_API_KEY || "",
      onDelta: (delta) => send(socket, { type: "transcript.delta", delta }),
      onFinal: (item) => dispatch(session, item),
      onFailure: (error) => send(socket, { type: "status", state: "error", message: error.message }),
    });
    let buffer = Buffer.alloc(0);
    socket.on("data", (chunk) => {
      buffer = Buffer.concat([buffer, chunk]);
      let decoded;
      try { decoded = decodeFrames(buffer); }
      catch { socket.end(); return; }
      buffer = Buffer.from(decoded.rest);
      for (const frame of decoded.frames) {
        if (frame.opcode === 0x8) { hangup(session); return; }
        if (frame.opcode === 0x9) { socket.write(encodeFrame(0xA, frame.payload)); continue; }
        if (frame.opcode !== 0x1 && frame.opcode !== 0x2) continue;
        const message = interpretClientMessage(frame.opcode === 0x2 ? frame.payload : frame.payload.toString("utf8"));
        if (message.type === "rejected") {
          send(socket, { type: "status", state: "error", message: message.reason });
          continue;
        }
        touch(session);
        if (message.type === "audio") handleAudio(session, message.pcm);
        if (message.type === "commit") {
          if (session.capture.length) session.transcription?.commit();
          session.capture = Buffer.alloc(0);
          session.upstream = 0;
        }
        if (message.type === "barge") {
          session.playbackEpoch += 1;
          if (session.speechId && synthesizer) synthesizer.cancel(session.speechId);
          send(socket, { type: "playback.cancel", epoch: session.playbackEpoch });
        }
        if (message.type === "hangup") hangup(session);
      }
    });
    socket.on("close", () => { if (!session.closed) hangup(session); });
    socket.on("error", () => { if (!session.closed) hangup(session); });
  });

  function handleAudio(session, pcm) {
    const next = session.capture.length + pcm.length;
    if (next > pcmBytes(limits.captureMs)) {
      send(session.socket, { type: "status", state: "limit", message: "The utterance reached the 30 second capture limit." });
      return;
    }
    if (session.upstream > pcmBytes(limits.upstreamMs)) {
      send(session.socket, { type: "backpressure", paused: true });
      return;
    }
    session.capture = Buffer.concat([session.capture, pcm]);
    session.upstream += pcm.length;
    session.transcription?.append(pcm.toString("base64"));
  }

  return {
    server, journal, sessions, identity, serverLock,
    listen() {
      return new Promise((resolve) => server.listen(port, "127.0.0.1", () => resolve(server.address())));
    },
    async close() {
      for (const session of sessions.values()) hangup(session);
      if (serverLock) serverLock.kill("SIGKILL");
      if (identity) releaseInstance(join(data, "instance.json"), identity);
      if (server.closeAllConnections) server.closeAllConnections();
      await new Promise((resolve) => server.close(resolve));
    },
  };
}

const invoked = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (invoked) {
  const voice = await createVoiceServer();
  const address = await voice.listen();
  console.log(`PMM voice: http://127.0.0.1:${address.port}`);
}
