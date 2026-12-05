import assert from "node:assert/strict";
import test from "node:test";
import { responseSpeech } from "./delegation.mjs";
import { conversationalText } from "./pmm.mjs";

function toolMessage(type, fields = {}) {
  return { type: "response.event", delegation_id: "del-1", event: { type, ...fields } };
}

const request = toolMessage("response.output_item.done", { item: {
  type: "function_call", call_id: "call-1", name: "pmm_turn",
  arguments: JSON.stringify({ request: "What do you remember?" }),
} });
const roundEnded = toolMessage("response.completed");

test("one managed result is sent unchanged with its generation and delegation IDs", async () => {
  const sent = [];
  const prompts = [];
  const speech = responseSpeech({
    async generate(input) {
      prompts.push(input);
      return { output: "PMM's exact reply.", generationId: "gen-1" };
    },
    async send(command, link) { sent.push({ command, link }); },
    report: assert.fail,
  });
  speech.receive(request);
  speech.receive(request);
  assert.equal(prompts.length, 0);
  await speech.receive(roundEnded);
  await speech.receive(roundEnded);
  assert.deepEqual(prompts, [{ delegationId: "del-1", callId: "call-1", prompt: "What do you remember?" }]);
  assert.deepEqual(sent, [{
    command: { type: "response.item.create", item: {
      type: "function_call_output", call_id: "call-1", output: "PMM's exact reply.",
    } },
    link: { generationId: "gen-1", delegationId: "del-1" },
  }, {
    command: { type: "response.create" },
    link: { generationId: "gen-1", delegationId: "del-1" },
  }]);
});

test("a reply that finishes after disconnect never reaches the conversation", async () => {
  const speech = responseSpeech({
    generate: async () => ({ output: "Late reply." }),
    send: assert.fail,
    report: assert.fail,
  });
  speech.receive(request);
  const pending = speech.receive(roundEnded);
  speech.dispose();
  await pending;
});

test("Ollama reasoning markup is excluded from speech", () => {
  assert.equal(conversationalText("provider reasoning\n</think>\nThe answer."), "The answer.");
  assert.equal(conversationalText("<think>hidden</think>The answer."), "The answer.");
  assert.equal(conversationalText("<think>unfinished"), "");
  assert.equal(conversationalText("The answer."), "The answer.");
});
