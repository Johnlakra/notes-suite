# Saved HTML format

`getHTML()` returns plain HTML with no wrapper. Pass it back unchanged to restore
the document exactly.

| Content | Markup |
| --- | --- |
| Paragraph | `<p data-spacing="double">` |
| Any block | carries `data-block-id`, used for links to that block |
| Heading | `<h1>`-`<h6>`, with `data-collapsed="true"` when folded |
| Checklist | `<ul class="simple-checklist"><li class="simple-checklist--item">` |
| Task list | `<ul class="checklist"><li class="checklist--item">` |
| Finished item | the `<li>` also has the class `checked` |
| Code block | `<pre class="language-javascript">` |
| Image | `<img src="...">`, or `<img data-hash="...">` when stored separately |
| File | `<span data-hash="..." data-filename="..." data-mime="..." data-size="...">` |

**When you write this HTML yourself, keep the `--item` classes on list items.**
Without them the list appears, but a task list's progress shows 0/0.

Scripts, event handlers and `javascript:` links are removed when content loads.
