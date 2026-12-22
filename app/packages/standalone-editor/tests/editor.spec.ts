import { expect, test, type Page } from "@playwright/test";

declare const window: any;

async function open(page: Page) {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("http://127.0.0.1:4178/examples/plain.html");
  await page.waitForFunction(() => window.notesEditor);
  return errors;
}
const html = (page: Page) => page.evaluate(() => window.notesEditor.getHTML());
const run = (page: Page, command: string, ...args: unknown[]) =>
  page.evaluate(([c, a]) => window.notesEditor.run(c, ...(a as [])), [command, args] as const);
const replace = async (page: Page, content: string) => {
  await page.evaluate((c) => window.notesEditor.setContent(c), content);
  await page.evaluate(() => window.notesEditor.focus("end"));
  // focus lands on the next frame
  await expect(page.locator(".ProseMirror").first()).toBeFocused();
};

test("typing, formatting and change events", async ({ page }) => {
  const errors = await open(page);
  await replace(page, "<p></p>");
  await page.keyboard.type("plain ");
  await page.keyboard.press("ControlOrMeta+b");
  await page.keyboard.type("bold");
  expect(await html(page)).toContain("<strong>bold</strong>");
  expect(await page.evaluate(() => window.lastHTML)).toContain("<strong>bold</strong>");
  expect(await page.evaluate(() => window.notesEditor.getStats().words)).toBe(2);
  expect(errors).toEqual([]);
});

test("toolbar button applies formatting", async ({ page }) => {
  await open(page);
  await replace(page, "<p>word</p>");
  await page.keyboard.press("ControlOrMeta+a");
  await page.locator(".editor-toolbar button[title='Italic']").first().click();
  expect(await html(page)).toContain("<em>word</em>");
});

for (const [name, typed, selector] of [
  ["heading", "## Title", "h2"],
  ["bullet list", "- item", "ul li"],
  ["numbered list", "1. item", "ol li"],
  ["quote", "> quoted", "blockquote"],
  ["checklist", "[ ] todo", ".taskList-view-content-wrap"],
  ["code block", "``` code", "pre"]
])
  test(`Markdown shortcut: ${name}`, async ({ page }) => {
    await open(page);
    await replace(page, "<p></p>");
    await page.keyboard.type(typed);
    await expect(page.locator(`.ProseMirror ${selector}`).first()).toBeVisible();
  });

test("tables, math, callouts and code highlighting render", async ({ page }) => {
  const errors = await open(page);
  await replace(page, "<p></p>");
  await run(page, "insertTable", { rows: 2, cols: 2 });
  await expect(page.locator(".ProseMirror table td, .ProseMirror table th")).toHaveCount(4);
  await replace(page, '<pre class="language-javascript">const x = 1;</pre><p></p>');
  await expect(page.locator(".ProseMirror pre .token.keyword")).toHaveText("const");
  await replace(page, "<p></p>");
  await run(page, "insertMathBlock");
  await expect(page.locator(".ProseMirror .math-block")).toBeVisible();
  await replace(page, "<p></p>");
  await run(page, "setCallout", { type: "info" });
  await expect(page.locator(".ProseMirror .callout")).toBeVisible();
  expect(errors).toEqual([]);
});

test("search and replace", async ({ page }) => {
  await open(page);
  await replace(page, "<p>cat and cat</p>");
  await run(page, "search", "cat", { matchCase: false, enableRegex: false, matchWholeWord: false });
  await run(page, "replaceAll", "dog");
  expect(await page.evaluate(() => window.notesEditor.getText())).toBe("dog and dog");
});

test("undo, read-only mode and setContent stay quiet", async ({ page }) => {
  await open(page);
  await replace(page, "<p>one</p>");
  await page.keyboard.type(" two");
  await page.keyboard.press("ControlOrMeta+z");
  expect(await page.evaluate(() => window.notesEditor.getText())).toBe("one");
  await page.evaluate(() => { window.lastHTML = undefined; });
  await page.evaluate(() => window.notesEditor.setEditable(false));
  await page.locator(".ProseMirror").click();
  await page.keyboard.type("nope");
  expect(await page.evaluate(() => window.notesEditor.getText())).toBe("one");
  await expect(page.locator(".editor-toolbar button[title='Bold']")).toHaveCount(0);
  await page.evaluate(() => window.notesEditor.setEditable(true));
  await expect(page.locator(".editor-toolbar button[title='Bold']")).toHaveCount(1);
  expect(await page.evaluate(() => window.notesEditor.getText())).toBe("one");
  await page.locator(".ProseMirror").click();
  await page.keyboard.press("End");
  await page.keyboard.type(" more");
  expect(await page.evaluate(() => window.notesEditor.getText())).toContain("more");
  await page.evaluate(() => { window.lastHTML = undefined; });
  await page.evaluate(() => window.notesEditor.setContent("<p>loaded</p>"));
  expect(await page.evaluate(() => window.lastHTML)).toBeUndefined();
});

test("undo never brings back the previous document", async ({ page }) => {
  await open(page);
  await replace(page, "<p>first note</p>");
  await page.keyboard.type(" edited");
  await replace(page, "<p>second note</p>");
  for (let i = 0; i < 3; i++) await page.keyboard.press("ControlOrMeta+z");
  expect(await page.evaluate(() => window.notesEditor.getText())).toBe("second note");
});

test("switching theme recolors the editor and keeps the text", async ({ page }) => {
  await open(page);
  const background = () =>
    page.locator(".notes-editor").evaluate((e) => getComputedStyle(e).backgroundColor);
  expect(await background()).toBe("rgb(255, 255, 255)");
  await replace(page, "<p>kept</p>");
  await page.evaluate(() => window.notesEditor.setTheme("dark"));
  expect(await background()).toBe("rgb(24, 24, 24)");
  expect(await page.evaluate(() => window.notesEditor.getText())).toBe("kept");
});

test("inline image survives saving and reloading", async ({ page }) => {
  await open(page);
  const src = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==";
  await replace(page, "<p></p>");
  await page.evaluate((src) => window.notesEditor.insertAttachments({ type: "image", src, filename: "a.png", mime: "image/png", size: 70, width: 40, height: 40, aspectRatio: 1 }), src);
  const saved = await html(page);
  expect(saved).toContain(src);
  await replace(page, saved);
  await expect(page.locator(".ProseMirror img").first()).toBeVisible();
});

test("scripts in content never run", async ({ page }) => {
  await open(page);
  await replace(page, `<p>x</p><img src="x" onerror="window.hacked=1"><script>window.hacked=1</script><a href="javascript:window.hacked=1">l</a>`);
  await page.waitForTimeout(300);
  expect(await page.evaluate(() => window.hacked)).toBeUndefined();
  expect(await html(page)).not.toMatch(/onerror|<script|javascript:/i);
});

test("iframe bridge: init, edit, query and errors", async ({ page }) => {
  await page.goto("http://127.0.0.1:4178/examples/iframe.html");
  const event = (type: string) =>
    page.waitForFunction((t) => window.events.find((e: any) => e.type === t), type).then((h) => h.jsonValue());
  await event("ready");
  const frame = page.frameLocator("#editor");
  await expect(frame.locator(".ProseMirror")).toHaveText("From the host");
  await frame.locator(".ProseMirror").click();
  await page.keyboard.type("!");
  expect(((await event("change")) as any).html).toContain("!");
  await page.evaluate(() => window.sendToEditor({ type: "get", id: "q1", what: "text" }));
  expect(((await event("response")) as any).result).toContain("From the host");
  await page.evaluate(() => window.sendToEditor({ type: "run", id: "q2", command: "nope" }));
  expect(await event("error")).toMatchObject({ id: "q2", message: "Unknown editor command: nope" });
});

test("screenshots", async ({ page }) => {
  await open(page);
  await page.evaluate(() => window.notesEditor.setContent(`<h1>Project notes</h1><p>Some <strong>bold</strong>, <em>italic</em> and <code>code</code>.</p><ul class="checklist"><li class="checked checklist--item"><p>Done</p></li><li class="checklist--item"><p>To do</p></li></ul><pre class="language-javascript">const x = 1; // highlighted</pre><table><tbody><tr><th><p>Name</p></th><th><p>Value</p></th></tr><tr><td><p>A</p></td><td><p>1</p></td></tr></tbody></table><blockquote><p>A quote</p></blockquote>`));
  await expect(page.locator(".task-list-tools")).toContainText("1/2");
  await page.waitForTimeout(500);
  await page.screenshot({ path: "test-results/light.png" });
  await page.evaluate(() => window.notesEditor.setTheme("dark"));
  await page.waitForTimeout(200);
  await page.screenshot({ path: "test-results/dark.png" });
});

test("every documented command exists", async ({ page }) => {
  const { readFileSync } = await import("node:fs");
  const table = readFileSync("docs/commands.md", "utf8").split("\n").filter((l) => l.startsWith("| ")).slice(2);
  const names = table.flatMap((l) => [...l.split("|")[2].matchAll(/`(\w+)/g)].map((m) => m[1]));
  expect(names.length).toBeGreaterThan(80);
  await open(page);
  const missing = await page.evaluate((n) => n.filter((c) => typeof window.notesEditor.tiptap.commands[c] !== "function"), names);
  expect(missing).toEqual([]);
});
