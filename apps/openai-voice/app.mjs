const $ = (id) => document.getElementById(id);
let settings;
let socket;
let audioContext;
let capture;
let media;
let speaking = false;
let silenceTimer;
let provisional;
let replyNode;
let playbackEpoch = 0;
let sources = [];
let nextTime = 0;
let gain;
let diagnosticUtterance = null;
const preroll = [];
let ptt = false;
let paused = false;

function state(id, label, value) {
  const node = $(id);
  node.textContent = label;
  node.dataset.state = value;
}

function diagnostic(message) {
  const log = $("diagnostics");
  log.textContent = `${new Date().toISOString()}  ${message}\n${log.textContent}`.slice(0, 4000);
}

function notice(message = "") {
  $("notice").hidden = !message;
  $("notice").textContent = message;
}

function addMessage(speaker, text, provisionalMessage = false) {
  $("no-messages").hidden = true;
  const row = document.createElement("div");
  row.className = provisionalMessage ? "message provisional" : "message";
  const who = document.createElement("strong");
  who.textContent = speaker;
  const body = document.createElement("p");
  body.textContent = text;
  row.append(who, body);
  $("messages").append(row);
  return body;
}

async function api(path, data) {
  const response = await fetch(path, {
    method: data ? "POST" : "GET",
    headers: data ? { "Content-Type": "application/json" } : undefined,
    body: data ? JSON.stringify(data) : undefined,
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || "The voice service refused that request.");
  return body;
}

function fillModels() {
  const provider = settings.providers.find((item) => item.id === $("provider").value) ?? settings.providers[0];
  $("model").replaceChildren(...provider.models.map((model) => new Option(model, model)));
  if (!provider.models.length) $("model").append(new Option("No models configured", ""));
}

async function refresh() {
  settings = await api("/api/settings");
  $("flow").textContent = settings.disclosure;
  $("provider").replaceChildren(...settings.providers.map((item) => new Option(item.id, item.id)));
  fillModels();
  $("ledger").replaceChildren(...settings.ledgers.map((name) => new Option(name, name)));
  if (settings.ledgers.includes(settings.defaultLedger)) $("ledger").value = settings.defaultLedger;
  for (const id of ["provider", "model", "ledger", "connect"]) $(id).disabled = false;
  state("pmm-status", settings.inferenceError ? "Check models" : "Ready", settings.inferenceError ? "error" : "online");
  if (settings.inferenceError) notice(settings.inferenceError);
}

function resample(input, fromRate) {
  const toRate = 24000;
  if (fromRate === toRate) return input;
  const ratio = fromRate / toRate;
  const length = Math.floor(input.length / ratio);
  const output = new Float32Array(length);
  for (let index = 0; index < length; index += 1) {
    const position = index * ratio;
    const left = Math.floor(position);
    const fraction = position - left;
    const a = input[left] || 0;
    const b = input[left + 1] ?? a;
    output[index] = a + (b - a) * fraction;
  }
  return output;
}

function pcm16(samples) {
  const output = new Int16Array(samples.length);
  for (let index = 0; index < samples.length; index += 1) {
    const sample = Math.max(-1, Math.min(1, samples[index]));
    output[index] = sample < 0 ? sample * 0x8000 : sample * 0x7fff;
  }
  return output;
}

function sendAudio(samples) {
  if (!socket || socket.readyState !== WebSocket.OPEN || paused || $("mute").getAttribute("aria-pressed") === "true") return;
  socket.send(pcm16(samples).buffer);
}

function energy(samples) {
  let total = 0;
  for (const sample of samples) total += sample * sample;
  return Math.sqrt(total / samples.length);
}

function commitUtterance() {
  if (!socket || socket.readyState !== WebSocket.OPEN) return;
  socket.send(JSON.stringify({ type: "commit" }));
  if (provisional) provisional = null;
}

function onCapture(samples) {
  const rate = audioContext.sampleRate;
  const audio = resample(samples, rate);
  preroll.push(audio);
  let stored = preroll.reduce((sum, chunk) => sum + chunk.length, 0);
  while (stored > rate * 0.3 / (rate / 24000)) {
    stored -= preroll[0].length;
    preroll.shift();
  }
  const level = energy(samples);
  const hot = level > 0.02;
  if (ptt) {
    if (hot || $("ptt").getAttribute("aria-pressed") === "true") sendAudio(audio);
    return;
  }
  if (hot) {
    if (!speaking) {
      stopPlayback();
      socket?.send(JSON.stringify({ type: "barge" }));
      speaking = true;
      for (const chunk of preroll) sendAudio(chunk);
      state("transcription-status", "Hearing", "working");
    }
    sendAudio(audio);
    clearTimeout(silenceTimer);
    silenceTimer = setTimeout(() => {
      speaking = false;
      commitUtterance();
      state("transcription-status", "Transcribing", "working");
    }, Number($("silence").value) || 700);
  }
}

function stopPlayback() {
  playbackEpoch += 1;
  for (const source of sources) {
    try { source.stop(); } catch { /* already stopped */ }
  }
  sources = [];
  nextTime = 0;
  if (diagnosticUtterance) speechSynthesis.cancel();
  diagnosticUtterance = null;
  state("playback-status", "Stopped", "offline");
}

function playSamples(event) {
  if ($("voice-output").value !== "kokoro") return;
  const bytes = Uint8Array.from(atob(event.b64), (character) => character.charCodeAt(0));
  const floats = new Float32Array(bytes.buffer);
  const buffer = audioContext.createBuffer(event.channels || 1, floats.length, event.sampleRate);
  buffer.copyToChannel(floats, 0);
  const source = audioContext.createBufferSource();
  source.buffer = buffer;
  source.connect(gain);
  const startAt = Math.max(audioContext.currentTime, nextTime);
  source.start(startAt);
  nextTime = startAt + buffer.duration;
  sources.push(source);
  state("playback-status", "Speaking", "online");
  if (sources.length === 1) diagnostic(`first audio scheduled at ${startAt.toFixed(3)}s`);
}

function speakDiagnostic(text) {
  if ($("voice-output").value !== "diagnostic") return;
  const voices = speechSynthesis.getVoices().filter((voice) => voice.localService);
  if (!voices.length) {
    notice("No local browser voice is installed. The reply stays on screen.");
    state("playback-status", "Text only", "error");
    return;
  }
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.voice = voices[0];
  diagnosticUtterance = utterance;
  utterance.onend = () => { if (diagnosticUtterance === utterance) state("playback-status", "Silent", "offline"); };
  speechSynthesis.speak(utterance);
  notice("Diagnostic browser voice. It does not produce the audio samples an avatar would use.");
  state("playback-status", "Diagnostic", "working");
}

function handle(event) {
  const message = JSON.parse(event.data);
  if (message.type === "transcript.delta") {
    if (!provisional) provisional = addMessage("You", message.delta || "", true);
    else provisional.textContent += message.delta || "";
  }
  if (message.type === "reply") {
    provisional = null;
    replyNode = addMessage("PMM", message.text || message.generationStatus || message.state);
    state("pmm-status", message.state, message.state === "complete" ? "online" : "error");
    if (message.text && $("voice-output").value === "diagnostic") speakDiagnostic(message.text);
    if (!message.text) notice("PMM did not produce visible speech.");
  }
  if (message.type === "audio" && $("voice-output").value === "kokoro") playSamples(message);
  if (message.type === "audio-done") state("playback-status", "Silent", "offline");
  if (message.type === "playback.cancel") stopPlayback();
  if (message.type === "backpressure") {
    paused = message.paused;
    notice(paused ? "Holding the microphone so audio does not queue without bound." : "");
  }
  if (message.type === "status") {
    diagnostic(`${message.state}: ${message.message}`);
    if (message.state === "thinking" || message.state === "queued") state("pmm-status", message.state === "queued" ? "Queued" : "Thinking", "working");
    if (message.state === "uncertain" || message.state === "error" || message.state === "no-speech") {
      state("pmm-status", message.state, "error");
      notice(message.message);
    }
    if (message.state === "text-only") {
      state("playback-status", "Text only", "error");
      notice(message.message);
    }
    if (message.state === "offline") disconnect(false);
  }
}

async function connect() {
  const prepared = await api("/api/session", {
    provider: $("provider").value, model: $("model").value, ledger: $("ledger").value,
  });
  audioContext = new AudioContext();
  gain = audioContext.createGain();
  gain.connect(audioContext.destination);
  await audioContext.audioWorklet.addModule("/capture-worklet.js");
  media = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
  });
  const source = audioContext.createMediaStreamSource(media);
  capture = new AudioWorkletNode(audioContext, "capture");
  capture.port.onmessage = (event) => onCapture(event.data);
  source.connect(capture);
  socket = new WebSocket(`${location.origin.replace("http", "ws")}/api/session/${prepared.id}/audio?token=${prepared.token}`);
  socket.binaryType = "arraybuffer";
  socket.onmessage = handle;
  socket.onopen = () => {
    state("connection", "Connected", "online");
    state("transcription-status", "Live", "online");
    $("connect").textContent = "Disconnect";
    $("ptt").disabled = false;
    $("mute").disabled = false;
  };
  socket.onclose = () => disconnect(false);
}

function disconnect(send) {
  if (send && socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify({ type: "hangup" }));
  stopPlayback();
  media?.getTracks().forEach((track) => track.stop());
  socket?.close();
  socket = null;
  state("connection", "Disconnected", "offline");
  state("transcription-status", "Offline", "offline");
  $("connect").textContent = "Connect";
  $("ptt").disabled = true;
  $("mute").disabled = true;
}

$("provider").onchange = fillModels;
$("connect").onclick = () => { if (socket) disconnect(true); else connect().catch((error) => notice(error.message)); };
$("mute").onclick = () => {
  const pressed = $("mute").getAttribute("aria-pressed") === "true";
  $("mute").setAttribute("aria-pressed", String(!pressed));
  $("mute").textContent = pressed ? "Mute" : "Muted";
};
$("ptt").onpointerdown = () => { ptt = true; $("ptt").setAttribute("aria-pressed", "true"); };
$("ptt").onpointerup = () => { ptt = false; $("ptt").setAttribute("aria-pressed", "false"); commitUtterance(); };
$("transcript-toggle").onclick = () => {
  $("transcript").hidden = !$("transcript").hidden;
  $("transcript-toggle").setAttribute("aria-expanded", String(!$("transcript").hidden));
};
$("refresh").onclick = () => refresh().catch((error) => notice(error.message));
$("new-ledger").onclick = () => { $("ledger-error").textContent = ""; $("ledger-dialog").showModal(); };
$("cancel-ledger").onclick = () => $("ledger-dialog").close();
$("ledger-form").onsubmit = async (event) => {
  event.preventDefault();
  try {
    const { name } = await api("/api/ledger", { name: $("ledger-name").value });
    await refresh();
    $("ledger").value = name;
    $("ledger-dialog").close();
  } catch (error) { $("ledger-error").textContent = error.message; }
};
$("voice-output").onchange = () => {
  if ($("voice-output").value === "diagnostic") notice("Diagnostic browser voice selected. Avatar audio will not receive these samples.");
  else notice("");
};

refresh().catch((error) => notice(error.message));
