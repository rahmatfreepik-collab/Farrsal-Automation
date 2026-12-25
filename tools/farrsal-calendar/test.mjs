import { createClient } from "@libsql/client";
import { readDB, month, change, reaction, expense } from "./core.mjs";
import { write } from "./db.mjs";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
const s = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "calendar-"));
const db = createClient({ url: "file:" + path.join(tmp, "db") });
try {
  assert.equal(await write(db, s), "verified");
  assert.equal(await write(db, s), "unchanged");
  const x = structuredClone(s);
  x.prices.oil["2020-01-03"] = null;
  await assert.rejects(write(db, x));
  assert.deepEqual((await readDB(db)).data, s);
  const y = structuredClone(s);
  y.events.CPI.pop();
  await assert.rejects(write(db, y));
  const older = structuredClone(s);
  older.asof = "2016-01-01";
  await assert.rejects(write(db, older));
  const missing = structuredClone(s);
  delete missing.refs[Object.keys(s.refs)[0]];
  await assert.rejects(write(db, missing), /CPI period/);
  assert.deepEqual((await readDB(db)).data, s);
  const z = structuredClone(s);
  z.indonesia[Object.keys(z.indonesia)[0]] += 0.001;
  await write(db, z);
  await db.execute("UPDATE farrsal_calendar_v1 SET payload='{}' WHERE slot=1");
  assert.equal((await readDB(db)).slot, 2);
  assert.equal(month("2025-12-10", 2), "2026-02-01");
  assert.equal(change({ a: -1, b: 2 }, "a", "b"), null);
  assert.equal(reaction(s.prices.oil, "2020-04-20"), null);
  assert.equal(reaction(s.prices.oil, "2019-01-05"), null);
  assert.equal(expense(0, 100), null);
  assert.equal(expense(20, 25)[0], 25);
  const cpi = { "2025-11-01": 100, "2026-11-01": 103.7 };
  assert.equal(change(cpi, "2025-10-01", "2026-10-01"), null);
  assert.equal(+change(cpi, "2025-11-01", "2026-11-01").toFixed(1), 3.7);
  console.log(
    "PASS libSQL, rollback, fallback, periods, prices, missing CPI, expenses",
  );
} finally {
  db.close();
  fs.rmSync(tmp, { recursive: true, force: true });
}
const mem = createClient({ url: "file::memory:" });
try {
  // Result key deliberately comes first to reproduce order changes on merge.
  const before = { results: {}, ...structuredClone(s) };
  before.results = {
    FOMC: { [s.events.FOMC.at(-1)]: { v: 4, high: 4.25, step: 25 } },
  };
  await write(mem, before);
  const partial = structuredClone(s);
  delete partial.results;
  assert.equal(await write(mem, partial), "unchanged");
  assert.deepEqual((await readDB(mem)).data.results, before.results);
  console.log("PASS retain previously verified outcomes");
} finally {
  mem.close();
}
