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
import { isServerCompatible } from "@notesnook/core";
import { strings } from "@notesnook/intl";
import { useThemeColors } from "@notesnook/theme";
import React, { useState } from "react";
import { View } from "react-native";
import { SERVER_URL } from "../../common/brand";
import { presentDialog } from "../../components/dialog/functions";
import { Button } from "../../components/ui/button";
import Input from "../../components/ui/input";
import { Notice } from "../../components/ui/notice";
import Paragraph from "../../components/ui/typography/paragraph";
import SettingsService from "../../services/settings";
import { HostId, HostIds } from "../../stores/use-setting-store";
import { useUserStore } from "../../stores/use-user-store";
import { DefaultAppStyles } from "../../utils/styles";

type VersionResponse = { version: number; id: string; instance: string };

/** One Likhta server does everything, so there is one address to set. */
export function ServersConfiguration() {
  const { colors } = useThemeColors();
  const isLoggedIn = useUserStore((state) => !!state.user);
  const [url, setUrl] = useState(
    SettingsService.getProperty("serverUrls")?.API_HOST || SERVER_URL
  );
  const [error, setError] = useState<string>();
  const [checking, setChecking] = useState(false);

  async function save() {
    setError(undefined);
    setChecking(true);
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
      SettingsService.setProperty(
        "serverUrls",
        Object.fromEntries(HostIds.map((id) => [id, address])) as Record<
          HostId,
          string
        >
      );
      presentDialog({
        title: strings.serverUrlChanged(),
        paragraph: strings.restartAppToTakeEffect(),
        negativeText: strings.done()
      });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setChecking(false);
    }
  }

  return (
    <View
      style={{
        paddingHorizontal: DefaultAppStyles.GAP,
        gap: DefaultAppStyles.GAP_VERTICAL,
        marginTop: DefaultAppStyles.GAP_VERTICAL
      }}
    >
      {isLoggedIn ? (
        <Notice text={strings.logoutToChangeServerUrls()} type="alert" />
      ) : null}
      <Input
        testID="server-url"
        editable={!isLoggedIn}
        placeholder="https://notes.example.com"
        validationType="url"
        autoCapitalize="none"
        autoCorrect={false}
        keyboardType="url"
        defaultValue={url}
        errorMessage={strings.enterValidUrl()}
        onChangeText={setUrl}
      />
      {error ? (
        <Paragraph color={colors.error.paragraph}>{error}</Paragraph>
      ) : null}
      <Button
        type="accent"
        width="100%"
        disabled={isLoggedIn || checking}
        loading={checking}
        onPress={save}
        title={strings.save()}
      />
      <Button
        type="error"
        width="100%"
        disabled={isLoggedIn || checking}
        title={strings.resetServerUrls()}
        onPress={() => {
          SettingsService.setProperty("serverUrls", undefined);
          presentDialog({
            title: strings.serverUrlsReset(),
            paragraph: strings.restartAppToTakeEffect(),
            negativeText: strings.done()
          });
        }}
      />
    </View>
  );
}
