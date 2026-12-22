# Likhta for Android and iOS

The React Native app. It is a modified version of [Notesnook](https://github.com/streetwriters/notesnook)
(GPL-3.0-or-later) with its own name, one self-hosted server, bundled themes and no paid plans.

## Settings

Edit `.env` before you build (`.env.public` for `npm run release-android`).

| Setting | What it is |
| --- | --- |
| `LIKHTA_SERVER_URL` | Address of your [Likhta server](../../../server/README.md). Users can also change it in Settings, Servers. |
| `LIKHTA_SOURCE_URL` | Where people can get the source code. The license requires this when you distribute the app. |
| `LIKHTA_PRIVACY_URL`, `LIKHTA_TERMS_URL`, `LIKHTA_HELP_URL`, `LIKHTA_SUPPORT_EMAIL` | Optional links. The app hides any that are empty. |

**Reaching a server on your computer:** a phone cannot open `localhost` on your computer. For an Android emulator
or a USB phone, run `adb reverse tcp:5264 tcp:5264`. The iOS simulator can use `localhost` directly. Release builds
only allow plain `http://` for `localhost` and `10.0.2.2` on Android, so use an `https://` address for everything else.

**App ID:** `com.likhta.notes`, with the iOS app group `group.com.likhta.notes`. For an iPhone, choose your own team in
Xcode under Signing & Capabilities for all three targets. The Android release build is signed with the shared debug
key; create your own key before you publish.

**Icons and themes:** `npm run icons` redraws every icon from the web app's `favicon.svg`. `npm run themes` copies the
themes from the web app.

**Links that open the app:** `likhta://app/open_note?id=…`, and the same with `open_notebook`, `open_tag`,
`open_color`, `open_reminder` and `new_reminder`.

## Build instructions

> **Before you start, it is recommended that you read [the contributing guidelines](/CONTRIBUTING.md).**

### Setting up the development environment

Requirements:

1. [Node.js](https://nodejs.org/en/download/) 20+ (the repo is pinned to Node `22.20.0` via Volta)
2. [git](https://git-scm.com/downloads)
3. `npm`
4. [React Native environment setup](https://reactnative.dev/docs/set-up-your-environment)

To run the app locally, first complete React Native native tooling setup:

1. Open [React Native environment setup](https://reactnative.dev/docs/set-up-your-environment)
2. Select `React Native CLI Quickstart`
3. Select your OS and target platform(s): iOS and/or Android
4. Follow the steps listed.

> Expo is not used in this project.

Open the monorepo:

```bash
cd notes-suite/app
```

Install dependencies and bootstrap the mobile workspace:

```bash
# this might take a while to complete
npm install
npm run bootstrap -- --scope=mobile
```

### Running the app on Android

[Set up an Android emulator from Android Studio](https://developer.android.com/studio/run/managing-avds) (or connect a physical device), then run:

```bash
npm run start:android
```

If you are using a physical device, enable [USB debugging](https://developer.android.com/studio/debug/dev-options).

### Running the app on iOS

Install CocoaPods dependencies first, then run the iOS app:

```bash
# this might take a while to complete
npm run prepare:ios

npm run start:ios
```

### Useful development commands

```bash
# start Metro only
npm run start:metro

# start Re.Pack bundler
npm run start:repack
```

## Developer guide

> The mobile app is a mixed TypeScript/JavaScript codebase.

### The tech stack

We try to keep the stack as lean as possible:

1. React Native `0.82`
2. React `19`
3. TypeScript + JavaScript
4. Zustand (state management)
5. Detox (end-to-end testing)
6. libsodium (encryption)

### Project structure

Top-level directories in `apps/mobile/`:

- `app/`: Main React Native app source (`components`, `common`, `hooks`, `navigation`, `screens`, `services`, `stores`, `utils`, etc.)
- `android/`: Android native project
- `ios/`: iOS native project
- `e2e/`: Detox test suite and config
- `patches/`: `patch-package` patches
- `scripts/`: Mobile-specific scripts

## Running E2E tests (Detox)

Detox device defaults in this repo:

- Android emulator: `Pixel_5_API_36`
- iOS simulator: `iPhone 17 Pro Max`

### Android

Build and run Android Detox tests:

```bash
npm run build:android
npm run test:android
```

For debug configuration:

```bash
npm run build:android:debug
npm run start:metro
npm run test:android:debug
```

### iOS

Build and run iOS Detox tests:

```bash
npm run build:ios
npm run test:ios
```

If simulator tooling is missing, install [AppleSimulatorUtils](https://github.com/wix/AppleSimulatorUtils):

```bash
brew tap wix/brew
brew install applesimutils
```

## Release commands

Android release helpers:

```bash
npm run release:android
npm run release:android:bundle
```
