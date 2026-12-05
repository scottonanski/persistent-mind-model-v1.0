import { Turns } from "./turns.mjs";

const ANSWER = "The blue envelope contains seven brass keys.";
const $ = (id) => document.getElementById(id);
const status = (message) => { $("status").textContent = message; };
let run;

async function api(path, data) {
  const headers = data instanceof Blob ? { "Content-Type": data.type } : { "Content-Type": "application/json" };
  const body = data instanceof Blob ? data : JSON.stringify(data);
  const response = await fetch(path, data === undefined ? {} : { method: "POST", headers, body });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

const endpoint = (name) => `/runs/${run.id}/${name}`;
function trace(direction, payload) {
  const entry = { seq: ++run.sequence, monotonicMs: performance.now(), direction, payload };
  const url = endpoint("trace");
  run.writes = run.writes.then(() => api(url, entry)).catch((error) => {
    run.traceFailed = true;
    status("Trace write failed: " + error.message);
  });
}

async function send(event) {
  event.event_id = crypto.randomUUID();
  trace("out", event);
  await run.conversation.sendInterfaceEvent(event);
}

function connectTrack(track, channel, merge) {
  if (!track) return;
  run.context.createMediaStreamSource(new MediaStream([track])).connect(merge, 0, channel);
}

function captureTracks() {
  const { avatar, user } = run.conversation;
  avatar.videoTrack?.attach($("mira-video"));
  avatar.audioTrack?.attach($("mira-audio"));
  const remote = avatar.audioTrack?.mediaStreamTrack;
  const mic = user.audioTrack?.mediaStreamTrack;
  if (!remote || !mic || run.recorder) return;
  const merge = run.context.createChannelMerger(2);
  const output = run.context.createMediaStreamDestination();
  output.channelCount = 2;
  connectTrack(mic, 0, merge);
  connectTrack(remote, 1, merge);
  merge.connect(output);
  run.recorder = new MediaRecorder(output.stream);
  const chunks = [];
  run.recording = new Promise((resolve, reject) => {
    run.recorder.ondataavailable = (event) => chunks.push(event.data);
    run.recorder.onstop = () => resolve(new Blob(chunks, { type: run.recorder.mimeType }));
    run.recorder.onerror = (event) => reject(event.error);
  });
  run.recording.catch(() => {});
  run.recorder.start();
  trace("local", { type: "recording.started", channels: ["tester", "mira"] });
  maybeReady();
}

function maybeReady() {
  if (!run.recorder || !run.ready) return;
  status("Recording. Speak the trial request.");
}

async function dispatch(turn, event) {
  turn.dispatched = true;
  trace("local", { type: "answer.dispatched", turn: turn.id, latestFinal: turn.final.event_id });
  await send(event);
}

async function correlate() {
  if (run.pending.size !== 1) return;
  const [id, handoff] = run.pending.entries().next().value;
  const candidates = [...new Set(run.turns.events.values())].filter((turn) =>
    !turn.dispatched && Number.isFinite(turn.final.end_ms) && turn.final.end_ms <= handoff.offset_ms);
  if (candidates.length !== 1) return;
  run.pending.delete(id);
  await dispatch(candidates[0], { type: "session.commentary.append", delegation_id: id, content: ANSWER });
}

async function receive(event) {
  switch (event.type) {
    case "session.started":
      if (run.route === "A") await send({ type: "session.floor.hold", ends_on_speech: false });
      else { run.ready = true; maybeReady(); }
      break;
    case "session.quiet.started":
      if (run.route === "A" && !run.ready) { run.ready = true; maybeReady(); }
      break;
    case "session.input_transcript.done": {
      const result = run.turns.accept(event);
      if (result.unresolved) trace("local", { type: "transcript.unresolved", id: event.event_id });
      if (!result.turn) break;
      const { turn } = result;
      $("events").textContent += `\n[${turn.id}] ${event.transcript ?? event.text ?? ""}`;
      if (run.route === "A" && run.ready && !turn.dispatched) {
        await dispatch(turn, { type: "response.create", response: { instructions: "Say this faithfully: " + ANSWER } });
      }
      if (run.route === "B") await correlate();
      break;
    }
    case "session.delegation.created":
      if (run.route === "B" && event.delegation.target === "client" && !run.delegations.has(event.delegation.id)) {
        const id = event.delegation.id;
        run.delegations.add(id);
        run.pending.set(id, event);
        await correlate();
      }
      break;
    case "response.event":
      if (run.route === "C") await toolRound(event);
      break;
    case "session.output_transcript.delta":
      $("events").textContent += event.delta;
      break;
    case "session.output_audio.done":
      $("events").textContent += `\n[${event.reason}]\n`;
      if (run.route === "A" && run.released) {
        run.released = false;
        await send({ type: "session.floor.hold", ends_on_speech: false });
      }
      break;
  }
}

function showError(error) {
  status(error.message);
  if (run?.id) trace("local", { type: "probe.error", message: error.message });
}

async function toolRound({ delegation_id: id, event }) {
  const item = event.item;
  if (event.type === "response.output_item.done" && item?.type === "function_call") {
    if (item.name !== "fixed_answer" || run.calls.has(item.call_id)) return;
    let args;
    try { args = JSON.parse(item.arguments); } catch { return; }
    if (typeof args?.request !== "string" || !args.request.trim()) return;
    run.calls.add(item.call_id);
    const pending = run.toolRounds.get(id) ?? [];
    pending.push(item.call_id);
    run.toolRounds.set(id, pending);
  }
  if (event.type === "response.completed" && run.toolRounds.has(id)) {
    const calls = run.toolRounds.get(id);
    run.toolRounds.delete(id);
    for (const call_id of calls) {
      await send({ type: "response.item.create", item: { type: "function_call_output", call_id, output: ANSWER } });
    }
    await send({ type: "response.create" });
  }
  if (event.type === "response.failed") run.toolRounds.delete(id);
}

$("usage").onclick = async () => {
  try { $("allowance").textContent = JSON.stringify(await api("/usage"), null, 2); }
  catch (error) { status(error.message); }
};

$("setup").onsubmit = async (event) => {
  event.preventDefault();
  $("start").disabled = true;
  $("review").hidden = true;
  $("events").textContent = "";
  const context = new AudioContext();
  try {
    await context.resume();
    const { createNuanceConversation } = await import("@nuancelabs/js-sdk");
    const route = $("route").value;
    const seconds = $("seconds").valueAsNumber;
    const { id, token } = await api("/start", {
      route, seconds, secondsPerCredit: $("rate").valueAsNumber,
      rateSource: $("source").value, miraVerified: $("mira").checked,
    });
    run = {
      id, route, context, turns: new Turns(), pending: new Map(), delegations: new Set(),
      calls: new Set(), toolRounds: new Map(), sequence: 0, writes: Promise.resolve(), events: Promise.resolve(),
    };
    run.conversation = createNuanceConversation({ token: async () => token, maxSessionSeconds: seconds, mediaDevices: { cameraEnabled: false } });
    run.conversation.onInterfaceEvent((incoming) => {
      trace("in", incoming);
      run.events = run.events.then(() => receive(incoming)).catch(showError);
    });
    run.conversation.onChange((change) => {
      if (change.type === "tracks-changed") {
        try { captureTracks(); } catch (error) { showError(error); }
      }
      if (change.type === "session-ended") status("Session ended. Close and collect evidence.");
    });
    $("end").disabled = false;
    $("release").disabled = route !== "A";
    status("Connecting. Wait for the recording and floor controls.");
    await run.conversation.connect();
  } catch (error) {
    showError(error);
    if ($("end").disabled) {
      await context.close();
      $("start").disabled = false;
    }
  }
};

$("release").onclick = async () => {
  try {
    run.released = true;
    await send({ type: "session.floor.release" });
  } catch (error) { showError(error); }
};

$("end").onclick = async () => {
  $("end").disabled = true;
  try {
    if (!run.closed) {
      if (run.recorder?.state === "recording") run.recorder.stop();
      trace("out", { type: "sdk.disconnect" });
      await run.conversation.disconnect();
      run.closed = true;
      $("release").disabled = true;
    }
    await run.events;
    if (run.recording && !run.audioAttempted) {
      run.audioAttempted = true;
      try {
        const blob = await run.recording;
        if (!blob.size) throw new Error("Recording is empty.");
        const { name } = await api(endpoint("audio"), blob);
        run.hasAudio = true;
        const audioUrl = URL.createObjectURL(blob);
        $("recording").src = audioUrl;
        $("download").href = audioUrl;
        $("download").download = name;
      } catch (error) { showError(error); }
    }
    for (const [id] of run.pending) trace("local", { type: "delegation.unresolved", id });
    await run.writes;
    const result = await api(endpoint("finish"), {});
    await run.context.close();
    $("allowance").textContent = JSON.stringify(result, null, 2);
    $("review").hidden = false;
    status(`Run ${run.id}. Credits used: ${result.creditDelta ?? "unknown"}. ${run.hasAudio && !run.traceFailed ? "Review the recording." : "Evidence incomplete."}`);
  } catch (error) {
    showError(error);
    $("end").disabled = false;
  }
};

$("annotation").onsubmit = async (event) => {
  event.preventDefault();
  const number = (id) => Number.isFinite($(id).valueAsNumber) ? $(id).valueAsNumber : null;
  const userEnd = number("userEnd");
  const firstSpeech = number("firstSpeech");
  const substantive = number("substantive");
  const milliseconds = (start) => start === null ? null : Math.round((start - userEnd) * 1000);
  try {
    await api(endpoint("review"), {
      type: "turn", turn: $("turn").value, userEnd, firstSpeech, substantive,
      firstSpeechMs: milliseconds(firstSpeech), firstSubstantiveMs: milliseconds(substantive),
      filler: $("filler").value, fillerOnset: number("fillerOnset"),
      heard: $("heard").value, completion: $("completion").value,
    });
    event.target.reset();
    status("Turn review saved.");
  } catch (error) { showError(error); }
};

$("decision").onsubmit = async (event) => {
  event.preventDefault();
  const outcome = $("outcome").value;
  if (outcome !== "inconclusive" && (!run.hasAudio || run.traceFailed)) {
    status("Incomplete audio or trace evidence requires an inconclusive result.");
    return;
  }
  try {
    await api(endpoint("review"), { type: "decision", outcome, evidence: $("evidence").value });
    $("review").hidden = true;
    const next = { A: "B", B: "C" }[run.route];
    if (outcome === "fail" && next) {
      const option = [...$("route").options].find((item) => item.value === next);
      option.disabled = false;
      $("route").value = next;
      $("start").disabled = false;
      status("Control failure recorded. Next route: " + next);
    } else {
      status("Gate outcome recorded: " + outcome);
    }
  } catch (error) { showError(error); }
};
