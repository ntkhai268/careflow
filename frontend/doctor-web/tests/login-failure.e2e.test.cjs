const { test } = require('node:test');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

test('failed login stays unauthenticated and displays the error', async () => {
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  try {
    const page = await browser.newPage();
    await page.route('**/api/session/refresh', route => route.fulfill({ status: 401, json: { message: 'No session' } }));
    await page.route('**/api/session/login', route => route.fulfill({ status: 401, json: { message: 'Thông tin đăng nhập không chính xác' } }));
    await page.goto(process.env.E2E_WEB_URL || 'http://localhost:3000/login', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    await page.locator('input[type=text]').fill('invalid-test-user');
    await page.locator('input[type=password]').fill('invalid-test-password');
    await page.getByRole('button', { name: 'ĐĂNG NHẬP' }).click();
    await page.getByText('Thông tin đăng nhập không chính xác').waitFor({ timeout: 5000 });
    assert.match(page.url(), /\/login$/);
    assert.equal(await page.evaluate(() => localStorage.getItem('careflow_token')), null);
  } finally {
    await browser.close();
  }
});

test('legacy mock token cannot restore an authenticated session', async () => {
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  try {
    const page = await browser.newPage();
    await page.addInitScript(() => localStorage.setItem('careflow_token', 'dev-mock-jwt-token'));
    await page.route('**/api/session/refresh', route => route.fulfill({ status: 401, json: { message: 'No session' } }));
    await page.goto(process.env.E2E_WEB_URL || 'http://localhost:3000/login', { waitUntil: 'networkidle' });
    await page.getByRole('button', { name: 'ĐĂNG NHẬP' }).waitFor({ timeout: 5000 });
    assert.match(page.url(), /\/login$/);
    assert.equal(await page.evaluate(() => localStorage.getItem('careflow_token')), null);
  } finally {
    await browser.close();
  }
});
