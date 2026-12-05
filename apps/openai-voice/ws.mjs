import { createHash, randomBytes, timingSafeEqual } from "node:crypto";

const guid = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";

export function acceptKey(key) {
  return createHash("sha1").update(key + guid).digest("base64");
}

export function sameToken(left, right) {
  if (typeof left !== "string" || typeof right !== "string") return false;
  const a = Buffer.from(left);
  const b = Buffer.from(right);
  return a.length === b.length && timingSafeEqual(a, b);
}

function frameHeader(opcode, length, masked) {
  const maskBit = masked ? 0x80 : 0;
  if (length < 126) return Buffer.from([0x80 | opcode, maskBit | length]);
  if (length < 65536) return Buffer.from([0x80 | opcode, maskBit | 126, length >> 8, length & 0xff]);
  throw new Error("Voice frame is too large.");
}

export function encodeFrame(opcode, payload) {
  const data = Buffer.isBuffer(payload) ? payload : Buffer.from(payload);
  return Buffer.concat([frameHeader(opcode, data.length, false), data]);
}

export function encodeClientFrame(opcode, payload) {
  const data = Buffer.isBuffer(payload) ? payload : Buffer.from(payload);
  const mask = randomBytes(4);
  const masked = Buffer.alloc(data.length);
  for (let index = 0; index < data.length; index += 1) masked[index] = data[index] ^ mask[index & 3];
  return Buffer.concat([frameHeader(opcode, data.length, true), mask, masked]);
}

export function decodeFrames(buffer) {
  const frames = [];
  let offset = 0;
  while (offset + 2 <= buffer.length) {
    const first = buffer[offset];
    const second = buffer[offset + 1];
    const opcode = first & 0x0f;
    const masked = (second & 0x80) !== 0;
    let length = second & 0x7f;
    let start = offset + 2;
    if (length === 126) {
      if (buffer.length < start + 2) break;
      length = buffer.readUInt16BE(start);
      start += 2;
    } else if (length === 127) {
      throw new Error("Voice frame is too large.");
    }
    const maskLength = masked ? 4 : 0;
    if (buffer.length < start + maskLength + length) break;
    let payload = buffer.subarray(start + maskLength, start + maskLength + length);
    if (masked) {
      const mask = buffer.subarray(start, start + 4);
      payload = Buffer.from(payload);
      for (let i = 0; i < payload.length; i += 1) payload[i] ^= mask[i & 3];
    }
    if (opcode === 0x1 || opcode === 0x2 || opcode === 0x8 || opcode === 0x9 || opcode === 0xa) {
      frames.push({ opcode, payload });
    }
    offset = start + maskLength + length;
    if ((first & 0x80) === 0) throw new Error("Fragmented voice frames are not accepted.");
  }
  return { frames, rest: buffer.subarray(offset) };
}

export function originAllowed(host, origin, expectedHost) {
  return host === expectedHost && origin === `http://${expectedHost}`;
}
