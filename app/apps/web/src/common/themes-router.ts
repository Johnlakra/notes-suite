/*
This file is part of the Notesnook project (https://notesnook.com/)

Copyright (C) 2023 Streetwriters (Private) Limited

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
*/

import type { ThemeMetadata } from "@notesnook/themes-server";
import type { ThemeDefinition } from "@notesnook/theme";

// Themes ship with the app, in public/themes. `npm run themes` creates them from
// packages/design-system.
let catalog: Promise<ThemeMetadata[]> | undefined;

async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(`/themes/${path}.json`);
  if (!response.ok) throw new Error(`Could not load themes/${path}.json.`);
  return response.json();
}

export function getThemes() {
  catalog = catalog || getJSON<ThemeMetadata[]>("index");
  catalog.catch(() => (catalog = undefined));
  return catalog;
}

export function installTheme(id: string) {
  return getJSON<ThemeDefinition>(id);
}

/** Returns the newer version of an installed theme, if the app has one. */
export async function getThemeUpdate(theme: ThemeDefinition) {
  const latest = (await getThemes()).find((t) => t.id === theme.id);
  if (!latest || latest.version <= theme.version) return;
  return installTheme(theme.id);
}
