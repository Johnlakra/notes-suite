import inject from "@rollup/plugin-inject";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";

const target = process.env.TARGET || "webview";

/** Every supported browser reads woff2, so older font formats are dropped. */
const woff2Only = (): Plugin => ({
  name: "woff2-only",
  enforce: "pre",
  transform(code, id) {
    if (!/\.css$/.test(id)) return;
    // the serif font rules also carry comments and a stray trailing comma
    return code.replace(/@font-face\s*{[^}]*}/g, (rule) =>
      rule
        .replace(/\/\*[\s\S]*?\*\//g, "")
        .replace(
          /,\s*url\([^)]+\.(?:woff|ttf)["']?\)\s*format\([^)]+\)/g,
          ""
        )
        .replace(/,(\s*[;}])/g, "$1")
    );
  }
});

export default defineConfig({
  plugins: [
    woff2Only(),
    react(),
    // shared packages use Node's Buffer; this bundles it without adding a
    // global to the host page
    {
      ...inject({
        include: /\.(m?js|tsx?)$/,
        exclude: /node_modules\/buffer\//,
        Buffer: ["buffer/", "Buffer"]
      }),
      enforce: "post"
    },
    ...(target === "webview" ? [viteSingleFile()] : [])
  ],
  define: { "process.env.NODE_ENV": JSON.stringify("production") },
  resolve: {
    alias: { "buffer/": fileURLToPath(new URL("node_modules/buffer/index.js", import.meta.url)) },
    dedupe: [
      "react",
      "react-dom",
      "@emotion/react",
      "@theme-ui/core",
      "@theme-ui/components",
      "@mdi/js",
      "@mdi/react",
      "react-modal",
      "zustand",
      "katex"
    ]
  },
  build: {
    target: "es2020",
    outDir: `dist/${target}`,
    emptyOutDir: true,
    chunkSizeWarningLimit: 20000,
    ...(target === "lib" && {
      lib: { entry: "src/index.ts", formats: ["es"], fileName: "index" },
      rollupOptions: {
        external: ["react", "react-dom", "react-dom/client", "react/jsx-runtime"],
        output: { chunkFileNames: "chunks/[name]-[hash].js", assetFileNames: "[name][extname]" }
      }
    }),
    ...(target === "standalone" && {
      lib: {
        entry: "src/index.ts",
        name: "NotesEditor",
        formats: ["iife"],
        fileName: () => "notes-editor.js"
      },
      rollupOptions: {
        output: { inlineDynamicImports: true, assetFileNames: "notes-editor[extname]" }
      }
    })
  }
});
