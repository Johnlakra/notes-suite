// Draws the PNG icons from public/favicon.svg. Run: node scripts/build-icons.mjs
import { chromium } from "@playwright/test";
import { readFile } from "node:fs/promises";

const svg = await readFile("public/favicon.svg", "utf8");
// Phones cut maskable icons into their own shape, so those fill the square and
// keep the mark inside the safe middle area.
const maskable = svg.replace(' rx="300"', "").replace("<path", '<path transform="translate(150 150) scale(.7)"');
const square = svg.replace(' rx="300"', "");
const icons = [
  ["public/favicon.png", 64, svg],
  ["public/apple-touch-icon.png", 180, square],
  ["public/android-chrome-192x192.png", 192, svg],
  ["public/android-chrome-512x512.png", 512, svg],
  ["public/android-chrome-maskable-192x192.png", 192, maskable],
  ["public/android-chrome-maskable-512x512.png", 512, maskable],
  ["src/assets/likhta-logo.png", 192, svg]
];
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage();
for (const [path, size, source] of icons) {
  await page.setViewportSize({ width: size, height: size });
  await page.setContent(`<style>body{margin:0}svg{display:block;width:100vw}</style>${source}`);
  await page.screenshot({ path, omitBackground: true });
}
await browser.close();
