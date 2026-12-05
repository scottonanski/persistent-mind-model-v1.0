import { responseSpeech } from "./delegation.mjs";
import { Turns } from "./turns.mjs";

const $ = (id) => document.getElementById(id);
const evidenceEvents = new Set([
  "session.input_transcript.done", "session.output_transcript.delta", "session.output_audio.done",
  "session.delegation.created", "info", "error", "session.closed",
]);
let call;
let settings;
let connecting = false;

async function api(path, data) {
  const response = await fetch(path, data === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

function state(id, label, value) {
  $(id).textContent = label;
  $(id).dataset.state = value;
}

function diagnostic(message) {
  const lines = $("diagnostics").textContent.split("\n").filter(Boolean);
  $("diagnostics").textContent = [...lines.slice(-17), message].join("\n");
}

function notice(message = "") {
  $("notice").hidden = !message;
  $("notice").textContent = message;
  if (message) diagnostic(message);
}

function controls() {
  const locked = Boolean(call || connecting);
  $("connect").textContent = call ? "Disconnect" : connecting ? "Connecting…" : "Connect";
  $("connect").disabled = connecting || Boolean(call?.ending) || (!call && !($("model").value && settings?.keyConfigured));
  $("mic").disabled = !call?.ready || call.ending;
  $("model").disabled = locked || !settings?.models.length;
  $("ledger").disabled = locked || !settings;
  $("new-ledger").disabled = locked;
  $("refresh").disabled = locked;
}

async function refresh(selectedLedger) {
  const model = $("model").value;
  const ledger = selectedLedger ?? $("ledger").value;
  try {
    settings = await api("/api/settings");
    const { models, ledgers } = settings;
    $("model").replaceChildren(...(models.length ? models.map((value) => new Option("Ollama · " + value, value)) : [new Option("No local model", "")]));
    $("ledger").replaceChildren(...ledgers.map((value) => new Option(value === "experimental" ? "Experimental PMM" : value, value)));
    if (models.length) $("model").value = models.includes(model) ? model : settings.defaultModel;
    $("ledger").value = ledgers.includes(ledger) ? ledger : settings.defaultLedger;
    $("session-limit").textContent = "Call limit: " + settings.seconds + " seconds. Connecting uses Nuance credits.";
    state("pmm-status", models.length ? "Ready" : "Offline", models.length ? "online" : "offline");
    notice(settings.inferenceError || (!models.length ? "Install an Ollama model to connect." : "") ||
      (!settings.keyConfigured ? "Add NUANCE_API_KEY to the local .env file to connect." : ""));
  } catch (error) {
    state("pmm-status", "Offline", "offline");
    notice(error.message);
  }
  controls();
}

function trace(session, kind, detail) {
  const entry = { kind, sequence: ++session.sequence, browserMs: performance.now(), ...detail };
  session.writes = session.writes.then(() => api(session.path + "/trace", entry)).catch((error) => {
    if (call === session && !session.traceFailed) notice("Could not save delivery evidence: " + error.message);
    session.traceFailed = true;
  });
}

function message(speaker) {
  const item = document.createElement("div");
  item.className = "message";
  const name = document.createElement("strong");
  name.textContent = speaker;
  const text = document.createElement("p");
  item.append(name, text);
  $("no-messages").hidden = true;
  $("messages").append(item);
  return text;
}

function receive(session, event) {
  if (evidenceEvents.has(event.type)) trace(session, "event.received", { event });
  if (event.type === "response.event" && ["response.completed", "response.failed"].includes(event.event?.type)) {
    trace(session, "delegation.round", { eventId: event.event_id, delegationId: event.delegation_id,
      responseId: event.event.response?.id, type: event.event.type });
  }
  if (event.type === "session.started") {
    session.ready = true;
    trace(session, "nuance.session.started", { conversationId: session.conversation.id });
    state("connection", "Connected", "online");
    state("nuance-status", "Online", "online");
    controls();
  }
  if (event.type === "session.input_transcript.delta") {
    session.partial ??= message("You");
    session.partial.textContent += event.delta ?? "";
  }
  if (event.type === "session.input_transcript.done") {
    const { turn, correction } = session.turns.accept(event);
    if (turn) {
      const text = correction ? session.userMessages.get(turn.id) : session.partial ?? message("You");
      if (text) text.textContent = event.transcript ?? event.text ?? text.textContent;
      session.userMessages.set(turn.id, text);
      if (!correction) session.partial = null;
    }
  }
  if (event.type === "session.output_transcript.delta") {
    session.avatarMessage ??= message("Mira");
    session.avatarMessage.textContent += event.delta ?? "";
  }
  if (event.type === "session.output_audio.done") session.avatarMessage = null;
  if (event.type === "error") notice(event.error?.message || event.error?.code || "Nuance reported an error.");
  if (event.type === "session.closed") {
    void finish(session, event.message || (event.reason === "expired" ? "The call reached its time limit." : ""));
    return;
  }
  if (!$("transcript").hidden) $("messages").scrollTop = $("messages").scrollHeight;
  if (!session.ending) session.speech.receive(event)?.catch((error) => {
    if (call === session && !session.ending) notice(error.message);
  });
}

function attach(session, name, track) {
  const element = $(name);
  if (session[name] === track) return;
  session[name]?.detach(element);
  session[name] = track;
  track?.attach(element);
  if (name === "audio") {
    element.muted = $("sound").getAttribute("aria-pressed") === "true";
    element.volume = Number($("volume").value);
    if (track) element.play().catch((error) => {
      if (error.name === "NotAllowedError" && call === session) {
        soundButton(true);
        notice("Click Enable sound to play Mira’s voice.");
      }
    });
  }
}

function change(session, event) {
  const { conversation } = session;
  if (event.type === "tracks-changed") {
    attach(session, "video", conversation.avatar.videoTrack);
    attach(session, "audio", conversation.avatar.audioTrack);
  }
  if (event.type === "avatar-ready" || event.type === "avatar-presented") $("placeholder").hidden = true;
  if (event.type === "session-ended") void finish(session, event.message || "");
  if (event.type === "state-changed" && conversation.state === "queued") {
    state("connection", "Waiting for Nuance", "working");
  }
  if (event.type === "state-changed" && ["failed", "disconnected"].includes(conversation.state)) {
    void finish(session, conversation.state === "failed" ? "The Nuance connection failed." : "");
  }
}

async function finish(session, message = "") {
  if (session.ending) return;
  session.ending = true;
  session.speech.dispose();
  controls();
  trace(session, "disconnect.requested", {});
  try { await session.conversation.disconnect(); }
  catch (error) { message ||= error.message; }
  attach(session, "video", null);
  attach(session, "audio", null);
  await session.writes;
  try { await api(session.path + "/close", {}); }
  catch (error) { message ||= error.message; }
  if (call !== session) return;
  call = null;
  $("placeholder").hidden = false;
  $("mic").setAttribute("aria-pressed", "false");
  $("mic").textContent = "Mute mic";
  state("connection", "Disconnected", "offline");
  state("nuance-status", "Offline", "offline");
  state("pmm-status", "Ready", "online");
  if (message) notice(message);
  controls();
}

async function connect() {
  connecting = true;
  controls();
  notice();
  state("connection", "Connecting", "working");
  state("nuance-status", "Connecting", "working");
  let prepared;
  try {
    const { createNuanceConversation } = await import("@nuancelabs/js-sdk");
    prepared = await api("/api/session", { model: $("model").value, ledger: $("ledger").value });
    const { id, token, seconds } = prepared;
    const conversation = createNuanceConversation({
      token: async () => token, maxSessionSeconds: seconds, mediaDevices: { cameraEnabled: false },
    });
    const session = {
      conversation, path: "/api/session/" + id, writes: Promise.resolve(), sequence: 0,
      turns: new Turns(), userMessages: new Map(), inferences: 0,
    };
    session.speech = responseSpeech({
      async generate(request) {
        session.inferences++;
        state("pmm-status", "Thinking", "working");
        try {
          const answer = await api(session.path + "/turn", request);
          if (call === session && !session.ending) state("pmm-status", "Ready", "online");
          diagnostic("PMM generated a reply.");
          return answer;
        } finally {
          session.inferences--;
          if (call === session && !session.ending && session.inferences) state("pmm-status", "Thinking", "working");
        }
      },
      async send(command, link) {
        if (session.ending) return;
        command.event_id = crypto.randomUUID();
        trace(session, "command.requested", { command, ...link });
        await conversation.sendInterfaceEvent(command);
        trace(session, "command.sent", { eventId: command.event_id, ...link });
      },
      report(message) {
        if (call === session && !session.ending) {
          if (!session.inferences) state("pmm-status", "Turn unavailable", "error");
          notice(message);
        }
      },
    });
    call = session;
    $("messages").replaceChildren();
    $("no-messages").hidden = false;
    conversation.onInterfaceEvent((event) => { if (call === session) receive(session, event); });
    conversation.onChange((event) => { if (call === session && !session.ending) change(session, event); });
    await conversation.connect();
  } catch (error) {
    if (call) await finish(call, error.message);
    else {
      if (prepared) await api("/api/session/" + prepared.id + "/close", {}).catch(() => {});
      state("connection", "Disconnected", "offline");
      state("nuance-status", "Offline", "offline");
      notice(error.message);
    }
  } finally {
    connecting = false;
    controls();
  }
}

$("connect").onclick = () => call ? finish(call) : connect();
$("refresh").onclick = () => refresh();
$("mic").onclick = async () => {
  const session = call;
  const user = session?.conversation.user;
  if (!user || session.ending) return;
  const muted = !user.isMuted;
  $("mic").disabled = true;
  try {
    if (muted) await user.muteAudio();
    else await user.unmuteAudio();
    if (call !== session || session.ending) return;
    $("mic").setAttribute("aria-pressed", String(muted));
    $("mic").textContent = muted ? "Unmute mic" : "Mute mic";
    trace(session, "microphone.changed", { muted });
  } catch (error) { notice(error.message); }
  finally { controls(); }
};

function soundButton(blocked) {
  $("sound").dataset.blocked = String(blocked);
  $("sound").setAttribute("aria-pressed", String($("audio").muted));
  $("sound").textContent = blocked ? "Enable sound" : $("audio").muted ? "Unmute sound" : "Mute sound";
}

$("sound").onclick = async () => {
  $("audio").muted = $("sound").dataset.blocked === "true" ? false : !$("audio").muted;
  soundButton(false);
  if (call?.audio && !$("audio").muted) {
    try { await $("audio").play(); notice(); }
    catch { soundButton(true); }
  }
  if (call) trace(call, "playback.mute.changed", { muted: $("audio").muted });
};
$("volume").oninput = () => { $("audio").volume = Number($("volume").value); };
const stage = $("stage");
const fullscreenButton = $("fullscreen");
function fullscreenLabel() {
  const expanded = document.fullscreenElement === stage || stage.classList.contains("expanded");
  fullscreenButton.setAttribute("aria-label", expanded ? "Exit fullscreen" : "Enter fullscreen");
}
$("fullscreen").onclick = async () => {
  if (document.fullscreenElement === stage) {
    await document.exitFullscreen();
  } else if (!stage.classList.contains("expanded")) {
    try { await stage.requestFullscreen(); }
    catch { stage.classList.add("expanded"); }
  } else {
    stage.classList.remove("expanded");
  }
  fullscreenLabel();
};
document.addEventListener("fullscreenchange", fullscreenLabel);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && stage.classList.contains("expanded")) {
    stage.classList.remove("expanded");
    fullscreenLabel();
  }
});
$("transcript-toggle").onclick = () => {
  $("transcript").hidden = !$("transcript").hidden;
  $("transcript-toggle").setAttribute("aria-expanded", String(!$("transcript").hidden));
  $("messages").scrollTop = $("messages").scrollHeight;
};
$("new-ledger").onclick = () => {
  $("ledger-form").reset();
  $("ledger-error").textContent = "";
  $("ledger-dialog").showModal();
};
$("cancel-ledger").onclick = () => $("ledger-dialog").close();
$("ledger-form").onsubmit = async (event) => {
  event.preventDefault();
  try {
    const { name } = await api("/api/ledger", { name: $("ledger-name").value });
    $("ledger-dialog").close();
    await refresh(name);
  } catch (error) { $("ledger-error").textContent = error.message; }
};
window.addEventListener("pagehide", () => {
  if (call) {
    navigator.sendBeacon(call.path + "/close", new Blob(["{}"], { type: "application/json" }));
    void call.conversation.disconnect().catch(() => {});
  }
});
void refresh();
