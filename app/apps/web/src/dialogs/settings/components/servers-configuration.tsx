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

import { Button, Flex } from "@theme-ui/components";
import { useState } from "react";
import { isServerCompatible } from "@notesnook/core";
import { strings } from "@notesnook/intl";
import { SERVER_URL } from "../../../common/brand";
import { TaskManager } from "../../../common/task-manager";
import Field from "../../../components/field";
import { ErrorText } from "../../../components/error-text";
import { HostId, HostIds, useStore } from "../../../stores/setting-store";
import { useStore as useUserStore } from "../../../stores/user-store";

type VersionResponse = { version: number; id: string; instance: string };

/** One Likhta server does everything, so there is one address to set. */
export function ServersConfiguration() {
  const isLoggedIn = useUserStore((store) => store.isLoggedIn);
  const saved = useStore((store) => store.serverUrls.API_HOST) || SERVER_URL;
  const [url, setUrl] = useState(saved);
  const [error, setError] = useState<string>();
  const [isChecking, setIsChecking] = useState(false);

  async function save() {
    setError(undefined);
    setIsChecking(true);
    try {
      const address = url.trim().replace(/\/+$/, "");
      const name = strings.syncServer();
      const server = await fetch(`${address}/version`)
        .then((r) => r.json() as Promise<VersionResponse>)
        .catch(() => undefined);
      if (!server) throw new Error(strings.couldNotConnectTo(name));
      if (server.id !== "likhta")
        throw new Error(strings.incorrectServerUrl(address, name));
      if (!isServerCompatible(server.version))
        throw new Error(strings.serverVersionMismatch(name, address));
      useStore
        .getState()
        .setServerUrls(
          Object.fromEntries(HostIds.map((id) => [id, address])) as Record<
            HostId,
            string
          >
        );
      await reload();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setIsChecking(false);
    }
  }

  return (
    <Flex sx={{ flexDirection: "column" }}>
      {isLoggedIn ? (
        <ErrorText
          error={strings.logoutToChangeServerUrls()}
          sx={{ mb: 2, mt: 0 }}
        />
      ) : null}
      <Field
        id="server-url"
        disabled={isLoggedIn}
        label={`${strings.syncServer()} URL`}
        helpText={strings.syncServerDesc()}
        placeholder="https://notes.example.com"
        validate={(text) => URL.canParse(text)}
        defaultValue={saved}
        onChange={(e) => setUrl(e.target.value)}
      />
      <ErrorText error={error} />
      <Flex sx={{ mt: 1, justifyContent: "end", gap: 1 }}>
        <Button
          variant="accent"
          disabled={isLoggedIn || isChecking || !URL.canParse(url)}
          onClick={save}
        >
          {strings.save()}
        </Button>
        <Button
          variant="errorSecondary"
          disabled={isLoggedIn || isChecking}
          onClick={() => {
            useStore.getState().setServerUrls();
            return reload();
          }}
        >
          {strings.reset()}
        </Button>
      </Flex>
    </Flex>
  );
}

function reload() {
  return TaskManager.startTask({
    type: "modal",
    title: strings.appWillReloadIn(3),
    subtitle: strings.changesReflectOnStart(),
    action: () =>
      new Promise<void>((resolve) =>
        setTimeout(() => {
          window.location.reload();
          resolve();
        }, 3000)
      )
  });
}
