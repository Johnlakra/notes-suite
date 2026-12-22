# Use it in React

Needs React 18 or later.

```tsx
import { useRef } from "react";
import { NotesEditor, type EditorHandle } from "@notes-suite/editor";
import "@notes-suite/editor/styles.css";

export function NotePage({ note, save }) {
  const editor = useRef<EditorHandle>();

  return (
    <div style={{ height: "100vh" }}>
      <NotesEditor
        key={note.id}
        content={note.html}
        theme="dark"
        onReady={(handle) => (editor.current = handle)}
        onChange={(getHTML) => save(note.id, getHTML)}
      />
    </div>
  );
}
```

- **Give the parent a height.** The editor fills it and scrolls inside.
- **`content` is only the starting content.** To open another note, change `key`
  as above, or call `editor.current.setContent(html)`.
- **`onChange` runs on every keystroke** and gives you a function. Call
  `getHTML()` only when you save, ideally after a short delay, because
  converting a long note takes time.
- **It runs in the browser only.** With server rendering, load it on the client,
  for example with `next/dynamic` and `ssr: false`.

`className` and `style` go to the outer element. Every other prop is listed in
[options](api.md#options).
