export const sessionUpdate = {
  type: "session.update",
  session: {
    type: "transcription",
    audio: {
      input: {
        format: { type: "audio/pcm", rate: 24000 },
        transcription: { model: "gpt-live-transcribe" },
        turn_detection: null,
      },
    },
  },
};

export function configMatches(message) {
  if (!message || message.type === "error") return false;
  if (message.type !== "session.updated") return null;
  const input = message.session?.audio?.input;
  return message.session?.type === "transcription"
    && input?.format?.type === "audio/pcm"
    && input.format.rate === 24000
    && input.transcription?.model === "gpt-live-transcribe"
    && input.turn_detection === null;
}

export function createTranscriptQueue() {
  const commits = [];
  const done = new Map();
  const emitted = new Set();
  let sequence = 0;
  return {
    noteCommit(itemId) {
      if (typeof itemId !== "string" || !itemId) return [];
      if (!commits.some((item) => item.itemId === itemId)) commits.push({ itemId, order: sequence += 1 });
      return this.flush();
    },
    noteCompleted(itemId, transcript) {
      if (typeof itemId !== "string" || !itemId || emitted.has(itemId) || done.has(itemId)) return this.flush();
      done.set(itemId, typeof transcript === "string" ? transcript : "");
      return this.flush();
    },
    fail(itemId) {
      done.set(itemId, "");
      return this.flush();
    },
    flush() {
      const ready = [];
      for (const item of commits) {
        if (emitted.has(item.itemId)) continue;
        if (!done.has(item.itemId)) break;
        emitted.add(item.itemId);
        const transcript = done.get(item.itemId).trim();
        if (transcript) ready.push({ itemId: item.itemId, transcript });
      }
      return ready;
    },
    reset() {
      commits.length = 0;
      done.clear();
      emitted.clear();
    },
  };
}

export function interpretClientMessage(message) {
  if (Buffer.isBuffer(message)) return message.length ? { type: "audio", pcm: message } : { type: "ignore" };
  let parsed;
  try { parsed = JSON.parse(message); }
  catch { return { type: "rejected", reason: "Expected a voice-session message." }; }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return { type: "rejected", reason: "Expected a voice-session message." };
  }
  if (parsed.type === "commit") return { type: "commit" };
  if (parsed.type === "barge") return { type: "barge" };
  if (parsed.type === "hangup") return { type: "hangup" };
  if (parsed.type === "ptt" && (parsed.state === "start" || parsed.state === "end")) {
    return { type: "ptt", state: parsed.state };
  }
  return { type: "rejected", reason: "Browser text is not transcription evidence." };
}
