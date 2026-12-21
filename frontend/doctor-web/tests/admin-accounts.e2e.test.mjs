import { test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const account = { id: '11111111-1111-4111-8111-111111111111', username: 'doctor-test', email: 'doctor@example.test', displayName: 'Bác sĩ kiểm thử', role: 'DOCTOR', status: 'ACTIVE', passkeyCount: 0, lastLoginAt: null };
const doctor = { id: '22222222-2222-4222-8222-222222222222', userId: account.id, fullName: account.displayName, title: 'BS', departmentCode: 'NOI', assignedRoomId: 'ROOM-01', licenseNumber: 'TEST-001', isActive: true, primaryForBooking: false };
const departments = [{ code: 'NOI', name: 'Nội', isActive: true }, { code: 'NHI', name: 'Nhi', isActive: true }];
const rooms = [
  { id: 'ROOM-01', departmentCode: 'NOI', displayName: 'Khám Nội', roomType: 'CONSULTATION', isActive: true },
  { id: 'ROOM-02', departmentCode: 'NHI', displayName: 'Khám Nhi', roomType: 'CONSULTATION', isActive: true },
  { id: 'ROOM-OFF', departmentCode: 'NHI', displayName: 'Phòng ngừng', roomType: 'CONSULTATION', isActive: false },
  { id: 'LAB-01', departmentCode: 'NHI', displayName: 'Xét nghiệm', roomType: 'LAB', isActive: true },
];

async function setup(browser, options = {}) {
  const page = await browser.newPage();
  const writes = [];
  await page.route('**/api/**', async route => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const respond = (data, status = 200) => route.fulfill({ status, json: { status: 'success', data } });
    if (request.method() === 'OPTIONS') return route.fulfill({ status: 204 });
    if (path === '/api/session/refresh') return respond({ accessToken: 'synthetic-admin-session' });
    if (path === '/api/auth/me') return respond({ id: 'admin-test', username: 'admin-test', role: 'ADMIN', email: 'admin@example.test' });
    if (path === '/api/directory/departments') return respond(departments);
    if (path === '/api/directory/rooms') return respond(rooms);
    if (path === '/api/directory/doctors' && request.method() === 'POST') {
      writes.push(request.postDataJSON());
      return respond({ ...doctor, ...writes.at(-1) }, 201);
    }
    if (path === '/api/directory/doctors' || path === '/api/directory/doctors/admin') return respond(options.doctors ?? [doctor]);
    if (path === `/api/directory/doctors/${doctor.id}` && request.method() === 'PUT') {
      writes.push(request.postDataJSON());
      return respond({ ...doctor, ...writes.at(-1) });
    }
    if (path === '/api/users/staff/roles') return respond(['DOCTOR', 'STAFF', 'LAB_TECHNICIAN', 'ADMIN']);
    if (path === '/api/directory/staff/assignments') return respond([]);
    if (path === '/api/users/staff' && request.method() === 'POST') {
      writes.push(request.postDataJSON());
      if (options.createForbidden) return route.fulfill({ status: 403, json: { message: 'Vui lòng đăng nhập lại bằng passkey quản trị trước thao tác này.' } });
      return respond(account, 201);
    }
    if (path === '/api/users/staff') return respond({ items: [account], total: 1, page: 0, size: 25 });
    return respond([]);
  });
  return { page, writes };
}

test('changing doctor department clears the old room and only offers active consultation rooms in that department', async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const { page, writes } = await setup(browser);
    await page.goto(`${process.env.E2E_WEB_URL || 'http://127.0.0.1:3100'}/admin/facility`);
    await page.getByRole('button', { name: 'Sửa hồ sơ' }).click();
    await page.getByRole('combobox', { name: 'Khoa làm việc', exact: true }).click();
    await page.getByRole('option', { name: 'Nhi', exact: true }).click();
    assert.match(await page.getByRole('combobox', { name: 'Phòng khám gán', exact: true }).innerText(), /Chọn từ danh sách/);
    await page.getByRole('combobox', { name: 'Phòng khám gán', exact: true }).click();
    assert.deepEqual(await page.getByRole('option').allTextContents(), ['Khám Nhi (ROOM-02)']);
    await page.getByRole('option', { name: 'Khám Nhi (ROOM-02)', exact: true }).click();
    await page.getByRole('button', { name: 'Lưu hồ sơ', exact: true }).click();
    await page.getByRole('dialog').waitFor({ state: 'hidden' });
    assert.equal(writes.length, 1);
    assert.equal(writes[0].departmentCode, 'NHI');
    assert.equal(writes[0].assignedRoomId, 'ROOM-02');
  } finally { await browser.close(); }
});

test('creating a doctor continues with a profile linked to the returned Identity account', async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const { page, writes } = await setup(browser, { doctors: [] });
    await page.goto(`${process.env.E2E_WEB_URL || 'http://127.0.0.1:3100'}/admin/accounts`);
    await page.getByRole('button', { name: 'Thêm tài khoản', exact: true }).click();
    let dialog = page.getByRole('dialog');
    await dialog.getByLabel('Họ và tên', { exact: true }).fill(account.displayName);
    await dialog.getByLabel('Tên tài khoản', { exact: true }).fill(account.username);
    await dialog.getByLabel('Email', { exact: true }).fill(account.email);
    await dialog.getByRole('button', { name: 'Tạo tài khoản', exact: true }).click();
    await page.getByRole('heading', { name: `Phân công cho ${account.username}` }).waitFor();
    dialog = page.getByRole('dialog');
    await dialog.getByRole('combobox', { name: 'Khoa', exact: true }).click();
    await page.getByRole('option', { name: 'Nhi', exact: true }).click();
    await dialog.getByRole('combobox', { name: 'Phòng', exact: true }).click();
    await page.getByRole('option', { name: 'Khám Nhi', exact: true }).click();
    await dialog.getByRole('button', { name: 'Lưu phân công', exact: true }).click();
    await page.getByRole('status').filter({ hasText: 'Đã lưu phân công' }).waitFor();
    assert.equal(writes.length, 2);
    assert.equal(writes[0].role, 'DOCTOR');
    assert.equal(writes[1].userId, account.id);
    assert.equal(writes[1].departmentCode, 'NHI');
    assert.equal(writes[1].assignedRoomId, 'ROOM-02');
    assert.equal(writes[1].licenseNumber, '');
  } finally { await browser.close(); }
});

test('new doctor starts from account management instead of requiring a manually entered user ID', async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const { page } = await setup(browser);
    await page.goto(`${process.env.E2E_WEB_URL || 'http://127.0.0.1:3100'}/admin/facility`);
    await page.getByRole('link', { name: 'Thêm bác sĩ', exact: true }).click();
    await page.getByRole('button', { name: 'Thêm tài khoản', exact: true }).waitFor();
    assert.match(page.url(), /\/admin\/accounts$/);
  } finally { await browser.close(); }
});

test('passkey rejection preserves the account form without reporting creation success', async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const { page } = await setup(browser, { createForbidden: true });
    await page.goto(`${process.env.E2E_WEB_URL || 'http://127.0.0.1:3100'}/admin/accounts`);
    await page.getByRole('button', { name: 'Thêm tài khoản', exact: true }).click();
    const dialog = page.getByRole('dialog');
    await dialog.getByLabel('Họ và tên', { exact: true }).fill('Bác sĩ mới');
    await dialog.getByLabel('Tên tài khoản', { exact: true }).fill('new-doctor');
    await dialog.getByLabel('Email', { exact: true }).fill('new-doctor@example.test');
    await dialog.getByRole('button', { name: 'Tạo tài khoản', exact: true }).click();
    await dialog.getByRole('alert').waitFor();
    assert.match(await dialog.getByRole('alert').innerText(), /passkey quản trị/);
    assert.equal(await dialog.getByLabel('Tên tài khoản', { exact: true }).inputValue(), 'new-doctor');
    assert.equal(await page.getByRole('status').count(), 0);
  } finally { await browser.close(); }
});
