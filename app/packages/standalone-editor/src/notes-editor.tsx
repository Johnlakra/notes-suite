/*
Part of a fork of the Notesnook project (https://notesnook.com/)
Copyright (C) 2023 Streetwriters (Private) Limited, and fork contributors.
Licensed under the GNU General Public License v3.0 or later. See LICENSE.
*/
import {
  countWords,
  getDefaultPresets,
  getFontById,
  getHTMLFromFragment,
  getTableOfContents,
  Toolbar,
  usePermissionHandler,
  useTiptap,
  type Attachment,
  type Editor,
  type TiptapOptions,
  type ToolbarDefinition
} from "@notesnook/editor";
import { EmotionThemeProvider } from "@notesnook/theme";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { inlineImages, pickImages } from "./images";
import { isLocaleLoaded, loadLocale } from "./locale";
import { applyTheme } from "./theme";
import type {
  EditorAttachment,
  EditorHandle,
  EditorOptions,
  EditorSelection,
  LockableFeature
} from "./types";

const LOCKABLE: LockableFeature[] = [
  "callout",
  "outlineList",
  "taskList",
  "insertAttachment",
  "exportTableAsCsv",
  "importCsvToTable"
];
const SAFE_LINK = /^(https?|mailto|tel):/i;

export type NotesEditorProps = EditorOptions & {
  className?: string;
  style?: React.CSSProperties;
};

/** The editor as a React component. */
export function NotesEditor(props: NotesEditorProps) {
  const [ready, setReady] = useState(isLocaleLoaded);
  useEffect(() => {
    if (ready) return;
    let mounted = true;
    loadLocale(props.locale).then(() => mounted && setReady(true));
    return () => {
      mounted = false;
    };
  }, []);
  useLayoutEffect(() => applyTheme(props.theme), [props.theme]);

  return ready ? <LoadedEditor {...props} /> : null;
}

function LoadedEditor(props: NotesEditorProps) {
  const {
    editable = true,
    toolbar = "default",
    toolbarPosition = "top",
    fontFamily = "sans-serif",
    fontSize = 16,
    lineHeight = 1.5,
    spellcheck = true
  } = props;

  // callbacks are read through this ref, so changing them never rebuilds
  // the editor
  const latest = useRef(props);
  latest.current = props;
  const handleRef = useRef<EditorHandle>();
  const isReady = useRef(false);
  const [isEditable, setIsEditable] = useState(editable);
  const [, refreshToolbar] = useState(0);
  const host = useRef<HTMLDivElement>(null);
  const container = useRef<HTMLDivElement>();
  if (!container.current) {
    container.current = document.createElement("div");
    container.current.className = "notes-editor-content selectable";
  }

  const locked = props.lockedFeatures?.join() || "";
  const claims = useMemo(
    () =>
      Object.fromEntries(
        LOCKABLE.map((f) => [f, !locked.split(",").includes(f)])
      ) as Record<LockableFeature, boolean>,
    [locked]
  );
  usePermissionHandler({
    claims,
    onPermissionDenied: (feature) => latest.current.onFeatureLocked?.(feature)
  });

  const options = useMemo<Partial<TiptapOptions>>(() => {
    const initial = latest.current;
    const insertInline = async (files: File[]) => {
      const images = await inlineImages(files);
      if (images.length) handleRef.current?.insertAttachments(...images);
    };
    return {
      element: container.current,
      editable: initial.editable ?? true,
      isMobile: initial.mobile ?? false,
      content: initial.content || "",
      autofocus: initial.autofocus ? "start" : false,
      placeholder: initial.placeholder,
      enableInputRules: initial.markdownShortcuts ?? true,
      enableFontLigatures: initial.fontLigatures ?? false,
      doubleSpacedLines: initial.doubleSpacedParagraphs ?? true,
      dateFormat: initial.dateFormat ?? "DD-MM-YYYY",
      timeFormat: initial.timeFormat ?? "12-hour",
      dayFormat: "long",
      editorProps: {
        handlePaste: (_view, event) => {
          const data = event.clipboardData;
          const hasText = data?.types.some((type) => type.startsWith("text/"));
          if (hasText || !data?.files.length) return false;
          event.preventDefault();
          const files = Array.from(data.files);
          const { onPasteFiles } = latest.current;
          if (onPasteFiles) onPasteFiles(files);
          else insertInline(files).catch(console.error);
          return true;
        }
      },
      onUpdate: ({ editor, transaction }) => {
        if (transaction.getMeta("ignoreEdit") || transaction.getMeta("preventSave"))
          return;
        latest.current.onChange?.(() => toHTML(editor as Editor));
      },
      onSelectionUpdate: ({ editor }) =>
        latest.current.onSelectionChange?.(toSelection(editor as Editor)),
      onFocus: () => latest.current.onFocus?.(),
      onBlur: () => latest.current.onBlur?.(),
      openLink: (url) => {
        const { onOpenLink } = latest.current;
        if (onOpenLink) onOpenLink(url);
        else if (SAFE_LINK.test(url)) window.open(url, "_blank", "noopener");
      },
      createInternalLink: async (current) =>
        latest.current.onCreateInternalLink?.(current),
      openAttachmentPicker: (kind) => {
        const { onPickAttachment } = latest.current;
        if (onPickAttachment) onPickAttachment(kind);
        else if (kind === "file")
          console.warn("[notes-editor] Handle onPickAttachment to support files.");
        else pickImages(kind === "camera").then(insertInline).catch(console.error);
      },
      downloadAttachment: (a) =>
        latest.current.onDownloadAttachment?.(a as EditorAttachment),
      previewAttachment: (a) =>
        latest.current.onPreviewAttachment?.(a as EditorAttachment),
      getAttachmentData: async (a) => latest.current.getAttachmentData?.(a),
      copyToClipboard: (text, html) => {
        const { onCopy } = latest.current;
        if (onCopy) onCopy(text, html);
        else copy(text, html).catch(console.error);
      },
      downloadCsvTable: (csv) => {
        const { onDownloadCsv } = latest.current;
        if (onDownloadCsv) onDownloadCsv(csv);
        else download(csv, "table.csv", "text/csv");
      }
    };
  }, []);

  // The options must never change: a change rebuilds the view from the initial
  // content, which would discard the user's edits.
  const editor = useTiptap(options, [options]);
  if (!handleRef.current)
    handleRef.current = createHandle(editor, setIsEditable);

  useEffect(() => setIsEditable(editable), [editable]);
  useLayoutEffect(() => {
    if (editor.isEditable === isEditable) return;
    editor.setEditable(isEditable, false);
    refreshToolbar((count) => count + 1);
  }, [editor, isEditable]);

  useLayoutEffect(() => {
    if (container.current) host.current?.appendChild(container.current);
  }, []);

  useLayoutEffect(() => {
    const element = container.current;
    if (!element) return;
    element.spellcheck = spellcheck;
    element.style.fontSize = `${fontSize}px`;
    element.style.lineHeight = String(lineHeight);
    element.style.fontFamily = getFontById(fontFamily)?.font || "sans-serif";
  }, [spellcheck, fontSize, lineHeight, fontFamily]);

  useEffect(() => {
    if (isReady.current || !handleRef.current) return;
    isReady.current = true;
    latest.current.onReady?.(handleRef.current);
  }, []);

  const tools = useMemo<ToolbarDefinition | undefined>(() => {
    if (toolbar === false) return;
    return typeof toolbar === "string"
      ? getDefaultPresets()[toolbar]
      : (toolbar as ToolbarDefinition);
  }, [toolbar]);

  const toolbarElement = tools && (
    <EmotionThemeProvider
      scope="editorToolbar"
      className={`notes-editor-toolbar notes-editor-toolbar-${toolbarPosition}`}
    >
      <Toolbar
        editor={editor}
        location={toolbarPosition}
        tools={tools}
        defaultFontFamily={fontFamily}
        defaultFontSize={fontSize}
      />
    </EmotionThemeProvider>
  );

  // `active`, `editor` and `dialogContainer` are looked up by the toolbar
  // popups to position themselves
  return (
    <EmotionThemeProvider
      scope="editor"
      className={`notes-editor active ${props.className || ""}`}
      style={props.style}
    >
      {toolbarPosition === "top" && toolbarElement}
      <div className="editor notes-editor-scroll" ref={host} />
      {toolbarPosition === "bottom" && toolbarElement}
    </EmotionThemeProvider>
  );
}

function toHTML(editor: Editor) {
  return getHTMLFromFragment(editor.state.doc.content, editor.schema);
}

function toSelection(editor: Editor): EditorSelection {
  const { from, to, empty } = editor.state.selection;
  const { nodes, marks } = editor.schema;
  return {
    from,
    to,
    empty,
    canUndo: editor.can().undo(),
    canRedo: editor.can().redo(),
    active: [...Object.keys(marks), ...Object.keys(nodes)].filter(
      (name) => name !== "doc" && name !== "text" && editor.isActive(name)
    )
  };
}

function createHandle(
  editor: Editor,
  setEditable: (editable: boolean) => void
): EditorHandle {
  const text = (from = 0, to = editor.state.doc.content.size) =>
    editor.state.doc.textBetween(from, to, "\n", " ");
  return {
    getHTML: () => toHTML(editor),
    getJSON: () => editor.getJSON(),
    getText: () => text(),
    setContent: (html) => {
      // kept out of the undo history, otherwise undo would bring back the
      // previous document
      editor
        .chain()
        .setMeta("addToHistory", false)
        .setContent(html, false, { preserveWhitespace: true })
        .run();
    },
    isEmpty: () => editor.isEmpty,
    focus: (position) => {
      editor.commands.focus(position);
    },
    blur: () => {
      editor.commands.blur();
    },
    setEditable,
    setTheme: applyTheme,
    run: (command, ...args) => {
      const commands = editor.commands as unknown as Record<
        string,
        (...args: unknown[]) => boolean
      >;
      if (!Object.prototype.hasOwnProperty.call(commands, command))
        throw new Error(`Unknown editor command: ${command}`);
      return commands[command](...args);
    },
    insertAttachments: (...attachments) =>
      editor.commands.insertAttachment(...(attachments as Attachment[])),
    updateAttachment: (hash, changes) =>
      editor.commands.updateAttachment(changes as Partial<Attachment>, {
        query: (attachment) => attachment.hash === hash,
        ignoreEdit: Object.keys(changes).every((key) => key === "progress")
      }),
    getStats: () => {
      const { from, to } = editor.state.selection;
      return {
        words: countWords(text()),
        characters: text().replace(/\n/g, "").length,
        selectedWords: from === to ? 0 : countWords(text(from, to))
      };
    },
    getHeadings: () => getTableOfContents(editor.state.doc, editor.view.dom),
    getSelection: () => toSelection(editor),
    tiptap: editor
  };
}

async function copy(text: string, html?: string) {
  if (!html || !navigator.clipboard.write)
    return navigator.clipboard.writeText(text);
  await navigator.clipboard.write([
    new ClipboardItem({
      "text/plain": new Blob([text], { type: "text/plain" }),
      "text/html": new Blob([html], { type: "text/html" })
    })
  ]);
}

function download(data: string, name: string, type: string) {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
