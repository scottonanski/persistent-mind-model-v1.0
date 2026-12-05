import assert from "node:assert/strict";
import { test } from "node:test";
import { Turns } from "./turns.mjs";

test("duplicate finals and replacement chains preserve dispatch state", () => {
  const turns = new Turns();
  const original = turns.accept({ event_id: "first" }).turn;
  original.dispatched = true;
  const newer = turns.accept({ event_id: "second" }).turn;
  assert.deepEqual(turns.accept({ event_id: "first" }), { duplicate: true });
  assert.deepEqual(turns.accept({ event_id: "edit", replaces_event_id: "first" }), {
    correction: true, turn: original,
  });
  const final = turns.accept({ event_id: "edit-again", replaces_event_id: "edit" }).turn;
  assert.equal(final, original);
  assert.equal(final.dispatched, true);
  assert.equal(final.final.event_id, "edit-again");
  assert.equal(turns.latest, newer);
  assert.deepEqual(turns.accept({ event_id: "unknown-edit", replaces_event_id: "missing" }), { unresolved: true });
});
