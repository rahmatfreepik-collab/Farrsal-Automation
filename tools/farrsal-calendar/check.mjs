import { readFileSync, appendFileSync } from "node:fs";
import { valid, ensure } from "./core.mjs";
const s = valid(JSON.parse(readFileSync(process.argv[2], "utf8")));
const count = Object.values(s.events).flat().length;
ensure(
  s.upcoming.some((row) => Date.parse(row[2]) > Date.now()),
  "No future dates available",
);
const msg =
  "Verified " +
  count +
  " releases in " +
  Object.keys(s.events).length +
  " categories. Data as of " +
  s.asof +
  " ET.";
console.log(msg);
if (process.env.GITHUB_STEP_SUMMARY)
  appendFileSync(process.env.GITHUB_STEP_SUMMARY, msg + "\n");
const health = Object.entries(s.health);
const issues = health.filter(([, x]) => !x.ok).map(([key]) => key);
for (const [k, entries] of Object.entries(s.results || {})) {
  for (const [d, r] of Object.entries(entries)) {
    ensure(
      s.events[k]?.includes(d) && d <= s.asof,
      "Result date outside history",
    );
    ensure(
      /^https:\/\/(?:www2?\.(?:bea|bls|federalreserve|census)\.gov|www\.ecb\.europa\.eu)\/[a-zA-Z0-9_./~%-]+$/.test(
        r.url,
      ),
      "Invalid result source",
    );
    ensure(Number.isFinite(r.v) || r.flag === "tiny", "Invalid value");
    if (k === "FOMC")
      ensure(
        r.high - r.v === 0.25 &&
          Number.isInteger(r.step) &&
          Math.abs(r.step) <= 300,
        "Policy rate",
      );
  }
}
const next = new Set(s.upcoming.map((r) => r[1]));
console.log(
  "Upcoming categories",
  next.size,
  "degraded",
  issues,
  "pending results",
  s.unverified || [],
);
if (process.env.GITHUB_STEP_SUMMARY) {
  const rows = health.map(
    ([k, v]) =>
      "|" +
      [
        k,
        v.ok ? "OK" : "previous / unavailable",
        v.success || "—",
        v.latest || "—",
      ].join("|") +
      "|",
  );
  appendFileSync(
    process.env.GITHUB_STEP_SUMMARY,
    "\n|Series|Status|Last successful check (UTC)|Last observation or horizon|\n|---|---|---|---|\n" +
      rows.join("\n") +
      "\n\nPending verification " +
      JSON.stringify(s.unverified || []) +
      "\n",
  );
}
if (process.argv.includes("--strict")) {
  ensure(
    next.size === 14 && !issues.length,
    "Incomplete schedule or source coverage",
  );
  ensure(!s.unverified?.length, "Pending source verification");
}
