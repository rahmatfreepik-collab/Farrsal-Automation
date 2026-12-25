import { createClient } from "@libsql/client";
import { readDB } from "./core.mjs";
import fs from "node:fs";
const db = createClient({
  url: process.env.TURSO_DATABASE_URL,
  authToken: process.env.TURSO_AUTH_TOKEN,
});
try {
  const { data, slot } = await readDB(db);
  if (slot !== 1) throw Error("Check damaged primary before updating");
  fs.mkdirSync(process.env.CAL_CACHE, { recursive: true });
  fs.writeFileSync(
    process.env.CAL_CACHE + "/previous.json",
    JSON.stringify(data),
    { mode: 0o600 },
  );
  console.log("Validated previous calendar", data.asof);
} finally {
  db.close();
}
