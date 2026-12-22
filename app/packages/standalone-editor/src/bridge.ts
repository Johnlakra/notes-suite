/*
Part of a fork of the Notesnook project (https://notesnook.com/)
Copyright (C) 2023 Streetwriters (Private) Limited, and fork contributors.
Licensed under the GNU General Public License v3.0 or later. See LICENSE.
*/
import { createEditor, type MountedEditor } from "./create-editor";
import type { EditorAttachment, EditorOptions, EditorTheme } from "./types";

/** Options that can travel as JSON. Callbacks become events instead. */
export type BridgeOptions = {
  [K in keyof EditorOptions as K extends `on${string}` | "getAttachmentData"
    ? never
    : K]: EditorOptions[K];
} & {
  /** Milliseconds of quiet before a `change` event. Default: 300. */
  changeDelay?: number;
};

export type HostMessage =
  | { type: "init"; options?: BridgeOptions }
  | { type: "update"; options: BridgeOptions }
  | { type: "setContent"; html: string }
  | { type: "setTheme"; theme: "light" | "dark" | EditorTheme }
  | { type: "setEditable"; editable: boolean }
  | { type: "focus"; position?: "start" | "end" }
  | { type: "blur" }
  | { type: "run"; id?: string; command: string; args?: unknown[] }
  | { type: "insertAttachments"; attachments: EditorAttachment[] }
  | { type: "updateAttachment"; hash: string; changes: Partial<EditorAttachment> }
  | { type: "get"; id: string; what: "html" | "json" | "text" | "stats" | "headings" | "selection" }
  | { type: "resolve"; id: string; result?: unknown };

declare global {
  interface Window {
    ReactNativeWebView?: { postMessage(message: string): void };
    /** Flutter: the name of the JavaScriptChannel. */
    NotesEditorHost?: { postMessage(message: string): void };
    webkit?: {
      messageHandlers?: Record<string, { postMessage(message: string): void }>;
    };
    /** Native hosts call this with a message object or a JSON string. */
    notesEditorReceive?: (message: HostMessage | string) => void;
  }
}

export function startBridge(element: HTMLElement) {
  const hostOrigin = document.referrer ? new URL(document.referrer).origin : "*";
  const requests = new Map<string, (result: unknown) => void>();
  let requestId = 0;
  let editor: MountedEditor | undefined;
  let starting = false;
  let flush = () => {};

  function send(type: string, data: Record<string, unknown> = {}) {
    const message = JSON.stringify({ type, ...data });
    const native =
      window.ReactNativeWebView ||
      window.NotesEditorHost ||
      window.webkit?.messageHandlers?.NotesEditorHost;
    if (native) native.postMessage(message);
    else if (window.parent !== window)
      window.parent.postMessage(message, hostOrigin);
  }

  /** Asks the host a question and waits for its `resolve` message. */
  function ask<T>(method: string, params: unknown) {
    const id = `r${++requestId}`;
    return new Promise<T | undefined>((resolve) => {
      requests.set(id, resolve as (result: unknown) => void);
      send("request", { id, method, params });
    });
  }

  async function init({ changeDelay = 300, ...options }: BridgeOptions = {}) {
    if (starting) throw new Error("The editor is already initialized.");
    starting = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let getHTML: (() => string) | undefined;
    flush = () => {
      clearTimeout(timer);
      if (!getHTML || !editor) return;
      const html = getHTML();
      getHTML = undefined;
      send("change", { html, stats: editor.getStats() });
    };
    editor = await createEditor(element, {
      ...options,
      onChange: (get) => {
        getHTML = get;
        clearTimeout(timer);
        timer = setTimeout(flush, changeDelay);
      },
      onBlur: () => {
        flush();
        send("blur");
      },
      onFocus: () => send("focus"),
      onSelectionChange: (selection) => send("selection", { selection }),
      onFeatureLocked: (feature) => send("featureLocked", { feature }),
      onOpenLink: (url) => send("openLink", { url }),
      onCopy: (text, html) => send("copy", { text, html }),
      onDownloadCsv: (csv) => send("downloadCsv", { csv }),
      onPickAttachment: (kind) => send("pickAttachment", { kind }),
      onDownloadAttachment: (attachment) =>
        send("downloadAttachment", { attachment }),
      onPreviewAttachment: (attachment) =>
        send("previewAttachment", { attachment }),
      onCreateInternalLink: (current) => ask("createInternalLink", { current }),
      getAttachmentData: (attachment) => ask("getAttachmentData", attachment)
    });
    send("ready");
  }

  async function handle(message: HostMessage) {
    if (message.type === "init") return init(message.options);
    if (message.type === "resolve") {
      requests.get(message.id)?.(message.result ?? undefined);
      requests.delete(message.id);
      return;
    }
    if (!editor) throw new Error(`Send "init" and wait for "ready" before "${message.type}".`);
    switch (message.type) {
      case "update": {
        const { changeDelay: _, ...options } = message.options;
        return editor.update(options);
      }
      case "setContent":
        // edits to the old document must reach the host before it is replaced
        flush();
        return editor.setContent(message.html);
      case "setTheme":
        return editor.setTheme(message.theme);
      case "setEditable":
        return editor.setEditable(message.editable);
      case "focus":
        return editor.focus(message.position);
      case "blur":
        return editor.blur();
      case "insertAttachments":
        return void editor.insertAttachments(...message.attachments);
      case "updateAttachment":
        return void editor.updateAttachment(message.hash, message.changes);
      case "run": {
        const result = editor.run(message.command, ...(message.args || []));
        if (message.id) send("response", { id: message.id, result });
        return;
      }
      case "get": {
        const read = {
          html: editor.getHTML,
          json: editor.getJSON,
          text: editor.getText,
          stats: editor.getStats,
          headings: editor.getHeadings,
          selection: editor.getSelection
        }[message.what];
        if (!read) throw new Error(`Unknown value: ${message.what}`);
        return send("response", { id: message.id, result: read() });
      }
      default:
        throw new Error(`Unknown message: ${(message as { type: string }).type}`);
    }
  }

  function receive(input: HostMessage | string) {
    let id: string | undefined;
    const fail = (error: unknown) =>
      send("error", {
        id,
        message: error instanceof Error ? error.message : String(error)
      });
    try {
      const message = (
        typeof input === "string" ? JSON.parse(input) : input
      ) as HostMessage;
      id = "id" in message ? message.id : undefined;
      handle(message).catch(fail);
    } catch (error) {
      fail(error);
    }
  }

  window.notesEditorReceive = receive;
  window.addEventListener("message", (event) => {
    // only the page that embeds this one may control the editor
    if (window.parent === window || event.source !== window.parent) return;
    if (hostOrigin !== "*" && event.origin !== hostOrigin) return;
    receive(event.data);
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") flush();
  });
  send("loaded");
}
