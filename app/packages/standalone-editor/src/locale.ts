/*
Part of a fork of the Notesnook project (https://notesnook.com/)
Copyright (C) 2023 Streetwriters (Private) Limited, and fork contributors.
Licensed under the GNU General Public License v3.0 or later. See LICENSE.
*/
import { initLocale } from "@notesnook/intl";

let pending: Promise<unknown> | undefined;
let loaded = false;

export const isLocaleLoaded = () => loaded;

/** The first editor on the page decides the language. */
export function loadLocale(locale = "en") {
  pending ??= initLocale({
    getSavedLocale: () => locale,
    systemLocale: locale
  }).then(() => {
    loaded = true;
  });
  return pending;
}
