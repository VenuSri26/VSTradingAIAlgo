import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [
    react(),
    {
      name: "strategy-static-entry",
      enforce: "post",
      apply: "build",
      generateBundle(_, bundle) {
        // The local static server supports directory indexes but has no SPA fallback.
        const index = bundle["index.html"];
        if (index?.type !== "asset") this.error("Missing dashboard HTML");
        this.emitFile({type: "asset", fileName: "strategy/index.html", source: index.source});
      },
    },
  ],
});
