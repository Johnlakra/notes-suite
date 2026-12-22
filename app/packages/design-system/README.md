# Design system

Everything visual in the app: 98 themes, the design tokens, component styles and
fonts, in formats any platform can read.

| Folder | Contents |
| --- | --- |
| `themes/` | One folder per theme, and `index.json` listing them all with preview colors |
| `tokens/tokens.json` | Spacing, sizes, corners, fonts, shadows and default colors |
| `tokens/tokens.css` | The same as CSS variables, without the colors |
| `tokens/components.json` | Styles of every button, input and text variant |
| `fonts/` | Inter (interface), Hack (code), Noto Serif (serif text) |
| `schema/` | JSON schema for checking a theme in your code editor |

Guides: [colors and themes](docs/themes.md) · [tokens and components](docs/tokens.md) ·
[theme catalog](docs/catalog.md)

## Files in a theme

| File | Use |
| --- | --- |
| `theme.json` | The original. **Edit this one.** |
| `code-block.css` | Syntax colors. Some themes have none and use the default. |
| `full.json` | Generated. Both of the above in one file, for the app and the editor. |
| `variables.css` | Generated. Every color as a CSS variable. |

## Quick start (web)

```html
<link rel="stylesheet" href="tokens/tokens.css" />
<link rel="stylesheet" href="themes/nord/variables.css" />

<body class="theme-scope-base" data-theme="dark"
      style="background: var(--background); color: var(--paragraph)">
  <nav class="theme-scope-navigationMenu">...</nav>
</body>
```

## Quick start (Flutter and native)

Read `tokens/tokens.json` and a theme's `full.json`. Colors are `#RGB`, `#RRGGBB`
or `#RRGGBBAA`. **The transparency comes last**, while Flutter and Android expect
it first, so move it when you convert.

## Rebuild

After changing a theme, run `npm run build`. It needs `../theme` to be built, and
reports any invalid theme.

## License

The design system is GPL-3.0-or-later, from Notesnook. Themes were made by many
authors and each names its own license in `theme.json`; the
[catalog](docs/catalog.md) lists them. Keep the author and license fields when you
ship a theme. The fonts have their own open licenses: Inter and Noto Serif use the
SIL Open Font License, and Hack uses the MIT and Bitstream Vera licenses.
