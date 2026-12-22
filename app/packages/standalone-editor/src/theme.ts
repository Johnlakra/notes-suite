/*
Part of a fork of the Notesnook project (https://notesnook.com/)
Copyright (C) 2023 Streetwriters (Private) Limited, and fork contributors.
Licensed under the GNU General Public License v3.0 or later. See LICENSE.
*/
import {
  ThemeDark,
  ThemeLight,
  themeToCSS,
  useThemeEngineStore,
  validateTheme,
  type ThemeDefinition
} from "@notesnook/theme";
import type { EditorTheme } from "./types";

const STYLE_ID = "notes-editor-theme";

export function resolveTheme(
  theme: "light" | "dark" | EditorTheme = "light"
): ThemeDefinition {
  if (theme === "light") return ThemeLight;
  if (theme === "dark") return ThemeDark;
  const definition = {
    ...theme,
    codeBlockCSS: theme.codeBlockCSS || resolveTheme(theme.colorScheme).codeBlockCSS
  } as unknown as ThemeDefinition;
  const result = validateTheme(definition);
  if (result.error) throw new Error(`Invalid theme: ${result.error}`);
  return definition;
}

/** Applies a theme to every editor on the page. */
export function applyTheme(theme?: "light" | "dark" | EditorTheme) {
  const definition = resolveTheme(theme);
  let style = document.getElementById(STYLE_ID);
  if (!style) {
    style = document.createElement("style");
    style.id = STYLE_ID;
    document.head.appendChild(style);
  }
  style.textContent = themeToCSS(definition);
  useThemeEngineStore.getState().setTheme(definition);
}

export const lightTheme = ThemeLight as unknown as EditorTheme;
export const darkTheme = ThemeDark as unknown as EditorTheme;
