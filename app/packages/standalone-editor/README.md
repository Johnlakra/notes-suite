# Standalone editor

A rich text editor you can put in any app. It wraps the full Notesnook editor and
bundles everything it needs.

| You have | Use | Guide |
| --- | --- | --- |
| A React app | `<NotesEditor />` | [React](docs/react.md) |
| Any other web page or framework | `createEditor()` | [Plain JavaScript](docs/javascript.md) |
| Flutter, React Native, iOS, Android, or an iframe | `dist/webview/index.html` | [WebView](docs/webview.md) |

Reference: [options and methods](docs/api.md) · [commands](docs/commands.md) ·
[toolbar tools](docs/toolbar.md) · [shortcuts](docs/shortcuts.md) ·
[saved HTML format](docs/html-format.md) · [themes](docs/themes.md)

## What it can do

- Text: bold, italic, underline, strikethrough, code, highlight, color, font,
  size, subscript, superscript, alignment, right-to-left
- Blocks: headings 1-6 (collapsible), quotes, callouts, dividers
- Lists: bulleted, numbered, checklists, task lists with progress, outlines
- Tables: resizable, merged cells, colors, CSV import and export
- Code blocks with syntax highlighting, and KaTeX math
- Images, files, audio, embeds and web clips
- Links, internal links, find and replace, Markdown shortcuts

## Build

From the repository root, once:

```sh
npm install --ignore-scripts --legacy-peer-deps
node scripts/bootstrap.mjs --scope=editor
npm run tx editor:build
```

Then in this folder:

```sh
npm install --ignore-scripts --legacy-peer-deps
node node_modules/esbuild/install.js
npm run build                          # all three versions
node scripts/build.mjs webview         # or only one
npm test                               # browser tests, needs Google Chrome
```

| Output | Contents |
| --- | --- |
| `dist/lib/` | ES module for React apps. React is not included. Languages and translations load on demand. |
| `dist/standalone/` | One script and one stylesheet. Defines `window.NotesEditor`. |
| `dist/webview/index.html` | One self-contained file of about 7 MB. Works offline. |

## Limits

- **One theme and one language per page.** All editors on a page share them.
- **One toolbar at a time.** Popups attach to the first editor on the page. To
  show several full editors at once, put each in an iframe.
- **Content is HTML.** Clean HTML from people you don't trust on your server
  too, before showing it anywhere other than in this editor.

## License

GPL-3.0-or-later, inherited from Notesnook. If you distribute an app that
includes this editor, you must offer that app's source code under the GPL as
well. Keep the copyright notices.
