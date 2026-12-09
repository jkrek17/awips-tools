/* node marine_wind/high_seas_page/tests/test_sentences.js
   The Sentences tab rebuilds the draft from where each sentence is placed. Placing every
   sentence where the draft put it must give the draft's own text back (live 06Z 1 Dec drafts,
   rings trimmed); the rules for a hand placement are checked on small cases. */
"use strict";
const fs = require("fs"), path = require("path"), assert = require("assert");
const X = require(path.join(__dirname, "..", "sentences.js"));
const fx = (f) => JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures", f), "utf8"));
const paras = (t) => t.split("\n\n").sort();
let n = 0;
function ok(name, fn) { fn(); n++; console.log("ok", name); }

for (const f of ["pac-2026120106.json", "atl-2026120106.json"]) {
  ok(f + ": fill as the draft gives the draft back", () => {
    const d = fx(f), p = X.draftPlacement(d);
    assert.strictEqual(Object.keys(p).length, d.areas.length);
    assert.strictEqual(X.build(d, p), d.text);
  });
}
ok("pac-ecmwf: same paragraphs (only the order of two gale paragraphs may differ)", () => {
  const d = fx("pac-ecmwf-2026120106.json");
  assert.deepStrictEqual(paras(X.build(d, X.draftPlacement(d))), paras(d.text));
});
ok("nothing placed: valid times, no warnings, fog and spray kept", () => {
  const d = fx("pac-2026120106.json"), t = X.build(d, {});
  assert.ok(t.startsWith("SYNOPSIS VALID"));
  assert.ok(t.includes(".WARNINGS.\n\nNONE.\n\n.SYNOPSIS AND FORECAST."), t);
  assert.ok(/DENSE FOG/.test(t) && /FREEZING SPRAY/.test(t));
  assert.ok(!/ KT\. SEAS/.test(t));
});
ok("storm sentence under a low: storm warning, motion, gale tier becomes ELSEWHERE", () => {
  const d = fx("pac-2026120106.json");
  const k = d.lows.findIndex((l) => l.hour === 0 && l.mb === 956);
  const t = X.build(d, { 0: k, 1: k });
  assert.ok(t.includes("...STORM WARNING...\n.LOW 56N178E 956 MB MOVING NE 55 KT. FROM 51N TO 55N"));
  assert.ok(/ELSEWHERE\s+FROM\s+40N\s+TO\s+56N/.test(t));
});
ok("a gale moved to another low takes the gale to that low's paragraph", () => {
  const d = fx("pac-2026120106.json");
  const k = d.lows.findIndex((l) => l.hour === 0 && l.mb === 979);   // 56N158W
  const t = X.build(d, { 1: k });
  assert.ok(/\.\.\.GALE WARNING\.\.\.\n\.COMPLEX LOW WITH MAIN CENTER 56N158W 979 MB MOVING N 20 KT\.\s+FROM\s+40N\s+TO\s+56N BETWEEN 170W AND 172E WINDS 25 TO 40 KT\./.test(t), t);
});
ok("on its own: its own paragraph with the time head", () => {
  const d = fx("pac-2026120106.json");
  const i = d.areas.findIndex((a) => a.hour === 24 && a.wind[1] === 55);
  const t = X.build(d, { [i]: "alone" });
  assert.ok(t.replace(/(\S) *\n(?!\.|\n)/g, "$1 ").includes("...STORM WARNING...\n.24 HOUR FORECAST FROM 40N TO 47N BETWEEN 170W AND 180W WINDS"), t);   // lines unwrapped
});
ok("lines wrap at 64", () => {
  const d = fx("atl-2026120106.json"), t = X.build(d, X.draftPlacement(d));
  assert.ok(t.split("\n").every((l) => l.length <= 64));
  assert.strictEqual(X.wrap("A ".repeat(40)).split("\n")[0].length, 63);   // 32 "A" fit in 64
});
ok("lonTxt", () => {
  assert.strictEqual(X.lonTxt(179.8), "180W");
  assert.strictEqual(X.lonTxt(-60), "60W");
  assert.strictEqual(X.lonTxt(173), "173E");
});
console.log(n + " passed");
