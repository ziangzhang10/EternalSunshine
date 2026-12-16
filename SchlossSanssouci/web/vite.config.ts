import { tmpdir } from "node:os";
import { resolve } from "node:path";
import { defineConfig } from "vite";

export default defineConfig({
  base: "/EternalSunshine/SchlossSanssouci/",
  cacheDir: resolve(tmpdir(), "eternalsunshine-vite-cache"),
  server: {
    host: "127.0.0.1",
    port: 4173,
    strictPort: true,
  },
  preview: {
    host: "127.0.0.1",
    port: 4174,
    strictPort: true,
  },
});
