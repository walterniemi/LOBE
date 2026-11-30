import test from "node:test";
import assert from "node:assert/strict";
import { LEVELS, MODULES, validateSessionRequest } from "../shared/contracts.mjs";
import { createMockLobeService } from "../app/services/mock-lobe.mjs";

test("learning areas are unique and contain Play and My Journey", () => {
  assert.equal(new Set(MODULES.map(x => x.id)).size, MODULES.length);
  assert.ok(MODULES.some(x => x.id === "play"));
  assert.ok(MODULES.some(x => x.id === "journey"));
});
test("each supported level accepts either assistance setting", () => {
  for (const { id } of LEVELS) for (const assistance of [true, false]) {
    assert.deepEqual(validateSessionRequest({ level: id, assistance }), { level: id, assistance });
  }
});
test("invalid input cannot create a preview", async () => {
  const service = createMockLobeService();
  for (const invalid of [null, {}, { level: "unknown", assistance: true }, { level: "novice", assistance: "true" }]) {
    await assert.rejects(service.createSession(invalid), TypeError);
  }
});
test("mock service is explicitly not an active or scored game", async () => {
  const result = await createMockLobeService().createSession({ level: "learner", assistance: false });
  assert.deepEqual(result, { kind: "preview", status: "not_started", settings: { level: "learner", assistance: false } });
});
