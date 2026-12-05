const tool = "pmm_turn";

export const responsesDelegation = {
  type: "responses",
  responses: {
    instructions: "Call pmm_turn once for every substantive user turn, including follow-ups. Pass the user's current request in their own words, without expanding it or merging previous turns. Wait for the result. Speak that result faithfully, with no independent answer. If it reports failure, explain briefly that PMM could not respond. Do not retry the tool yourself.",
    tools: [{
      type: "function", name: tool, description: "Get PMM's response to this spoken turn.",
      parameters: {
        type: "object", properties: { request: { type: "string" } },
        required: ["request"], additionalProperties: false,
      },
    }],
  },
};

// The interface uses this event adapter without depending on the tool protocol.
export function responseSpeech({ generate, send, report }) {
  const requests = new Map();
  const seenCalls = new Set();
  const dispatched = new Set();
  let disposed = false;
  return {
    dispose() { disposed = true; requests.clear(); },
    receive(message) {
      const id = message.delegation_id;
      const event = message.event;
      if (message.type !== "response.event" || !id || !event) return;
      const item = event.item;
      if (event.type === "response.failed") {
        requests.delete(id);
        dispatched.add(id);
        report("Nuance could not complete the handoff.");
        return;
      }
      if (event.type === "response.output_item.done" && item?.type === "function_call" &&
          item.name === tool && item.call_id && !seenCalls.has(item.call_id)) {
        seenCalls.add(item.call_id);
        let prompt;
        try { prompt = JSON.parse(item.arguments).request; } catch { /* Returned as a tool error. */ }
        const calls = requests.get(id) ?? [];
        calls.push({ callId: item.call_id, prompt });
        requests.set(id, calls);
      }
      if (event.type !== "response.completed" || !requests.has(id)) return;
      const calls = requests.get(id);
      requests.delete(id);
      const repeat = dispatched.has(id);
      dispatched.add(id);
      return complete(id, calls, repeat);
    },
  };

  async function complete(id, calls, repeat) {
    let result;
    const first = calls[0];
    if (repeat) {
      result = { output: "PMM already processed this handoff." };
    } else if (typeof first.prompt !== "string" || !first.prompt.trim()) {
      result = { output: "PMM could not read the request." };
      report(result.output);
    } else {
      try { result = await generate({ delegationId: id, ...first }); }
      catch (error) {
        report(error.message);
        result = { output: "PMM could not respond to this turn." };
      }
    }
    if (disposed) return;
    for (const call of calls) {
      await send({
        type: "response.item.create",
        item: { type: "function_call_output", call_id: call.callId,
          output: call === first ? result.output : "PMM already processed this handoff." },
      }, { delegationId: id, generationId: result.generationId });
    }
    if (!disposed) await send({ type: "response.create" }, { delegationId: id, generationId: result.generationId });
  }
}
