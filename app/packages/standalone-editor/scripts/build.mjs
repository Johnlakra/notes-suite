// Builds the three distributions in parallel. Pass names to build only some:
//   node scripts/build.mjs lib standalone webview
import { spawn } from "node:child_process";
import { rm } from "node:fs/promises";

const all = ["lib", "standalone", "webview"];
const targets = process.argv.slice(2).length ? process.argv.slice(2) : all;

const results = await Promise.all(
  targets.map(async (target) => {
    if (!all.includes(target)) throw new Error(`Unknown target: ${target}`);
    await rm(`dist/${target}`, { recursive: true, force: true });
    return new Promise((resolve) =>
      spawn("npx", ["vite", "build", "--logLevel", "warn"], {
        stdio: "inherit",
        env: { ...process.env, TARGET: target }
      }).on("exit", (code) => {
        console.log(`${target}: ${code === 0 ? "built" : "FAILED"}`);
        resolve(code);
      })
    );
  })
);
process.exit(results.some(Boolean) ? 1 : 0);
