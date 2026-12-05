export const limits = {
  port: 8734,
  idleMs: 10 * 60 * 1000,
  sessionMs: 60 * 60 * 1000,
  captureMs: 30 * 1000,
  upstreamMs: 2 * 1000,
  sampleRate: 24000,
  bytesPerSample: 2,
  queueCapacity: 1,
  synthesisSlots: 1,
};

export function pcmBytes(ms) {
  return limits.sampleRate * limits.bytesPerSample * ms / 1000;
}
