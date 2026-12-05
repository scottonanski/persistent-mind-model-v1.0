import { spawn } from "node:child_process";
import { createInterface } from "node:readline";

export function startSynthesizer({ python, worker, device = "cpu", voice = "af_heart" }) {
  const child = spawn(python, [worker], {
    env: {
      ...process.env,
      KOKORO_DEVICE: device,
      KOKORO_VOICE: voice,
      ...(device === "cpu" ? { CUDA_VISIBLE_DEVICES: "" } : {}),
    },
    stdio: ["pipe", "pipe", "pipe"],
  });
  const lines = createInterface({ input: child.stdout });
  let ready;
  let settled = false;
  const readyPromise = new Promise((resolve, reject) => { ready = { resolve, reject }; });
  const resolveReady = (message) => { if (!settled) { settled = true; ready.resolve(message); } };
  const rejectReady = (error) => { if (!settled) { settled = true; ready.reject(error); } };
  const waiters = new Map();
  lines.on("line", (line) => {
    let message;
    try { message = JSON.parse(line); }
    catch { return; }
    if (message.event === "ready") resolveReady(message);
    if (message.event === "error" && !message.id) rejectReady(new Error(message.message || "Kokoro did not start."));
    const waiter = message.id && waiters.get(message.id);
    if (waiter) waiter(message);
  });
  child.once("exit", (status) => {
    rejectReady(new Error(`Kokoro exited (${status}).`));
    for (const waiter of waiters.values()) waiter({ event: "error", message: "Kokoro exited." });
  });
  return {
    ready: readyPromise,
    speak(id, text, onEvent) {
      waiters.set(id, onEvent);
      child.stdin.write(JSON.stringify({ cmd: "speak", id, text }) + "\n");
    },
    cancel(id) {
      child.stdin.write(JSON.stringify({ cmd: "cancel", id }) + "\n");
    },
    stop() {
      child.stdin.write(JSON.stringify({ cmd: "stop" }) + "\n");
      child.kill("SIGTERM");
    },
  };
}
