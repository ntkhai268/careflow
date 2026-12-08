const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { chromium } = require('playwright');

test('two tabs restore a shared session without repeated rotation or failed dashboard requests', async () => {
  const source = readFileSync('../../careflow-identity-service/src/main/java/com/careflow/identity/config/DataInitializer.java', 'utf8');
  const password = source.match(/passwordEncoder\.encode\("([^"]+)"\)/)[1];
  const browser = await chromium.launch({headless:true, channel:'chrome'});
  try {
    const context = await browser.newContext();
    if (process.env.CAREFLOW_DELAY_BROADCAST) await context.addInitScript(() => {
      const NativeChannel = window.BroadcastChannel;
      window.BroadcastChannel = class extends NativeChannel {
        set onmessage(handler) { super.onmessage = event => setTimeout(() => handler?.call(this, event), 250); }
      };
    });
    const first = await context.newPage();
    await first.goto('http://localhost:3000/login', {waitUntil:'networkidle'});
    await first.locator('#email').fill('an@careflow.vn');
    await first.locator('#password').fill(password);
    await Promise.all([first.waitForResponse(r => r.url().includes('/api/session/login') && r.status() === 200), first.locator('button[type=submit]').click()]);
    await first.waitForURL('**/dashboard/**');
    await first.waitForLoadState('networkidle');
    const second = await context.newPage();
    await second.goto('http://localhost:3000/dashboard/general', {waitUntil:'networkidle'});
    const events=[];
    for (const page of [first,second]) page.on('response', r => {
      const path = new URL(r.url()).pathname;
      if(path === '/api/session/refresh' || (path.startsWith('/api/') && r.status() >= 400)) events.push({path,status:r.status()});
    });
    await Promise.all([first.reload({waitUntil:'networkidle'}),second.reload({waitUntil:'networkidle'})]);
    await first.waitForTimeout(1000);
    assert.ok(events.filter(e => e.path === '/api/session/refresh').length <= 2, `unexpected refresh storm: ${JSON.stringify(events)}`);
    assert.equal(events.filter(e => e.path.startsWith('/api/') && e.status >= 500).length,0, `API errors: ${JSON.stringify(events)}`);
    assert.match(first.url(), /\/dashboard\//); assert.match(second.url(), /\/dashboard\//);
  } finally { await browser.close(); }
});

test('logout in one tab removes access to protected screens in the other', async () => {
  const source = readFileSync('../../careflow-identity-service/src/main/java/com/careflow/identity/config/DataInitializer.java', 'utf8');
  const password = source.match(/passwordEncoder\.encode\("([^"]+)"\)/)[1];
  const browser = await chromium.launch({headless:true, channel:'chrome'});
  try {
    const context = await browser.newContext();
    if (process.env.CAREFLOW_DELAY_BROADCAST) await context.addInitScript(() => {
      const NativeChannel = window.BroadcastChannel;
      window.BroadcastChannel = class extends NativeChannel {
        set onmessage(handler) { super.onmessage = event => setTimeout(() => handler?.call(this, event), 250); }
      };
    });
    const first = await context.newPage();
    await first.goto('http://localhost:3000/login', {waitUntil:'networkidle'});
    await first.locator('#email').fill('an@careflow.vn');
    await first.locator('#password').fill(password);
    await Promise.all([first.waitForResponse(r => r.url().includes('/api/session/login') && r.status() === 200),first.locator('button[type=submit]').click()]);
    await first.waitForURL('**/dashboard/**');
    const second = await context.newPage();
    await second.goto('http://localhost:3000/dashboard/general', {waitUntil:'networkidle'});
    await Promise.all([second.waitForResponse(r => r.url().includes('/api/session/logout')),second.locator('[title="Đăng xuất"]').click()]);
    await second.waitForURL('**/login');
    try {
      await first.waitForURL('**/login',{timeout:5000});
    } catch (error) {
      await first.screenshot({path:'../../docs/e2e-evidence/2026-12-04/226-web-other-tab-after-logout.png',fullPage:true});
      throw error;
    }
    assert.equal(await first.getByText('Hàng đợi khám cần xử lý').count(),0);
    await first.screenshot({path:'../../docs/e2e-evidence/2026-12-04/227-web-other-tab-after-logout-fixed.png',fullPage:true});
  } finally { await browser.close(); }
});



test('a different account signing in cannot leave the previous account dashboard visible', async () => {
  const source = readFileSync('../../careflow-identity-service/src/main/java/com/careflow/identity/config/DataInitializer.java', 'utf8');
  const password = source.match(/passwordEncoder\.encode\("([^"]+)"\)/)[1];
  const browser = await chromium.launch({headless:true, channel:'chrome'});
  try {
    const context = await browser.newContext();
    if (process.env.CAREFLOW_DELAY_BROADCAST) await context.addInitScript(() => {
      const NativeChannel = window.BroadcastChannel;
      window.BroadcastChannel = class extends NativeChannel {
        set onmessage(handler) { super.onmessage = event => setTimeout(() => handler?.call(this, event), 250); }
      };
    });
    const first = await context.newPage();
    await first.goto('http://localhost:3000/login', {waitUntil:'networkidle'});
    await first.locator('#email').fill('an@careflow.vn'); await first.locator('#password').fill(password);
    await Promise.all([first.waitForResponse(r => r.url().includes('/api/session/login') && r.status() === 200), first.locator('button[type=submit]').click()]);
    await first.waitForURL('**/dashboard/**');
    const second = await context.newPage();
    await context.clearCookies();
    await second.goto('http://localhost:3000/login', {waitUntil:'networkidle'});
    await second.locator('#email').fill('staff'); await second.locator('#password').fill(password);
    await Promise.all([second.waitForResponse(r => r.url().includes('/api/session/login') && r.status() === 200), second.locator('button[type=submit]').click()]);
    await first.waitForURL('**/login', {timeout:5000});
    assert.equal(await first.getByText('Hàng đợi khám cần xử lý').count(),0);
  } finally { await browser.close(); }
});


test('a delayed refresh cannot restore a session after another tab signs out', async () => {
  const source = readFileSync('../../careflow-identity-service/src/main/java/com/careflow/identity/config/DataInitializer.java', 'utf8');
  const password = source.match(/passwordEncoder\.encode\("([^"]+)"\)/)[1];
  const browser = await chromium.launch({headless:true, channel:'chrome'});
  try {
    const context = await browser.newContext();
    if (process.env.CAREFLOW_DELAY_BROADCAST) await context.addInitScript(() => {
      const NativeChannel = window.BroadcastChannel;
      window.BroadcastChannel = class extends NativeChannel {
        set onmessage(handler) { super.onmessage = event => setTimeout(() => handler?.call(this, event), 250); }
      };
    });
    const first = await context.newPage();
    await first.goto('http://localhost:3000/login',{waitUntil:'networkidle'});
    await first.locator('#email').fill('an@careflow.vn'); await first.locator('#password').fill(password);
    await Promise.all([first.waitForResponse(r=>r.url().includes('/api/session/login') && r.status()===200),first.locator('button[type=submit]').click()]);
    await first.waitForURL('**/dashboard/**'); await first.waitForLoadState('networkidle');
    const second=await context.newPage(); await second.goto('http://localhost:3000/dashboard/general',{waitUntil:'networkidle'});
    let release, arrived; const gate=new Promise(resolve=>release=resolve); const ready=new Promise(resolve=>arrived=resolve);
    await first.route('**/api/session/refresh',async route=>{const response=await route.fetch();arrived(response.status());await gate;await route.fulfill({response});});
    const reloading=first.reload({waitUntil:'domcontentloaded'}).catch(()=>{});
    assert.equal(await Promise.race([ready,new Promise((_,reject)=>setTimeout(()=>reject(new Error('refresh did not start')),10000))]),200);
    await Promise.all([second.waitForResponse(r=>r.url().includes('/api/session/logout')),second.locator('[title="Đăng xuất"]').click()]);
    await second.waitForURL('**/login'); release(); await reloading;
    await first.waitForURL('**/login',{timeout:10000});
    await first.unroute('**/api/session/refresh');
    await first.goto('http://localhost:3000/dashboard/general',{waitUntil:'networkidle'});
    await first.waitForURL('**/login',{timeout:10000});
    assert.equal(await first.getByText('Hàng đợi khám cần xử lý').count(),0);
    await first.screenshot({path:'../../docs/e2e-evidence/2026-12-04/228-web-logout-delayed-refresh.png',fullPage:true});
  } finally { await browser.close(); }
});


test('a tab without the refresh cookie cannot borrow another tab session', async () => {
  const source = readFileSync('../../careflow-identity-service/src/main/java/com/careflow/identity/config/DataInitializer.java','utf8');
  const password = source.match(/passwordEncoder\.encode\("([^"]+)"\)/)[1];
  const browser = await chromium.launch({headless:true,channel:'chrome'});
  try {
    const context=await browser.newContext(); const first=await context.newPage();
    await first.goto('http://localhost:3000/login',{waitUntil:'networkidle'});
    await first.locator('#email').fill('an@careflow.vn'); await first.locator('#password').fill(password);
    await Promise.all([first.waitForResponse(r=>r.url().includes('/api/session/login')&&r.status()===200),first.locator('button[type=submit]').click()]);
    await first.waitForURL('**/dashboard/**'); await first.waitForLoadState('networkidle');
    await context.clearCookies(); const second=await context.newPage();
    await second.goto('http://localhost:3000/dashboard/general',{waitUntil:'networkidle'});
    await second.waitForURL('**/login',{timeout:10000});
    assert.equal(await second.getByText('Hàng đợi khám cần xử lý').count(),0);
  } finally {await browser.close();}
});
