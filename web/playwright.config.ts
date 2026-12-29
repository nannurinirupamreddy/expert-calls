import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:8765",
    launchOptions: process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {},
  },
  webServer: {
    command: "cd .. && env -u ANTHROPIC_API_KEY python3 -m uvicorn callintel.web:app --port 8765",
    url: "http://127.0.0.1:8765/api/calls",
    reuseExistingServer: false,
  },
});
