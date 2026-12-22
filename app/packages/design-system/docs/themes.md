# Colors and themes

A theme answers three questions for every color: **where** it is (scope), **what
state** it is in (variant), and **which part** it paints (color).

## Scopes: where

Only `base` is required. The others override it for one part of the app.

| Scope | Part of the app |
| --- | --- |
| `base` | Everything, unless overridden |
| `titleBar` | Window title bar (desktop and web) |
| `statusBar` | Status bar |
| `navigationMenu` | Side menu |
| `list` | List of notes, notebooks and tags |
| `editor` | The writing area |
| `editorToolbar` | The editor's toolbar |
| `editorSidebar` | Panels beside the editor |
| `dialog` | Dialogs |
| `contextMenu` | Right-click menus (desktop and web) |
| `sheet` | Bottom sheets (mobile) |

## Variants: what state

| Variant | Used for |
| --- | --- |
| `primary` | Normal content |
| `secondary` | Less important text, and raised surfaces such as cards and inputs |
| `disabled` | Things that can't be used |
| `selected` | The current item |
| `error`, `success` | Problems and confirmations |

## Colors: which part

| Color | Paints | Transparency |
| --- | --- | --- |
| `accent` | Main buttons, links, active items | no |
| `accentForeground` | Text and icons on the accent color | no |
| `heading` | Titles | no |
| `paragraph` | Text | no |
| `icon` | Icons | no |
| `background` | Surfaces | yes |
| `hover` | Surface under the pointer | yes |
| `border` | Outlines of inputs and cards | no |
| `separator` | Lines between areas | no |
| `placeholder` | Hint text | yes |
| `backdrop` | Layer behind dialogs | yes |

`shade` is the accent color at 10% opacity. It is always calculated, so don't set
it. `textSelection` is no longer used.

## How a color is found

The first match wins:

1. this theme, this scope
2. this theme, `base`
3. the default light or dark theme, this scope
4. the default light or dark theme, `base`

## CSS variable names

`--{color}` for the primary variant and `--{color}-{variant}` for the rest, such as
`--background` and `--background-secondary`. They exist inside an element with the
class `theme-scope-{scope}`.

Nine fixed colors, the same in every theme, are used for tags and highlights: red,
orange, yellow, green, blue, purple, gray, black and white.

## Make a theme

1. Copy `themes/default-light` or `themes/default-dark` to a new folder.
2. In `theme.json`, change `id` (lowercase letters, numbers, `-` and `_`), `name`,
   `authors`, `description` and `license`.
3. Set all 11 colors for all 6 variants in `base`.
4. Add other scopes only where they should differ.
5. Run `npm run build`. It names any color that is missing or wrong.

Check that `paragraph` on `background` has a contrast of at least 4.5 to 1, and the
same for `accentForeground` on `accent`.
