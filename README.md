# Likhta

A private notes app: everything is encrypted on your device and synced through a
server you run yourself. Likhta is a modified version of
[Notesnook](https://github.com/streetwriters/notesnook).

| Folder | What it is |
| --- | --- |
| `app/apps/web` | Web app |
| `app/apps/mobile` | iOS and Android app (React Native). On Android, sign-up, writing notes and two-way sync with the web app have been tested. iOS has not been run yet. [How to build it](app/apps/mobile/README.md) |
| `server` | Accounts, sync and published notes. [How to run it](server/README.md) |
| `app/packages/standalone-editor` | The text editor, for use in any project. [Docs](app/packages/standalone-editor/README.md) |
| `app/packages/design-system` | Themes, colors, spacing and fonts. [Docs](app/packages/design-system/README.md) |
| `app/packages/*` | Code the apps share: notes database, encryption, editor, text |

The first commit is the unmodified Notesnook source. Every later commit is a change
made for Likhta.

## Start the web app

Needs Node 22.

```bash
cd app
npm ci --ignore-scripts
npm run bootstrap -- --scope=web
npm run start:web
```

Start the [server](server/README.md) too if you want accounts and sync. Without
it the app works on one device.

## Build it with your own addresses

```bash
cd app/apps/web
NN_SERVER_URL=https://notes.example.com npm run build   # result: build/
```

| Setting | Use |
| --- | --- |
| `NN_SERVER_URL` | Your server. Default: `http://localhost:5264` |
| `NN_SOURCE_URL` | Where people can get your source code. **Set this if you offer the app to others** |
| `NN_PRIVACY_URL`, `NN_TERMS_URL`, `NN_HELP_URL`, `NN_SUPPORT_EMAIL` | Links in Settings. Hidden when not set |

`src/common/brand.ts` holds the app's name. After changing `public/favicon.svg`,
run `npm run icons`.

## License

GPL-3.0-or-later. If you give the app to others, or let them download it, you
must also give them this source code under the same license, and keep the
copyright notices.
