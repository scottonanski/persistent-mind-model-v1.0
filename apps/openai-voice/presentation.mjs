const markerLine = /^(?:COMMITMENT|CLAIM|REFLECT|CLOSURE)\b/i;

export function conversationalText(visible) {
  if (typeof visible !== "string") return "";
  return visible
    .replace(/<think\b[^>]*>[\s\S]*?<\/think\s*>/gi, "")
    .replace(/^[\s\S]*<\/think\s*>/i, "")
    .replace(/<think\b[^>]*>[\s\S]*$/i, "")
    .trim();
}

function onlyStructured(text) {
  try {
    const value = JSON.parse(text);
    if (value && typeof value === "object") return true;
  } catch { /* ordinary prose is not JSON */ }
  const lines = text.split(/\n/).map((line) => line.trim()).filter(Boolean);
  return lines.length > 0 && lines.every((line) => markerLine.test(line) || /^[\[{]/.test(line));
}

export function presentableText(visible) {
  const text = conversationalText(visible);
  if (!text || onlyStructured(text)) return "";
  return text;
}

export function classifyCliResult(parsed, presentable) {
  const status = parsed && typeof parsed === "object" ? parsed.generation_status : undefined;
  const text = typeof presentable === "string" ? presentable : "";
  const complete = status === "complete" && text.length > 0;
  return {
    outcome: complete ? "complete" : "incomplete",
    generationStatus: typeof status === "string" ? status : null,
    eventRange: parsed && typeof parsed === "object" ? parsed.event_range ?? null : null,
    presentable: complete ? text : "",
    error: parsed && typeof parsed.error === "string" ? parsed.error : null,
  };
}

export function publishable(record) {
  if (!record || record.state !== "complete" || record.result?.outcome !== "complete") return null;
  return record.result.presentable || null;
}
