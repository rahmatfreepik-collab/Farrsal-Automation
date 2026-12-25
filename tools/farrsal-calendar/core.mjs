export const TABLE = "farrsal_calendar_v1";
export const ddl =
  "CREATE TABLE IF NOT EXISTS farrsal_calendar_v1 (slot INTEGER PRIMARY KEY CHECK(slot IN(1,2)), asof TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL, updated TEXT NOT NULL)";
const day = (d) =>
  !/^\d{4}-\d{2}-\d{2}$/.test(d) ? NaN : Date.parse(d + "T00:00:00Z");
export function ensure(ok, msg) {
  if (!ok) throw Error(msg);
}
export function valid(s) {
  ensure(
    s?.schema === 1 &&
      Number.isFinite(day(s.asof)) &&
      day(s.asof) < Date.now() + 86400000,
    "Invalid vintage",
  );
  for (const k of [
    "CPI",
    "NFP",
    "PPI",
    "ECI",
    "JOLTS",
    "PROD",
    "IMPORT",
    "ECB",
    "FOMC",
    "Trade",
    "GDP",
    "PCE",
    "Retail",
    "EIA",
  ]) {
    const a = s.events[k];
    ensure(
      Array.isArray(a) &&
        a.length >= 18 &&
        a.every(
          (d, i) =>
            Number.isFinite(day(d)) && d <= s.asof && (!i || d > a[i - 1]),
        ),
      "Invalid " + k,
    );
  }
  ensure(
    Object.entries(s.refs).every(
      ([k, v]) => Number.isFinite(day(k)) && Number.isFinite(day(v)),
    ),
    "Invalid period",
  );
  ensure(Object.keys(s.events).length === 14, "Unexpected category");
  ensure(
    Array.isArray(s.upcoming) &&
      s.upcoming.every(
        ([d, k, t]) =>
          s.events[k] &&
          Number.isFinite(day(d)) &&
          Number.isFinite(Date.parse(t)),
      ),
    "Invalid schedule",
  );
  for (const [g, keys] of Object.entries({
    prices: ["oil", "brent", "ng", "yield", "EURIDR", "EURUSD"],
    monthly: ["CPI", "core", "energy", "food", "fuel"],
    weekly: ["gas", "stocks"],
  })) {
    for (const k of new Set([...keys, ...Object.keys(s[g])])) {
      const a = Object.entries(s[g][k]);
      ensure(
        a.length > 90 &&
          a.every(
            ([d, n]) =>
              Number.isFinite(day(d)) &&
              Number.isFinite(n) &&
              d <= s.asof &&
              (g !== "monthly" || n > 0),
          ),
        "Invalid " + k,
      );
    }
  }
  ensure(
    Object.keys(s.indonesia).every((y) => /^\d{4}$/.test(y)) &&
      Object.values(s.indonesia).length >= 8 &&
      Object.values(s.indonesia).every(Number.isFinite),
    "Incomplete Indonesia",
  );
  return s;
}
export async function readDB(db) {
  for (const slot of [1, 2]) {
    const { rows } = await db.execute({
      sql: "SELECT payload FROM farrsal_calendar_v1 WHERE slot=?",
      args: [slot],
    });
    if (rows.length)
      try {
        return { data: valid(JSON.parse(rows[0].payload)), slot };
      } catch {}
  }
  throw Error("No valid snapshot");
}
export function month(d, n) {
  return new Date(Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1 + n, 1))
    .toISOString()
    .slice(0, 10);
}
export function change(x, a, b, bp = false) {
  if (!Number.isFinite(x[a]) || !Number.isFinite(x[b])) return null;
  return bp
    ? (x[b] - x[a]) * 100
    : x[a] > 0 && x[b] > 0
      ? (x[b] / x[a] - 1) * 100
      : null;
}
const memo = new WeakMap();
export function reaction(xs, t, h = 0, bp = false) {
  if (!memo.has(xs)) memo.set(xs, Object.keys(xs).sort());
  const ds = memo.get(xs),
    i = ds.indexOf(t);
  if (
    i <= 0 ||
    !ds[i + h] ||
    day(t) - day(ds[i - 1]) > 4 * 86400000 ||
    day(ds[i + h]) - day(t) > (h * 2 + 3) * 86400000
  )
    return null;
  return change(xs, ds[i - 1], ds[i + h], bp);
}
export function expense(oldCost, newCost) {
  if (
    !Number.isFinite(oldCost) ||
    !Number.isFinite(newCost) ||
    oldCost <= 0 ||
    newCost < 0
  )
    return null;
  return [(newCost / oldCost - 1) * 100, newCost - oldCost];
}
