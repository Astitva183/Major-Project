import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    fs: {
      allow: [
        ".",
        "../docs/scibs_dev/comparison.svg",
        "../docs/scibs_dev/curves.svg",
      ],
    },
  },
});
