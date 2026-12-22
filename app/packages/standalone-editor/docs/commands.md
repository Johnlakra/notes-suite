# Commands

Run them with `editor.run(name, ...args)`, or the `run` message in a WebView.

| Area | Commands |
| --- | --- |
| Text | `toggleBold`, `toggleItalic`, `toggleUnderline`, `toggleStrike`, `toggleCode`, `toggleSubscript`, `toggleSuperscript` |
| Color | `setColor(css)`, `unsetColor`, `setHighlight(css)`, `toggleHighlight(css)`, `unsetHighlight` |
| Font | `setFontFamily(id)`, `unsetFontFamily`, `setFontSize("18px")`, `unsetFontSize` |
| Paragraphs | `setParagraph`, `setHeading({level})`, `toggleHeading({level})`, `toggleBlockquote`, `setTextAlign("center")`, `setTextDirection("rtl")`, `setHorizontalRule` |
| Lists | `toggleBulletList`, `toggleOrderedList`, `toggleCheckList`, `toggleTaskList`, `toggleOutlineList` |
| Callouts | `setCallout({type})` |
| Code and math | `setCodeBlock({language})`, `toggleCodeBlock({language})`, `insertMathInline`, `insertMathBlock` |
| Links | `setLink({href, title})`, `toggleLink({href})`, `unsetLink` |
| Tables | `insertTable({rows, cols, withHeaderRow})`, `deleteTable`, `addColumnBefore`, `addColumnAfter`, `deleteColumn`, `addRowBefore`, `addRowAfter`, `deleteRow`, `mergeCells`, `splitCell`, `mergeOrSplit`, `toggleHeaderRow`, `toggleHeaderColumn`, `toggleHeaderCell`, `setCellAttribute(name, value)`, `goToNextCell`, `goToPreviousCell` |
| Images | `setImageAlignment({align})`, `setImageSize({width, height})` |
| Embeds | `insertEmbed({src, width, height})`, `setEmbedAlignment({align})`, `setEmbedSize({width, height})`, `setEmbedSource(src)` |
| Attachments | `insertAttachment(...)`, `insertImage(...)`, `insertAudio(...)`, `updateAttachment(changes, options)`, `removeAttachment` |
| Dates | `insertDate`, `insertTime`, `insertDay`, `insertDateTime`, `insertDateTimeWithTimeZone` |
| Search | `startSearch(isReplacing)`, `endSearch`, `search(term, {matchCase, enableRegex, matchWholeWord})`, `moveToNextResult`, `moveToPreviousResult`, `replace(text)`, `replaceAll(text)` |
| Editing | `undo`, `redo`, `selectAll`, `unsetAllMarks`, `clearNodes`, `insertContent(html)`, `deleteSelection` |

CSV import and export have no command. They are in the toolbar: import under
**+**, export in the table menu.

All [Tiptap commands](https://tiptap.dev/docs/editor/api/commands) work too.
