import { createClient } from "@libsql/client";
import { createHash } from "node:crypto";
import { isDeepStrictEqual } from "node:util";
import fs from "node:fs";
import { valid, ddl, ensure, readDB } from "./core.mjs";
export async function write(db, s) {
  valid(s);
  await db.execute(ddl);
  const old = (
    await db.execute("SELECT * FROM farrsal_calendar_v1 WHERE slot=1")
  ).rows[0];
  let prev;
  if (old) {
    ensure(old.asof <= s.asof, "Older import");
    prev = valid(JSON.parse(old.payload));
    for (const [k, a] of Object.entries(prev.events))
      ensure(
        a.every((t) => s.events[k].includes(t)),
        "Missing archive " + k,
      );
    for (const group of ["prices", "monthly", "weekly"])
      for (const [k, a] of Object.entries(prev[group])) {
        ensure(s[group][k], "Missing series " + k);
        const next = s[group][k];
        ensure(
          Object.keys(a).every((d) => Number.isFinite(next[d])),
          "Missing observations " + k,
        );
      }
    ensure(
      Object.keys(prev.indonesia).every((y) => Number.isFinite(s.indonesia[y])),
      "Shorter Indonesia series",
    );
    for (const [date, period] of Object.entries(prev.refs)) {
      ensure(s.refs[date] === period, "CPI period lost or changed " + date);
    }
    // Preserve previously verified results through source outages and beyond the rolling window.
    if (prev.results) {
      const merged = structuredClone(prev.results);
      for (const [key, entries] of Object.entries(s.results || {})) {
        if (!Object.hasOwn(s.events, key)) continue;
        merged[key] = { ...merged[key], ...entries };
      }
      s = { ...s, results: merged };
    }
  }
  const body = JSON.stringify(s),
    hash = createHash("sha256").update(body).digest("hex");
  if (old) {
    // JSON property order can differ when retained results are merged.
    const oldHash = createHash("sha256").update(old.payload).digest("hex");
    if (old.digest === oldHash && (old.digest === hash || isDeepStrictEqual(prev, s))) {
      return "unchanged";
    }
  }
  // Transactional compare-and-swap. A competing newer import cannot be overwritten.
  const resultSet = await db.batch(
    [
      {
        sql: "INSERT OR REPLACE INTO farrsal_calendar_v1 SELECT 2,asof,payload,digest,updated FROM farrsal_calendar_v1 WHERE slot=1 AND digest=?",
        args: [old?.digest ?? ""],
      },
      {
        sql: "INSERT OR REPLACE INTO farrsal_calendar_v1 SELECT 1,?,?,?,? WHERE COALESCE((SELECT digest FROM farrsal_calendar_v1 WHERE slot=1),?)=?",
        args: [
          s.asof,
          body,
          hash,
          new Date().toISOString(),
          " ",
          old?.digest ?? " ",
        ],
      },
    ],
    "write",
  );
  ensure(
    resultSet[1].rowsAffected === 1,
    "Concurrent import. Reload before retry.",
  );
  const result = await readDB(db);
  ensure(
    result.slot === 1 &&
      result.data.asof === s.asof &&
      createHash("sha256").update(JSON.stringify(result.data)).digest("hex") ===
        hash,
    "Readback failed",
  );
  return "verified";
}
export async function start() {
  const url = process.env.TURSO_DATABASE_URL,
    authToken = process.env.TURSO_AUTH_TOKEN;
  ensure(
    url && authToken && /^(libsql|https):\/\//.test(url),
    "Set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN in GitHub Actions secrets",
  );
  const db = createClient({ url, authToken });
  try {
    ensure(process.argv[2], "Missing snapshot path");
    const s = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
    console.log("Farrsal calendar", s.asof, await write(db, s));
  } finally {
    db.close();
  }
}
