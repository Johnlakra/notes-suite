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

import { extractHostname } from "./hostname.js";

const COMPATIBLE_SERVER_VERSION = 1;

export function isServerCompatible(version: number) {
  return COMPATIBLE_SERVER_VERSION === version;
}

// Likhta's server answers every one of these on a single address. Apps set the
// real address at startup with `db.host()`.
const DEFAULT_SERVER = "http://localhost:5264";

export const hosts = {
  API_HOST: DEFAULT_SERVER,
  AUTH_HOST: DEFAULT_SERVER,
  SSE_HOST: DEFAULT_SERVER,
  SUBSCRIPTIONS_HOST: DEFAULT_SERVER,
  ISSUES_HOST: DEFAULT_SERVER,
  MONOGRAPH_HOST: DEFAULT_SERVER,
  NOTESNOOK_HOST: DEFAULT_SERVER
};

export default hosts;

export const getServerNameFromHost = (host: string) =>
  Object.values(hosts).some((url) => extractHostname(url) === host)
    ? "Likhta Server"
    : undefined;
