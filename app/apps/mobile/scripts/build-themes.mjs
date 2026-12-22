// Copies the bundled themes from the web app and updates app/common/themes.ts.
// Run: npm run themes
import { cp, readFile, readdir, rm, writeFile } from "node:fs/promises";

const from = "../web/public/themes";
const to = "app/assets/themes";
await rm(to, { recursive: true, force: true });
await cp(from, to, { recursive: true, filter: (f) => f === from || f.endsWith(".json") });
const ids = (await readdir(to)).map((f) => f.replace(".json", "")).filter((id) => id !== "index").sort();
const list = ids.map((id) => `  "${id}": () => require("../assets/themes/${id}.json")`).join(",\n");
const file = "app/common/themes.ts";
const source = await readFile(file, "utf8");
await writeFile(file, source.replace(/(loaders[^{]*\{\n)[\s\S]*?(\n\};)/, (_, a, b) => a + list + b));
console.log(`Bundled ${ids.length} themes`);
