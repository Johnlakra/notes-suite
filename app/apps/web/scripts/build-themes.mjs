// Copies the design system's themes to public/themes, with the list the theme
// picker reads. Run: npm run themes
import { mkdir, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";

const { ThemeDark, ThemeLight, getPreviewColors, validateTheme } = createRequire(import.meta.url)("@notesnook/theme");
const from = new URL("../../../packages/design-system/themes/", import.meta.url);
const to = new URL("../public/themes/", import.meta.url);
await rm(to, { recursive: true, force: true });
await mkdir(to, { recursive: true });

const list = [];
for (const entry of await readdir(from, { withFileTypes: true })) {
  if (!entry.isDirectory()) continue;
  const text = await readFile(new URL(`${entry.name}/full.json`, from), "utf8");
  const theme = JSON.parse(text);
  const { error } = validateTheme(theme);
  if (error) throw new Error(`${entry.name}: ${error}`);
  await writeFile(new URL(`${theme.id}.json`, to), JSON.stringify(theme));
  const { scopes, codeBlockCSS, ...details } = theme;
  // the default themes are already part of the app
  if ([ThemeDark.id, ThemeLight.id].includes(theme.id)) continue;
  list.push({ ...details, sourceURL: "", totalInstalls: 0, previewColors: getPreviewColors(theme) });
}
list.sort((a, b) => a.name.localeCompare(b.name));
await writeFile(new URL("index.json", to), JSON.stringify(list));
console.log(`${list.length} themes`);
