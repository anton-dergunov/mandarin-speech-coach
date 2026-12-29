import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  // `npm run dev` beside `speech-coach serve`.
  server: { proxy: { "/api": "http://127.0.0.1:8530" } },
  test: { environment: "jsdom" },
});
