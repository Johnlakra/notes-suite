# Options and methods

The full types, with comments, are in [`src/types.ts`](../src/types.ts).

## Options

"Fixed" options are read once, when the editor is created.

| Option | Default | Notes |
| --- | --- | --- |
| `content` | empty | Fixed. HTML. |
| `editable` | `true` | |
| `autofocus` | `false` | Fixed. |
| `placeholder` | "Start writing..." text | Fixed. |
| `theme` | `"light"` | `"light"`, `"dark"` or a [theme](themes.md). |
| `locale` | `"en"` | Fixed. en, de, es, fr, it, nl, pl, pt-BR, ru, tr, uk. |
| `toolbar` | `"default"` | `"minimal"`, `false`, or your own [tools](toolbar.md). |
| `toolbarPosition` | `"top"` | or `"bottom"` |
| `mobile` | `false` | Fixed. Touch layout. |
| `fontFamily` | `"sans-serif"` | or `"serif"`, `"monospace"` |
| `fontSize`, `lineHeight` | `16`, `1.5` | |
| `spellcheck` | `true` | |
| `markdownShortcuts` | `true` | Fixed. |
| `fontLigatures` | `false` | Fixed. |
| `doubleSpacedParagraphs` | `true` | Fixed. |
| `dateFormat` | `"DD-MM-YYYY"` | Fixed. [dayjs format](https://day.js.org/docs/en/display/format). |
| `timeFormat` | `"12-hour"` | Fixed. or `"24-hour"` |
| `lockedFeatures` | none | `callout`, `outlineList`, `taskList`, `insertAttachment`, `exportTableAsCsv`, `importCsvToTable` |

## Callbacks

All are optional, and can change at any time.

| Callback | Called when | If you leave it out |
| --- | --- | --- |
| `onReady(handle)` | The editor can be used | |
| `onChange(getHTML)` | The user edits | |
| `onSelectionChange(selection)` | The cursor moves | |
| `onFocus()`, `onBlur()` | Focus changes | |
| `onFeatureLocked(feature)` | A locked feature is used | Nothing happens |
| `onOpenLink(url)` | A link is clicked | Web, mail and phone links open in a new tab |
| `onCreateInternalLink(current)` | The user links to another note | Nothing is inserted |
| `onPickAttachment(kind)` | The user adds a file | Images are stored inside the HTML; other files are ignored |
| `onPasteFiles(files)` | Files are pasted | Same |
| `getAttachmentData({hash, type})` | A stored image must be shown | The image stays blank |
| `onDownloadAttachment`, `onPreviewAttachment` | The user asks for one | Nothing happens |
| `onCopy(text, html)` | A copy button is used | Uses the browser clipboard |
| `onDownloadCsv(csv)` | A table is exported | Downloads `table.csv` |

## Methods

| Method | Notes |
| --- | --- |
| `getHTML()`, `getJSON()`, `getText()` | Save the HTML. |
| `setContent(html)` | Opens a document. Does not call `onChange`, and undo cannot go back past it. |
| `isEmpty()` | |
| `focus("start" \| "end")`, `blur()` | |
| `setEditable(editable)` | In React, use the `editable` prop instead. |
| `setTheme(theme)` | In React, use the `theme` prop instead. |
| `run(command, ...args)` | See [commands](commands.md). `false` means it did not apply. Unknown names throw. |
| `insertAttachments(...attachments)` | At the cursor. |
| `updateAttachment(hash, changes)` | |
| `getStats()` | Words, characters and selected words. |
| `getHeadings()` | For a table of contents. |
| `getSelection()` | Position, undo and redo state, active formats. |
| `tiptap` | The [Tiptap 2](https://tiptap.dev/docs/editor) editor underneath. |

## Store files yourself

Images inside the HTML make notes large. To store files separately:

```js
const options = {
  async onPickAttachment(kind) {
    const file = await showYourPicker(kind);
    const hash = await store(file); // any stable, unique id
    editor.insertAttachments({
      type: kind === "file" ? "file" : "image",
      hash, filename: file.name, mime: file.type, size: file.size
    });
  },
  getAttachmentData: ({ hash }) => loadAsDataURL(hash)
};
```

The HTML then holds only the `hash`. Show upload progress with
`updateAttachment(hash, { progress: 40 })`.
