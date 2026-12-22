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
import { useCallback, useState } from "react";
import { Box, Button, Flex, Input, Text } from "@theme-ui/components";
import { CheckCircleOutline, Loading } from "../../../components/icons";
import { getPreviewColors, validateTheme } from "@notesnook/theme";
import { debounce, usePromise } from "@notesnook/common";
import { useStore as useThemeStore } from "../../../stores/theme-store";
import { getThemes, installTheme } from "../../../common/themes-router";
import { ThemeMetadata } from "@notesnook/themes-server";
import { ThemePreview } from "../../../components/theme-preview";
import { Loader } from "../../../components/loader";
import { showToast } from "../../../utils/toast";
import { showFilePicker, readFile } from "../../../utils/file-picker";
import { VirtualizedGrid } from "../../../components/virtualized-grid";
import { ThemeDetailsDialog } from "../../theme-details-dialog";
import { strings } from "@notesnook/intl";

const COLOR_SCHEMES = [
  { id: "all", title: strings.all() },
  { id: "dark", title: strings.dark() },
  { id: "light", title: strings.light() }
] as const;

export function ThemesSelector() {
  const [searchQuery, setSearchQuery] = useState<string>();
  const [colorScheme, setColorScheme] = useState<"all" | "dark" | "light">(
    "all"
  );

  const [isApplying, setIsApplying] = useState(false);
  const setCurrentTheme = useThemeStore((store) => store.setTheme);
  const darkTheme = useThemeStore((store) => store.darkTheme);
  const lightTheme = useThemeStore((store) => store.lightTheme);
  const isThemeCurrentlyApplied = useThemeStore(
    (store) => store.isThemeCurrentlyApplied
  );
  const themes = usePromise(() => getThemes(), []);
  const query = searchQuery?.trim().toLowerCase();
  const matches = (theme: ThemeMetadata) =>
    (colorScheme === "all" || theme.colorScheme === colorScheme) &&
    (!query ||
      [theme.name, theme.description, ...theme.authors.map((a) => a.name)].some(
        (text) => text?.toLowerCase().includes(query)
      ));

  const items = [
    {
      ...darkTheme,
      description: strings.defaultDarkThemeDesc(),
      previewColors: getPreviewColors(darkTheme)
    },
    {
      ...lightTheme,
      description: strings.defaultLightThemeDesc(),
      previewColors: getPreviewColors(lightTheme)
    },
    ...(themes.status === "fulfilled"
      ? themes.value.filter((theme) => !isThemeCurrentlyApplied(theme.id))
      : [])
  ].filter(matches);

  const setTheme = useCallback(
    async (theme: ThemeMetadata) => {
      if (isThemeCurrentlyApplied(theme.id)) return;
      setIsApplying(true);
      try {
        const fullTheme = await installTheme(theme.id);
        setCurrentTheme(fullTheme);
      } catch (e) {
        console.error(e);
        if (e instanceof Error)
          showToast(
            "error",
            `${strings.failedToInstallTheme()} ${strings.error()}: ` + e.message
          );
      } finally {
        setIsApplying(false);
      }
    },
    [isThemeCurrentlyApplied, setCurrentTheme]
  );

  return (
    <>
      <Input
        placeholder={strings.searchThemes()}
        sx={{ mt: 2 }}
        onChange={debounce((e) => setSearchQuery(e.target.value), 500)}
      />
      <Flex sx={{ justifyContent: "space-between", alignItems: "center" }}>
        <Flex sx={{ mt: 2, gap: 1 }}>
          {COLOR_SCHEMES.map((filter) => (
            <Button
              key={filter.id}
              variant="secondary"
              onClick={() => {
                setColorScheme(filter.id);
              }}
              sx={{
                borderRadius: 100,
                minWidth: 50,
                py: 1,
                px: 2,
                flexShrink: 0,
                bg: colorScheme === filter.id ? "shade" : "transparent",
                color: colorScheme === filter.id ? "accent" : "paragraph"
              }}
            >
              {filter.title}
            </Button>
          ))}
        </Flex>

        <Flex sx={{ mt: 2, gap: 1 }}>
          <Button
            variant="secondary"
            onClick={async () => {
              const [file] = await showFilePicker({
                acceptedFileTypes: "application/json"
              });
              if (!file) return;
              const theme = JSON.parse(await readFile(file));
              const { error } = validateTheme(theme);
              if (error) return showToast("error", error);

              if (
                await ThemeDetailsDialog.show({
                  theme: {
                    ...theme,
                    totalInstalls: 0,
                    previewColors: getPreviewColors(theme)
                  }
                })
              ) {
                setCurrentTheme(theme);
              }
            }}
            sx={{
              px: 3,
              flexShrink: 0
            }}
          >
            {strings.loadFromFile()}
          </Button>
        </Flex>
      </Flex>

      <Box
        sx={{
          mt: 2
        }}
      >
        {themes.status === "pending" ? (
          <Loader title={strings.loadingThemes()} />
        ) : (
          <VirtualizedGrid
            columns={2}
            items={items}
            getItemKey={(index) => items[index].id}
            estimatedSize={285}
            mode="dynamic"
            onEndReached={() => {}}
            renderItem={({ item: theme }) => (
              <ThemeItem
                key={theme.id}
                theme={theme}
                isApplied={isThemeCurrentlyApplied(theme.id)}
                isApplying={isApplying}
                setTheme={setTheme}
              />
            )}
          />
        )}
        {themes.status === "rejected" ? (
          <Text variant="error">{themes.reason.message}</Text>
        ) : null}
      </Box>
    </>
  );
}

type ThemeItemProps = {
  theme: ThemeMetadata;
  isApplied: boolean;
  isApplying: boolean;
  setTheme: (theme: ThemeMetadata) => Promise<void>;
};
function ThemeItem(props: ThemeItemProps) {
  const { theme, isApplied, isApplying, setTheme } = props;

  return (
    <Flex
      sx={{
        flexDirection: "column",
        flex: 1,
        cursor: "pointer",
        p: 2,
        border: "1px solid transparent",
        borderRadius: "default",
        ":hover": {
          bg: "background-secondary",
          border: "1px solid var(--border)",
          ".set-as-button": { visibility: "visible" }
        }
      }}
      onClick={async () => {
        if (await ThemeDetailsDialog.show({ theme })) {
          await setTheme(theme);
        }
      }}
    >
      <ThemePreview theme={theme} />
      <Text variant="title" sx={{ mt: 1 }}>
        {theme.name}
      </Text>
      <Text variant="body">{theme.authors[0].name}</Text>
      <Flex sx={{ justifyContent: "space-between", alignItems: "center" }}>
        <Text variant="subBody">
          {theme.colorScheme === "dark" ? strings.dark() : strings.light()}
          &nbsp;&nbsp;
          {theme.totalInstalls
            ? `${theme.totalInstalls} ${strings.installs()}`
            : ""}
        </Text>
        {isApplied ? (
          <CheckCircleOutline color="accent" size={20} />
        ) : (
          <Button
            className="set-as-button"
            variant="secondary"
            sx={{ visibility: "hidden", bg: "background" }}
            onClick={(e) => {
              e.stopPropagation();
              setTheme(theme);
            }}
            disabled={isApplying}
          >
            {isApplying ? (
              <Loading color="accent" size={18} />
            ) : theme.colorScheme === "dark" ? (
              strings.setAsDarkTheme()
            ) : (
              strings.setAsLightTheme()
            )}
          </Button>
        )}
      </Flex>
    </Flex>
  );
}
