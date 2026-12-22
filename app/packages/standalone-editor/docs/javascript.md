# Use it without a framework

```html
<link rel="stylesheet" href="notes-editor.css" />
<div id="note" style="height: 600px"></div>
<script src="notes-editor.js"></script>
<script>
  NotesEditor.createEditor(document.getElementById("note"), {
    content: "<h1>Hello</h1>",
    onChange: (getHTML) => scheduleSave(getHTML)
  }).then((editor) => {
    editor.focus("end");
  });
</script>
```

Copy both files from `dist/standalone/`. See `examples/plain.html` for a page
you can run.

`createEditor()` returns a promise, because the language file loads first. The
result has every [method](api.md#methods), plus:

| Method | What it does |
| --- | --- |
| `update(options)` | Changes options and callbacks later. Options marked "fixed" are ignored. |
| `destroy()` | Removes the editor. Call it before removing the element. |

In Vue, Svelte or Angular, call `createEditor()` when the component mounts and
`destroy()` when it unmounts.
