/// <reference types="vitest/config" />
import path from "path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// https://vite.dev/config/
export default defineConfig({
  server: {
    port: 3000,
    // No "host" option: the dev server stays on localhost until the app has authentication
  },
  plugins: [
    react({
      babel: {
        plugins: [["babel-plugin-react-compiler"]],
      },
    }),
    tailwindcss(),
  ],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  test: {
    // Unit tests only: e2e/ holds the Playwright tests, run by `npm run test:e2e`
    include: ["src/**/*.test.{ts,tsx}"],
    // A fake browser (window, document, DOM) so components render without a real one
    environment: "jsdom",
    // Runs before each test file: network guard, jest-dom matchers, DOM cleanup
    setupFiles: ["./src/test/setup.ts"],
  },
});
