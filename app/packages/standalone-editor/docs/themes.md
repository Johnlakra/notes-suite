# Themes

`theme` takes `"light"`, `"dark"` or a theme object. The
[design system](../../design-system/README.md) has 98 ready-made themes.

```js
import nord from "../design-system/themes/nord/full.json";
editor.setTheme(nord);
```

Use `full.json`: it includes the code block colors. An invalid theme throws an
error naming the missing or wrong colors.

The editor uses the scopes `editor`, `editorToolbar` and `base`. Style your own
parts of the page to match with the CSS variables it defines:

```html
<aside class="theme-scope-navigationMenu"
       style="background: var(--background); color: var(--paragraph)">
```

Fonts: Hack and Noto Serif are included. The interface asks for Inter and falls
back to system fonts, so load Inter from the design system for an exact match.
