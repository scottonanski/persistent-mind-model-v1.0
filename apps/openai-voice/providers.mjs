const providers = new Set(["openai", "opencode-go", "ollama", "dummy"]);

export function resolveSelection(provider, model) {
  if (typeof provider !== "string" || !providers.has(provider)) {
    throw new Error("Choose a supported provider.");
  }
  if (typeof model !== "string" || !model.trim()) throw new Error("Choose a model.");
  const trimmed = model.trim();
  const split = trimmed.indexOf(":");
  if (split > 0) {
    const prefix = trimmed.slice(0, split).toLowerCase();
    if (providers.has(prefix)) {
      if (prefix !== provider) {
        throw new Error(`Model prefix ${prefix} conflicts with provider ${provider}.`);
      }
      const rest = trimmed.slice(split + 1).trim();
      if (!rest) throw new Error("Choose a model.");
      return { provider, model: rest };
    }
  }
  return { provider, model: trimmed };
}

export function cliInvocation({ command, db, provider, model }) {
  const resolved = resolveSelection(provider, model);
  return {
    command,
    args: ["-m", "pmm.runtime.oneshot_cli", "--db", db, "--provider", resolved.provider, "--model", resolved.model],
    resolved,
  };
}

export async function installedOllamaModels(baseUrl = process.env.OLLAMA_BASE_URL || "http://127.0.0.1:11434") {
  const endpoint = new URL(baseUrl);
  if (!["localhost", "127.0.0.1", "[::1]"].includes(endpoint.hostname)) {
    throw new Error("Set OLLAMA_BASE_URL to a local Ollama instance.");
  }
  const root = baseUrl.replace(/\/$/, "");
  const response = await fetch(root + "/api/tags", { signal: AbortSignal.timeout(2500), redirect: "error" });
  if (!response.ok) throw new Error("Ollama did not return its installed models.");
  const { models } = await response.json();
  return models.filter(({ name, remote_host, remote_model }) =>
    name && !remote_host && !remote_model && !/[:\-]cloud$/i.test(name)).map(({ name }) => name);
}

export function configuredModels(value) {
  if (typeof value !== "string" || !value.trim()) return [];
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}
