import { expect, test } from '@playwright/test';

test.describe('ScamShield AI Module 01 End-to-End', () => {
  test('Guest flow, guest-to-register save confirmation, cloud history, feedback, profile, and logout', async ({
    page,
  }) => {
    const uniqueEmail = `e2e.${Date.now()}@example.com`;

    // 1. Landing page -> Message Safety as Guest
    await page.goto('/');
    await expect(
      page.getByRole('heading', { name: /Think Before You Trust\. Stay Ahead of Scams\./i })
    ).toBeVisible();
    await page.getByRole('link', { name: /Start Protecting Yourself/i }).click();

    // 2. Guest analyzes a scam message against live FastAPI backend
    await page.getByLabel(/Message Category/i).selectOption('Bank Alert');
    await page
      .getByLabel(/Suspicious Message Content/i)
      .fill(
        'URGENT: Your SBI KYC is expired. Share OTP 482910 at http://sbi-kyc-update.xyz immediately.'
      );
    await page.getByRole('button', { name: /Analyze Message/i }).click();

    await expect(page.getByText('HIGH RISK', { exact: true })).toBeVisible({ timeout: 15000 });
    await expect(page.getByText(/Plain-Language Explanation/i)).toBeVisible();

    // 3. Guest clicks Save Analysis -> preserves analysis and goes to Register
    await page.getByRole('button', { name: /Save Analysis/i }).click();
    await expect(
      page.getByRole('dialog', { name: /Sign in or Register to Save Analysis/i })
    ).toBeVisible();
    await page.getByRole('button', { name: /Register & Save/i }).click();

    // 4. Register account
    await page.getByLabel(/Full name/i).fill('E2E Security User');
    await page.getByLabel(/Email address/i).fill(uniqueEmail);
    await page.getByLabel(/^Password/i).fill('StrongPassword!123');
    await page.getByLabel(/Confirm password/i).fill('StrongPassword!123');
    await page.getByLabel(/I agree to the ScamShield AI Terms/i).check();
    await page.getByRole('button', { name: /Create Account/i }).click();

    // 5. Redirected back to Message Intelligence with explicit save confirmation banner
    await expect(page.getByText(/Save your preserved guest analysis\?/i)).toBeVisible();
    await page.getByRole('button', { name: /Confirm & Save to History/i }).click();
    await expect(
      page.getByText(/Analysis saved to your secure account scan history/i)
    ).toBeVisible({ timeout: 15000 });

    // 6. Auth persists across page refresh
    await page.reload();
    await expect(page.getByText('E2E Security User', { exact: true })).toBeVisible();

    // 7. Submit feedback
    await page.getByRole('link', { name: /History/i }).first().click();
    await expect(page.getByRole('heading', { name: /Saved Scan History/i })).toBeVisible();
    await page.getByRole('link', { name: /Open Report/i }).first().click();
    await page.getByRole('button', { name: /Submit Feedback \/ Report Classification/i }).click();
    await page.getByRole('button', { name: /Send Feedback/i }).click();
    await expect(page.getByText(/Thank you\. Your feedback has been recorded\./i)).toBeVisible();

    // 8. Delete scan & verify profile & logout
    await page.getByRole('button', { name: /Delete Analysis/i }).click();
    await expect(page.getByRole('heading', { name: /Saved Scan History/i })).toBeVisible();

    await page.getByRole('link', { name: /E2E Security User/i }).first().click();
    await expect(page.getByText(uniqueEmail)).toBeVisible();
    await page.getByRole('button', { name: /^Logout$/i }).first().click();
    await expect(
      page.getByRole('heading', { name: /Think Before You Trust\. Stay Ahead of Scams\./i })
    ).toBeVisible();
  });

  test('Protected routes redirect unauthenticated users to login and mobile viewport renders cleanly', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/history');
    await expect(page.getByRole('heading', { name: /Sign in to ScamShield AI/i })).toBeVisible();
  });

  test('Before-You-Act, URL Checker, Analyzers Hub, and Emergency Center work end-to-end', async ({
    page,
  }) => {
    await page.goto('/before-you-act');
    await page.getByLabel(/Describe the situation/i).fill('Caller claims CBI digital arrest on WhatsApp video.');
    await page.getByRole('button', { name: /Evaluate Before Acting/i }).click();
    await expect(page.getByText('HIGH RISK', { exact: true })).toBeVisible({ timeout: 15000 });

    await page.goto('/url-checker');
    await page.getByLabel(/Suspicious URL/i).fill('http://sbi-kyc-update.xyz/login');
    await page.getByRole('button', { name: /Inspect URL Safely/i }).click();
    await expect(page.getByText('HIGH RISK', { exact: true })).toBeVisible({ timeout: 15000 });

    await page.goto('/analyzers');
    await page.getByLabel(/Or Paste Decoded QR/i).fill('upi://pay?pa=fraud@okaxis&pn=Refund&am=2000');
    await page.getByRole('button', { name: /Analyze QR Content/i }).click();
    await expect(page.getByText(/HIGH RISK|SUSPICIOUS INDICATORS FOUND/)).toBeVisible();

    await page.goto('/emergency');
    await expect(page.getByText(/Call 1930/i)).toBeVisible();

    await page.goto('/assistant');
    await expect(
      page.getByRole('heading', { name: /AI Cybersecurity Assistant/i })
    ).toBeVisible();

    await page.goto('/protection');
    await expect(
      page.getByRole('heading', { name: /Safety Center, Quizzes & Family Protection/i })
    ).toBeVisible();

    // Quiz must not pre-select any radio option when opened
    await page.getByRole('button', { name: /Take Interactive Quiz/i }).first().click();
    const firstRadio = page.locator('input[type="radio"]').first();
    await expect(firstRadio).not.toBeChecked();

    // Switch interface language to Tamil end-to-end and verify navigation & Safety Center translate
    await page.getByLabel(/Interface language/i).selectOption('ta');
    await expect(
      page.getByRole('heading', { name: /பாதுகாப்பு மையம், வினாடி-வினா & குடும்ப பாதுகாப்பு/i })
    ).toBeVisible();
    await page.getByLabel(/Interface language/i).selectOption('en');
  });
});
