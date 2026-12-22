/*
This file is part of Likhta, a fork of the Notesnook project

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
*/

// Needs a running Likhta server on http://localhost:5264. Makes its own accounts.
// IS_E2E=true npx vitest run __e2e__/likhta-server.test.ts

import { test, expect } from "vitest";
import { databaseTest, delay } from "../__tests__/utils/index.ts";
import hosts from "../src/utils/constants.ts";
import http from "../src/utils/http.ts";
import { EVENTS } from "../src/common.ts";
import * as openpgp from "../../../apps/web/node_modules/openpgp/dist/node/openpgp.mjs";

const TIMEOUT = 60_000;
const newEmail = () =>
  `test-${Date.now()}-${Math.random().toString(36).slice(2)}@example.com`;

async function login(email: string, password: string) {
  const db = await databaseTest();
  await db.user.authenticateEmail(email);
  await db.user.authenticatePassword(email, password);
  return db;
}

// The tests' storage can't make PGP keys. This is what the web app does.
function usePGP(storage: any) {
  storage.generatePGPKeyPair = () =>
    openpgp.generateKey({ userIDs: [{ name: "Test", email: "a@b.cd" }] });
  storage.decryptPGPMessage = async (armoredKey: string, text: string) => {
    const { data } = await openpgp.decrypt({
      message: await openpgp.readMessage({ armoredMessage: text }),
      decryptionKeys: await openpgp.readPrivateKey({ armoredKey })
    });
    return data;
  };
}

async function twoDevices() {
  const email = newEmail();
  const a = await databaseTest();
  await a.user.signup(email, "password");
  return { email, a, b: await login(email, "password") };
}

test("notes, notebooks and tags reach the other device", async () => {
  const { a, b } = await twoDevices();
  const id = await a.notes.add({
    title: "Hello",
    content: { type: "tiptap", data: "<p>नमस्ते 🌍</p>" }
  });
  const notebook = await a.notebooks.add({ title: "Work" });
  await a.notes.addToNotebook(notebook, id);
  await a.sync({ type: "full" });
  await b.sync({ type: "full" });

  const note = await b.notes.note(id);
  expect(note?.title).toBe("Hello");
  expect((await b.content.get(note!.contentId!))?.data).toContain("नमस्ते 🌍");
  expect(await b.relations.from({ type: "notebook", id: notebook }, "note").count()).toBe(1);

  await b.notes.add({ id, title: "Changed on B" });
  await b.sync({ type: "full" });
  await a.sync({ type: "full" });
  expect((await a.notes.note(id))?.title).toBe("Changed on B");
}, TIMEOUT);

test("more notes than fit in one message all arrive", async () => {
  const { a, b } = await twoDevices();
  for (let i = 0; i < 350; ++i) await a.notes.add({ title: `Note ${i}` });
  await a.sync({ type: "full" });
  await b.sync({ type: "full" });
  expect(await b.notes.all.count()).toBe(350);
}, TIMEOUT);

test("the other device is told about a change", async () => {
  const { a, b } = await twoDevices();
  await b.sync({ type: "full" });
  const told = new Promise((resolve) =>
    b.eventManager.subscribe(EVENTS.databaseSyncRequested, () => resolve(true))
  );
  await a.notes.add({ title: "Live" });
  await a.sync({ type: "full" });
  expect(await Promise.race([told, delay(5000)])).toBe(true);
}, TIMEOUT);

test("a new password keeps every note and replaces the old password", async () => {
  const { email, a } = await twoDevices();
  const id = await a.notes.add({ title: "Before" });
  await a.sync({ type: "full" });
  await a.user.changePassword("password", "new password");
  await expect(login(email, "password")).rejects.toThrow("Password is incorrect.");
  const c = await login(email, "new password");
  await c.sync({ type: "full" });
  expect((await c.notes.note(id))?.title).toBe("Before");
}, TIMEOUT);

test("a device with the old password can't add keys", async () => {
  const { a, b } = await twoDevices();
  await a.user.changePassword("password", "new password");
  const token = await b.tokenManager.getAccessToken();
  await expect(
    http.post.json(`${hosts.API_HOST}/users/keys?revision=1`, {}, token)
  ).rejects.toMatchObject({ code: "password_changed" });
}, TIMEOUT);

test("a published note is public until it is unpublished", async () => {
  const { a, b } = await twoDevices();
  const id = await a.notes.add({
    title: "Public",
    content: { type: "tiptap", data: "<p>Read me</p>" }
  });
  await a.monographs.publish(id, "Public");
  const { publishUrl } = await a.monographs.metadata(id);
  expect(await (await fetch(publishUrl)).text()).toContain("Read me");
  expect((await a.monographs.metadata(id)).analytics.totalViews).toBe(1);
  await b.sync({ type: "full" });
  expect(b.monographs.isPublished(id)).toBe(true);

  await a.monographs.unpublish(id);
  expect((await fetch(publishUrl)).status).toBe(404);
  await b.sync({ type: "full" });
  expect(b.monographs.isPublished(id)).toBe(false);
}, TIMEOUT);

test("a note sent to the inbox arrives", async () => {
  const { a } = await twoDevices();
  usePGP(a.storage());
  await a.user.getInboxKeys();
  await a.user.fetchUser();
  await a.inboxApiKeys.create("test", -1);
  const [{ key }] = (await a.inboxApiKeys.get())!;
  const response = await fetch(`${hosts.API_HOST}/inbox`, {
    method: "POST",
    headers: { Authorization: key, "Content-Type": "application/json" },
    body: JSON.stringify({
      title: "From outside",
      type: "note",
      source: "test",
      version: 1,
      content: { type: "html", data: "<p>Hi</p>" }
    })
  });
  expect(await response.json()).toEqual({ success: true });
  await a.sync({ type: "full" });
  expect((await a.notes.all.items()).map((n) => n.title)).toContain("From outside");
}, TIMEOUT);

test("logging out ends the session at once", async () => {
  const { a } = await twoDevices();
  const token = await a.tokenManager.getAccessToken();
  await a.user.logout();
  const response = await fetch(`${hosts.API_HOST}/users`, {
    headers: { Authorization: `Bearer ${token}` }
  });
  expect(response.status).toBe(401);
}, TIMEOUT);

test("makes the account that the original tests use", async () => {
  const file = process.env.LIKHTA_E2E_ACCOUNT;
  if (!file) return;
  const { authenticator } = await import("otplib");
  const { writeFileSync } = await import("node:fs");
  const email = newEmail();
  const db = await databaseTest();
  await db.user.signup(email, "password");
  const { sharedKey } = await db.mfa.setup("app");
  await db.mfa.enable("app", authenticator.generate(sharedKey));
  const hashed = await db.storage().hash("password", email);
  writeFileSync(
    file,
    `USER_EMAIL=${email}\nUSER_PASSWORD=password\nUSER_HASHED_PASSWORD='${hashed}'\nUSER_TOTP_SECRET=${sharedKey}\n`
  );
}, TIMEOUT);
