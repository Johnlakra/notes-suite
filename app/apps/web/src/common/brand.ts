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

/**
 * Everything that identifies this app. Set the links with these variables when
 * you build; screens hide a link that is not set.
 */
export const APP_NAME = "Likhta";

const env = import.meta.env as Record<string, string | undefined>;
/** GPL-3.0 requires offering the source code of the version you publish. */
export const SOURCE_URL = env.NN_SOURCE_URL;
export const PRIVACY_URL = env.NN_PRIVACY_URL;
export const TERMS_URL = env.NN_TERMS_URL;
export const HELP_URL = env.NN_HELP_URL;
export const SUPPORT_EMAIL = env.NN_SUPPORT_EMAIL;

/** Likhta is a modified version of this project. Keep this credit. */
export const UPSTREAM_URL = "https://github.com/streetwriters/notesnook";
export const LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.html";

/** The self-hosted server. One address serves everything. */
export const SERVER_URL = env.NN_SERVER_URL || "http://localhost:5264";
