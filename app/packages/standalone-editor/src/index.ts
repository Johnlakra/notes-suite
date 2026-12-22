/*
Part of a fork of the Notesnook project (https://notesnook.com/)
Copyright (C) 2023 Streetwriters (Private) Limited, and fork contributors.
Licensed under the GNU General Public License v3.0 or later. See LICENSE.
*/
import "@notesnook/editor/styles/styles.css";
import "@notesnook/editor/styles/katex.min.css";
import "@notesnook/editor/styles/fonts.css";
import "./styles.css";

export { NotesEditor, type NotesEditorProps } from "./notes-editor";
export { createEditor, type MountedEditor } from "./create-editor";
export { applyTheme, darkTheme, lightTheme } from "./theme";
export type * from "./types";
