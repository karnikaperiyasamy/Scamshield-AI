import { defineConfig, devices } from '@playwright/test';

const singleOrigin = process.env.SINGLE_ORIGIN_E2E === '1';

export default defineConfig({
  testDir: './e2e',
  timeout: 45000,
  fullyParallel: false,
  retries: 0,
  use: {
    baseURL: singleOrigin ? 'http://127.0.0.1:8010' : 'http://127.0.0.1:5174',
    trace: 'on-first-retry',
  },
  webServer: singleOrigin
    ? [
        {
          command: '.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010',
          cwd: '../backend',
          url: 'http://127.0.0.1:8010/health',
          reuseExistingServer: false,
          timeout: 30000,
        },
      ]
    : [
        {
          command: '.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010',
          cwd: '../backend',
          url: 'http://127.0.0.1:8010/health',
          reuseExistingServer: false,
          timeout: 30000,
        },
        {
          command: 'npm run dev -- --host 127.0.0.1 --port 5174',
          env: {
            ...process.env,
            VITE_BACKEND_ORIGIN: 'http://127.0.0.1:8010',
          },
          url: 'http://127.0.0.1:5174',
          reuseExistingServer: false,
          timeout: 30000,
        },
      ],
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'], channel: 'chrome' },
    },
  ],
});
