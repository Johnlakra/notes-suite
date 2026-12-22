/*
Part of a fork of the Notesnook project (https://notesnook.com/)
Copyright (C) 2023 Streetwriters (Private) Limited, and fork contributors.
Licensed under the GNU General Public License v3.0 or later. See LICENSE.
*/
import { createRoot } from "react-dom/client";
import { flushSync } from "react-dom";
import { NotesEditor } from "./notes-editor";
import type { EditorHandle, EditorOptions } from "./types";

export type MountedEditor = EditorHandle & {
  /** Changes display options and callbacks after creation. */
  update(options: Partial<EditorOptions>): void;
  /** Removes the editor from the page. */
  destroy(): void;
};

/**
 * Mounts an editor in any page, with no framework needed. The element should
 * have a height; the editor fills it and scrolls inside.
 */
export function createEditor(
  element: HTMLElement,
  options: EditorOptions = {}
): Promise<MountedEditor> {
  const root = createRoot(element);
  let current = options;

  return new Promise((resolve) => {
    const render = () =>
      root.render(
        <NotesEditor
          {...current}
          onReady={(handle) => {
            const mounted: MountedEditor = {
              ...handle,
              setTheme: (theme) => mounted.update({ theme }),
              setEditable: (editable) => {
                mounted.update({ editable });
                flushSync(() => handle.setEditable(editable));
              },
              update: (changes) => {
                current = { ...current, ...changes };
                flushSync(render);
              },
              destroy: () => root.unmount()
            };
            current.onReady?.(mounted);
            resolve(mounted);
          }}
        />
      );
    render();
  });
}
