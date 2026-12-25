import { start } from "./db.mjs";
try {
  await start();
} catch (e) {
  if (!process.env.GITHUB_ACTIONS) throw e;
  console.error(
    "Turso update failed. Check repository secrets, database permissions and source coverage. Verify the current snapshot before retrying.",
  );
  process.exitCode = 1;
}
