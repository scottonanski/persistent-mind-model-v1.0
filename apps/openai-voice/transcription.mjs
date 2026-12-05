import { randomBytes } from "node:crypto";
import { request as httpsRequest } from "node:https";
import { request as httpRequest } from "node:http";
import { acceptKey, decodeFrames, encodeClientFrame } from "./ws.mjs";
import { configMatches, createTranscriptQueue, sessionUpdate } from "./transcripts.mjs";

export function connectClientSocket(url, headers) {
  const parsed = new URL(url);
  const key = randomBytes(16).toString("base64");
  const transport = parsed.protocol === "wss:" ? httpsRequest : httpRequest;
  return new Promise((resolve, reject) => {
    const req = transport({
      protocol: parsed.protocol === "wss:" ? "https:" : "http:",
      hostname: parsed.hostname,
      port: parsed.port || (parsed.protocol === "wss:" ? 443 : 80),
      path: `${parsed.pathname}${parsed.search}`,
      headers: {
        Connection: "Upgrade",
        Upgrade: "websocket",
        "Sec-WebSocket-Version": "13",
        "Sec-WebSocket-Key": key,
        ...headers,
      },
      timeout: 15000,
    });
    req.once("upgrade", (response, socket) => {
      if (response.headers["sec-websocket-accept"] !== acceptKey(key)) {
        socket.destroy();
        reject(new Error("OpenAI did not accept the transcription socket."));
        return;
      }
      resolve(socket);
    });
    req.once("response", (response) => {
      reject(new Error(`OpenAI transcription refused the connection (${response.statusCode}).`));
      response.resume();
    });
    req.setTimeout(5000, () => {
      req.destroy();
      reject(new Error("Timed out opening the transcription socket."));
    });
    req.once("error", reject);
    req.end();
  });
}

export function openTranscription({ url, apiKey, connect = connectClientSocket, onDelta, onFinal, onFailure }) {
  const queue = createTranscriptQueue();
  let socket = null;
  let configured = false;
  let commitWaiting = false;
  const pending = [];
  let failed = false;
  const fail = (error) => {
    if (failed) return;
    failed = true;
    onFailure(error);
  };
  const send = (value) => socket.write(encodeClientFrame(1, JSON.stringify(value)));
  const ready = connect(url, { Authorization: `Bearer ${apiKey}` }).then((connected) => {
    socket = connected;
    send(sessionUpdate);
    let buffer = Buffer.alloc(0);
    socket.on("data", (chunk) => {
      buffer = Buffer.concat([buffer, chunk]);
      let decoded;
      try { decoded = decodeFrames(buffer); }
      catch (error) { fail(error); socket.end(); return; }
      buffer = Buffer.from(decoded.rest);
      for (const frame of decoded.frames) {
        if (frame.opcode === 0x9) socket.write(encodeClientFrame(0xA, frame.payload));
        if (frame.opcode === 0x8) socket.end();
        if (frame.opcode !== 0x1) continue;
        let message;
        try { message = JSON.parse(frame.payload.toString("utf8")); }
        catch { continue; }
        const match = configMatches(message);
        if (match === false) fail(new Error("OpenAI transcription configuration was not accepted."));
        if (match === true) {
          configured = true;
          for (const audio of pending.splice(0)) send({ type: "input_audio_buffer.append", audio });
          if (commitWaiting) send({ type: "input_audio_buffer.commit" });
          commitWaiting = false;
        }
        if (message.type === "conversation.item.input_audio_transcription.delta") onDelta?.(message.delta || "");
        if (message.type === "input_audio_buffer.committed") {
          for (const item of queue.noteCommit(message.item_id)) onFinal(item);
        }
        if (message.type === "conversation.item.input_audio_transcription.completed") {
          for (const item of queue.noteCompleted(message.item_id, message.transcript)) onFinal(item);
        }
        if (message.type === "conversation.item.input_audio_transcription.failed") {
          queue.fail(message.item_id);
          fail(new Error("OpenAI could not transcribe that utterance."));
        }
      }
    });
    socket.once("close", () => {
      if (!configured) fail(new Error("OpenAI transcription closed before its configuration was confirmed."));
    });
    socket.once("error", fail);
  }).catch(fail);
  return {
    ready,
    append(audio) {
      if (!configured || !socket) pending.push(audio);
      else send({ type: "input_audio_buffer.append", audio });
    },
    commit() {
      if (socket && configured) send({ type: "input_audio_buffer.commit" });
      else commitWaiting = true;
    },
    close() {
      configured = true;
      socket?.end();
    },
    get configured() { return configured; },
  };
}
