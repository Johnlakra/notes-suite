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
import Config from "react-native-config";

/**
 * Everything that identifies this app. Set the links in `.env` before you build;
 * screens hide a link that is not set.
 */
export const APP_NAME = "Likhta";

const env = Config as Record<string, string | undefined>;
const read = (name: string) => env[name]?.trim() || undefined;

/** GPL-3.0 requires offering the source code of the version you publish. */
export const SOURCE_URL = read("LIKHTA_SOURCE_URL");
export const PRIVACY_URL = read("LIKHTA_PRIVACY_URL");
export const TERMS_URL = read("LIKHTA_TERMS_URL");
export const HELP_URL = read("LIKHTA_HELP_URL");
export const SUPPORT_EMAIL = read("LIKHTA_SUPPORT_EMAIL");

/** Likhta is a modified version of this project. Keep this credit. */
export const UPSTREAM_URL = "https://github.com/streetwriters/notesnook";

/** The self-hosted server. One address serves everything. */
export const SERVER_URL = (
  read("LIKHTA_SERVER_URL") || "http://localhost:5264"
).replace(/\/+$/, "");

/** Links that open a screen in this app, for example from a widget. */
export const APP_LINK = "likhta://app";
