import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  reporter: [
    ['list'],
    ['html', { outputFolder: 'playwright-report', open: 'never' }],
  ],
  use: {
    ...devices['Desktop Chrome'],
    timezoneId: 'Europe/Madrid',
    screenshot: 'on',
    baseURL: process.env.TURNIX_ADMIN_E2E_URL ?? 'http://127.0.0.1:8010',
  },
});
