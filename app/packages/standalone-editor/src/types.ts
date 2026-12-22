/*
Part of a fork of the Notesnook project (https://notesnook.com/)
Copyright (C) 2023 Streetwriters (Private) Limited, and fork contributors.
Licensed under the GNU General Public License v3.0 or later. See LICENSE.
*/

/**
 * Public types. Deliberately free of imports from internal packages, so the
 * generated .d.ts files work after the package is copied elsewhere.
 */

export type ThemeColors = {
  accent: string;
  accentForeground: string;
  paragraph: string;
  background: string;
  border: string;
  heading: string;
  icon: string;
  separator: string;
  placeholder: string;
  hover: string;
  backdrop: string;
};
export type ThemeVariants = Record<
  "primary" | "secondary" | "disabled" | "selected" | "error" | "success",
  ThemeColors
>;
export type ThemeScopeName =
  | "titleBar"
  | "statusBar"
  | "list"
  | "editor"
  | "editorToolbar"
  | "editorSidebar"
  | "dialog"
  | "navigationMenu"
  | "contextMenu"
  | "sheet";
/** A Notesnook v1 theme. Any theme.json from the theme collection fits. */
export type EditorTheme = {
  id: string;
  name: string;
  version: number;
  compatibilityVersion: 1;
  license: string;
  authors: { name: string; email?: string; url?: string }[];
  description: string;
  homepage?: string;
  tags?: string[];
  colorScheme: "light" | "dark";
  codeBlockCSS: string;
  scopes: { base: ThemeVariants } & Partial<
    Record<
      ThemeScopeName,
      Partial<{ [V in keyof ThemeVariants]: Partial<ThemeColors> }>
    >
  >;
};

export type EditorAttachment = {
  type: "image" | "file" | "audio" | "web-clip";
  /** Stable id of the stored file. Omit it for images inlined through `src`. */
  hash?: string;
  filename: string;
  mime: string;
  /** Size in bytes. */
  size: number;
  /** Upload or download progress, 0-100. Never saved in the HTML. */
  progress?: number;
  /** Images: a data: or https: URL. Web clips: the page's address. */
  src?: string;
  title?: string;
  width?: number | string;
  height?: number | string;
  aspectRatio?: number;
  align?: "left" | "center" | "right";
};
export type AttachmentKind = "image" | "file" | "camera";

export type LockableFeature =
  | "callout"
  | "outlineList"
  | "taskList"
  | "insertAttachment"
  | "exportTableAsCsv"
  | "importCsvToTable";

export type EditorStats = {
  words: number;
  characters: number;
  selectedWords: number;
};
export type EditorHeading = {
  id: string;
  title: string;
  level: number;
  top: number;
};
export type EditorSelection = {
  from: number;
  to: number;
  empty: boolean;
  canUndo: boolean;
  canRedo: boolean;
  /** Names of the active marks and nodes, e.g. ["bold", "bulletList"]. */
  active: string[];
};
export type EditorLink = { href: string; title?: string | null };

export type ToolbarTools = (string | string[])[][];

export type EditorOptions = {
  /** Initial HTML. Later changes go through `handle.setContent()`. */
  content?: string;
  /** Default: true. */
  editable?: boolean;
  /** Default: false. */
  autofocus?: boolean;
  placeholder?: string;
  /** "light", "dark", or a full theme. Shared by all editors on the page. */
  theme?: "light" | "dark" | EditorTheme;
  /** UI language: en, de, es, fr, it, nl, pl, pt-BR, ru, tr, uk. Fixed at start. */
  locale?: string;
  /** "default", "minimal", false (no toolbar) or custom groups of tool ids. */
  toolbar?: "default" | "minimal" | false | ToolbarTools;
  /** Default: "top". */
  toolbarPosition?: "top" | "bottom";
  /** Fixed at start. Touch layout: one-row scrolling toolbar, bottom sheets. */
  mobile?: boolean;
  fontFamily?: "sans-serif" | "serif" | "monospace";
  /** Pixels. Default: 16. */
  fontSize?: number;
  /** Default: 1.5. */
  lineHeight?: number;
  spellcheck?: boolean;
  /** Fixed at start. Default: true. */
  markdownShortcuts?: boolean;
  /** Fixed at start. Turns -> into an arrow and so on. Default: false. */
  fontLigatures?: boolean;
  /** Fixed at start. Extra space between paragraphs. Default: true. */
  doubleSpacedParagraphs?: boolean;
  /** Fixed at start. dayjs format. Default: "DD-MM-YYYY". */
  dateFormat?: string;
  /** Fixed at start. Default: "12-hour". */
  timeFormat?: "12-hour" | "24-hour";
  /** Features to block. `onFeatureLocked` runs when the user tries one. */
  lockedFeatures?: LockableFeature[];

  onReady?: (handle: EditorHandle) => void;
  /** Runs on every edit. Serialization happens only if you call `getHTML`. */
  onChange?: (getHTML: () => string) => void;
  onSelectionChange?: (selection: EditorSelection) => void;
  onFocus?: () => void;
  onBlur?: () => void;
  onFeatureLocked?: (feature: LockableFeature) => void;

  /** Default: open http(s), mailto and tel links in a new tab. */
  onOpenLink?: (url: string) => void;
  /** Resolve with the link to insert, or undefined to cancel. */
  onCreateInternalLink?: (
    current?: EditorLink
  ) => Promise<EditorLink | undefined>;
  /**
   * The user asked to add a file. Store it, then call
   * `handle.insertAttachments()`. Without this, images are inlined in the
   * HTML and other files are ignored.
   */
  onPickAttachment?: (kind: AttachmentKind) => void;
  /** Files were pasted. Same default as `onPickAttachment`. */
  onPasteFiles?: (files: File[]) => void;
  onDownloadAttachment?: (attachment: EditorAttachment) => void;
  onPreviewAttachment?: (attachment: EditorAttachment) => void;
  /** Resolve with a data: URL (images) for an attachment stored by hash. */
  getAttachmentData?: (attachment: {
    hash: string;
    type: string;
  }) => Promise<string | undefined>;
  onCopy?: (text: string, html?: string) => void;
  /** Default: download the file in the browser. */
  onDownloadCsv?: (csv: string) => void;
};

export type EditorHandle = {
  getHTML(): string;
  getJSON(): Record<string, unknown>;
  getText(): string;
  /** Replaces the document. Does not trigger `onChange`. */
  setContent(html: string): void;
  isEmpty(): boolean;
  focus(position?: "start" | "end"): void;
  blur(): void;
  setEditable(editable: boolean): void;
  setTheme(theme: "light" | "dark" | EditorTheme): void;
  /** Runs any editor command by name. Returns false if it did not apply. */
  run(command: string, ...args: unknown[]): boolean;
  insertAttachments(...attachments: EditorAttachment[]): boolean;
  /** Updates attachments with this hash, e.g. their progress. */
  updateAttachment(hash: string, changes: Partial<EditorAttachment>): boolean;
  getStats(): EditorStats;
  getHeadings(): EditorHeading[];
  getSelection(): EditorSelection;
  /** The underlying Tiptap editor, for anything not covered here. */
  readonly tiptap: unknown;
};
