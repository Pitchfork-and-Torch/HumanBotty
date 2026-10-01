const assert = require("node:assert/strict");
const { describe, it } = require("node:test");
const marks = require("../public/js/safety-marks.js");

function memoryStorage(seed) {
  const mem = Object.assign({}, seed || {});
  return {
    getItem(key) {
      return Object.prototype.hasOwnProperty.call(mem, key) ? mem[key] : null;
    },
    setItem(key, value) {
      mem[key] = String(value);
    },
    dump() {
      return mem;
    },
  };
}

describe("safety marks", () => {
  it("drops unknown ids and duplicates, and keeps checklist order", () => {
    assert.deepEqual(marks.normalize(["indicator", "nope", "estop", "estop", "caps"]), [
      "estop",
      "caps",
      "indicator",
    ]);
    assert.deepEqual(marks.normalize("{"), []);
    assert.deepEqual(marks.normalize({ estop: true }), []);
    assert.deepEqual(marks.normalize(""), []);
  });

  it("toggles a known id and ignores anything else", () => {
    assert.deepEqual(marks.toggle(["estop"], "grounds"), ["estop", "grounds"]);
    assert.deepEqual(marks.toggle(["estop", "grounds"], "estop"), ["grounds"]);
    assert.deepEqual(marks.toggle(["estop"], "weapon"), ["estop"]);
    assert.deepEqual(marks.toggle("not-json", "estop"), ["estop"]);
  });

  it("never says a mark certifies the build", () => {
    const text = marks.label(["estop"]);
    assert.match(text, /^1 of 7 marked on this device\./);
    assert.match(text, /does not certify the build/);
    assert.equal(marks.label([]).startsWith("0 of 7"), true);
    assert.equal(marks.label(marks.IDS).startsWith("7 of 7"), true);
  });

  it("round-trips storage and treats corrupt storage as empty", () => {
    const storage = memoryStorage();
    marks.save(storage, ["indicator", "estop", "estop", "nope"]);
    assert.deepEqual(marks.load(storage), ["estop", "indicator"]);
    assert.deepEqual(marks.load(memoryStorage({ [marks.KEY]: "{" })), []);
    const broken = {
      getItem() {
        throw new Error("denied");
      },
      setItem() {
        throw new Error("quota");
      },
    };
    assert.deepEqual(marks.load(broken), []);
    marks.save(broken, ["estop"]);
  });
});
