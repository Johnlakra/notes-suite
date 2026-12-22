// Draws every app icon and splash image from the web app's favicon.svg.
// Run: node scripts/build-icons.mjs
import { createRequire } from "node:module";
import { readFile, readdir } from "node:fs/promises";

const web = new URL("../../web/", import.meta.url);
const { chromium } = createRequire(new URL("package.json", web))("@playwright/test");
const svg = await readFile(new URL("public/favicon.svg", web), "utf8");

const background = "#202020";
const mark = svg.match(/<path[^>]*\/>/)[0];
// `scale` keeps the mark inside the area that the system does not cut away.
const draw = (scale, { fill, rounded, color = "#fff" } = {}) => {
  const offset = 500 * (1 - scale);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">${
    fill ? `<rect width="1000" height="1000" rx="${rounded || 0}" fill="${fill}"/>` : ""
  }<g transform="translate(${offset} ${offset}) scale(${scale})">${mark.replaceAll("#fff", color)}</g></svg>`;
};

const res = "android/app/src/main/res";
const ios = "ios/Notesnook/Images.xcassets";
const icons = [["android/app/src/main/ic_launcher-playstore.png", 512, draw(1, { fill: background })]];
for (const [density, ratio] of Object.entries({ mdpi: 1, hdpi: 1.5, xhdpi: 2, xxhdpi: 3, xxxhdpi: 4 })) {
  const dir = `${res}/mipmap-${density}`;
  icons.push(
    [`${dir}/ic_launcher_background.png`, 108 * ratio, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><rect width="1" height="1" fill="${background}"/></svg>`],
    [`${dir}/ic_launcher_foreground.png`, 108 * ratio, draw(0.6)],
    [`${dir}/ic_launcher_monochrome.png`, 108 * ratio, draw(0.6)],
    [`${dir}/bootsplash_logo.png`, 288 * ratio, draw(0.5, { color: background })],
    [`${dir}/bootsplash_logo_dark.png`, 288 * ratio, draw(0.5)],
    [`${res}/drawable-${density}/ic_stat_name.png`, 24 * ratio, draw(1.2)]
  );
}
// iOS app icons must be opaque; the file sizes come from the images they replace.
for (const name of await readdir(`${ios}/AppIcon.appiconset`)) {
  if (!name.endsWith(".png")) continue;
  const path = `${ios}/AppIcon.appiconset/${name}`;
  icons.push([path, (await readFile(path)).readUInt32BE(16), draw(1, { fill: background })]);
}
for (const [suffix, size] of [["", 200], ["@2x", 400], ["@3x", 600]])
  icons.push(
    [`${ios}/BootSplashLogo.imageset/bootsplash_logo${suffix}.png`, size, draw(0.9, { color: background })],
    [`${ios}/BootSplashLogo.imageset/bootsplash_logo${suffix}-1.png`, size, draw(0.9)]
  );

const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage();
for (const [path, size, source] of icons) {
  await page.setViewportSize({ width: size, height: size });
  await page.setContent(`<style>body{margin:0}svg{display:block;width:100vw}</style>${source}`);
  await page.screenshot({ path, omitBackground: !source.includes(`height="1000" rx="0"`) });
}
await browser.close();
console.log(`Wrote ${icons.length} images`);
