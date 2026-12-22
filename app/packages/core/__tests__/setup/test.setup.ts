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

import "isomorphic-fetch";
import dotenv from "dotenv";
import { DOMParser } from "linkedom";
import WebSocket from "ws";
import { initLocaleSync } from "@notesnook/intl";

initLocaleSync({ systemLocale: "en" });

// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore
globalThis.DOMParser = DOMParser;
// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore
globalThis.WebSocket = WebSocket;
require("abortcontroller-polyfill/dist/polyfill-patch-fetch");
dotenv.config();

// Runs the tests in __e2e__ against a server at another address.
if (process.env.LIKHTA_SERVER) {
  const { hosts } = await import("../../src/utils/constants.ts");
  for (const host in hosts)
    hosts[host as keyof typeof hosts] = process.env.LIKHTA_SERVER;
}
