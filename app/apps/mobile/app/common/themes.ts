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

// Themes ship with the app. `npm run themes` copies them from the web app and
// writes this file.
const loaders: Record<string, () => unknown> = {
  arborleaf: () => require("../assets/themes/arborleaf.json"),
  blueberry: () => require("../assets/themes/blueberry.json"),
  "bumble-dark": () => require("../assets/themes/bumble-dark.json"),
  "bureau-dark": () => require("../assets/themes/bureau-dark.json"),
  "bureau-light": () => require("../assets/themes/bureau-light.json"),
  "caramel-macchiato": () => require("../assets/themes/caramel-macchiato.json"),
  "catppuccin-latte-mauve": () =>
    require("../assets/themes/catppuccin-latte-mauve.json"),
  "catppuccin-latte-peach": () =>
    require("../assets/themes/catppuccin-latte-peach.json"),
  "catppuccin-latte-sky": () =>
    require("../assets/themes/catppuccin-latte-sky.json"),
  "catppuccin-mocha-blue": () =>
    require("../assets/themes/catppuccin-mocha-blue.json"),
  "catppuccin-mocha-green": () =>
    require("../assets/themes/catppuccin-mocha-green.json"),
  "catppuccin-mocha-mauve": () =>
    require("../assets/themes/catppuccin-mocha-mauve.json"),
  "catppuccin-mocha-peach": () =>
    require("../assets/themes/catppuccin-mocha-peach.json"),
  "catppuccin-mocha-red": () =>
    require("../assets/themes/catppuccin-mocha-red.json"),
  "catppuccin-mocha-sky": () =>
    require("../assets/themes/catppuccin-mocha-sky.json"),
  cloud: () => require("../assets/themes/cloud.json"),
  corretto: () => require("../assets/themes/corretto.json"),
  "crimson-carbon": () => require("../assets/themes/crimson-carbon.json"),
  "cybernetic-punk": () => require("../assets/themes/cybernetic-punk.json"),
  "dark-and-light": () => require("../assets/themes/dark-and-light.json"),
  "dark-mint": () => require("../assets/themes/dark-mint.json"),
  "deepseek-dark": () => require("../assets/themes/deepseek-dark.json"),
  "deepseek-white": () => require("../assets/themes/deepseek-white.json"),
  "default-blue": () => require("../assets/themes/default-blue.json"),
  "default-dark": () => require("../assets/themes/default-dark.json"),
  "default-light": () => require("../assets/themes/default-light.json"),
  "default-pitch-black": () =>
    require("../assets/themes/default-pitch-black.json"),
  dracula: () => require("../assets/themes/dracula.json"),
  "dracula-purple": () => require("../assets/themes/dracula-purple.json"),
  duotone_snow_desktop: () =>
    require("../assets/themes/duotone_snow_desktop.json"),
  duotone_snow_mobile: () =>
    require("../assets/themes/duotone_snow_mobile.json"),
  "ember-light": () => require("../assets/themes/ember-light.json"),
  "ember-soft": () => require("../assets/themes/ember-soft.json"),
  embers: () => require("../assets/themes/embers.json"),
  "everforest-dark": () => require("../assets/themes/everforest-dark.json"),
  "everforest-light": () => require("../assets/themes/everforest-light.json"),
  "fairy-forest-dark": () => require("../assets/themes/fairy-forest-dark.json"),
  "fairy-forest-light": () =>
    require("../assets/themes/fairy-forest-light.json"),
  "flexoki-dark": () => require("../assets/themes/flexoki-dark.json"),
  "flexoki-dark-blue": () => require("../assets/themes/flexoki-dark-blue.json"),
  "flexoki-light": () => require("../assets/themes/flexoki-light.json"),
  "flexoki-light-blue": () =>
    require("../assets/themes/flexoki-light-blue.json"),
  "forevernote-dark": () => require("../assets/themes/forevernote-dark.json"),
  "fouces-fox": () => require("../assets/themes/fouces-fox.json"),
  "gnm-dark-blue": () => require("../assets/themes/gnm-dark-blue.json"),
  "green-glow": () => require("../assets/themes/green-glow.json"),
  "gruvbox-dark": () => require("../assets/themes/gruvbox-dark.json"),
  "gruvbox-light": () => require("../assets/themes/gruvbox-light.json"),
  "gruvbox-material-dark": () =>
    require("../assets/themes/gruvbox-material-dark.json"),
  "gruvbox-material-light": () =>
    require("../assets/themes/gruvbox-material-light.json"),
  "holo-blue": () => require("../assets/themes/holo-blue.json"),
  "hot-rod-dark": () => require("../assets/themes/hot-rod-dark.json"),
  kale: () => require("../assets/themes/kale.json"),
  "kam-superuser-dark": () =>
    require("../assets/themes/kam-superuser-dark.json"),
  "kam-superuser-darker": () =>
    require("../assets/themes/kam-superuser-darker.json"),
  "kanagawa-dark": () => require("../assets/themes/kanagawa-dark.json"),
  languid: () => require("../assets/themes/languid.json"),
  lavender: () => require("../assets/themes/lavender.json"),
  "light-and-dark": () => require("../assets/themes/light-and-dark.json"),
  "light-orange": () => require("../assets/themes/light-orange.json"),
  "light-red": () => require("../assets/themes/light-red.json"),
  limitless: () => require("../assets/themes/limitless.json"),
  lovelacecold: () => require("../assets/themes/lovelacecold.json"),
  midnight: () => require("../assets/themes/midnight.json"),
  "milky-way": () => require("../assets/themes/milky-way.json"),
  minty: () => require("../assets/themes/minty.json"),
  monokai: () => require("../assets/themes/monokai.json"),
  moonstone: () => require("../assets/themes/moonstone.json"),
  "mystic-dawn": () => require("../assets/themes/mystic-dawn.json"),
  "mystic-night": () => require("../assets/themes/mystic-night.json"),
  "nanab-berry": () => require("../assets/themes/nanab-berry.json"),
  nocturne: () => require("../assets/themes/nocturne.json"),
  nord: () => require("../assets/themes/nord.json"),
  orange: () => require("../assets/themes/orange.json"),
  penumbra: () => require("../assets/themes/penumbra.json"),
  "proton-carbon": () => require("../assets/themes/proton-carbon.json"),
  "proton-monokai": () => require("../assets/themes/proton-monokai.json"),
  "proton-snow": () => require("../assets/themes/proton-snow.json"),
  raspberry: () => require("../assets/themes/raspberry.json"),
  "rose-pine-dawn": () => require("../assets/themes/rose-pine-dawn.json"),
  "rose-pine-rose": () => require("../assets/themes/rose-pine-rose.json"),
  "slate-stone": () => require("../assets/themes/slate-stone.json"),
  "solarized-dark": () => require("../assets/themes/solarized-dark.json"),
  "solarized-light": () => require("../assets/themes/solarized-light.json"),
  strawberry: () => require("../assets/themes/strawberry.json"),
  "study-beast": () => require("../assets/themes/study-beast.json"),
  sweetpink: () => require("../assets/themes/sweetpink.json"),
  tangerine: () => require("../assets/themes/tangerine.json"),
  "tiniri-dark": () => require("../assets/themes/tiniri-dark.json"),
  "tiniri-light": () => require("../assets/themes/tiniri-light.json"),
  "tokyonight-dark": () => require("../assets/themes/tokyonight-dark.json"),
  "tokyonight-day": () => require("../assets/themes/tokyonight-day.json"),
  "tokyonight-light": () => require("../assets/themes/tokyonight-light.json"),
  "tokyonight-moon": () => require("../assets/themes/tokyonight-moon.json"),
  "tundra-green-dark": () => require("../assets/themes/tundra-green-dark.json"),
  "tundra-green-light": () =>
    require("../assets/themes/tundra-green-light.json"),
  umbra: () => require("../assets/themes/umbra.json"),
  "vanilla-latte": () => require("../assets/themes/vanilla-latte.json")
};

export function getThemes(): ThemeMetadata[] {
  return require("../assets/themes/index.json");
}

export function installTheme(id: string) {
  return loaders[id]?.() as ThemeDefinition | undefined;
}

/** Returns the newer version of an installed theme, if the app has one. */
export function getThemeUpdate(theme: ThemeDefinition) {
  const latest = getThemes().find((t) => t.id === theme.id);
  if (!latest || latest.version <= theme.version) return;
  return installTheme(theme.id);
}
