import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const source={id:'d0000001-0000-0000-0000-000000000001',fullName:'BS Người giao',role:'DOCTOR',email:'sender@example.test'};
const receiver={id:'d102e756-3276-4e16-a919-91974f3626a6',fullName:'BS Người nhận',role:'DOCTOR',email:'receiver@example.test'};
const caseA={id:'c0000001-0000-0000-0000-000000000101',patientId:'f0000001-0000-0000-0000-000000000001',patientName:'Bệnh nhân Alpha',doctorId:source.id,doctorName:source.fullName,status:'IN_PROGRESS'};
const caseB={...caseA,id:'c0000001-0000-0000-0000-000000000102',patientId:'f0000001-0000-0000-0000-000000000002',patientName:'Bệnh nhân Beta',status:'AWAITING_CLS'};
const doctors=[source,receiver].map((u,index)=>({id:`00000000-0000-4000-8000-00000000000${index}`,userId:u.id,fullName:u.fullName,departmentCode:'NOI_TONG_QUAT',assignedRoomId:'ROOM-01',isActive:true}));
const pending={id:'a0000001-0000-4000-8000-000000000001',consultationId:caseA.id,patientId:caseA.patientId,patientName:caseA.patientName,fromDoctorId:source.id,toDoctorId:receiver.id,initiatedBy:source.id,fromDoctorName:source.fullName,toDoctorName:receiver.fullName,departmentCode:'NOI_TONG_QUAT',roomId:'ROOM-01',reason:'Bàn giao ca kiểm thử Alpha',situation:'Tình trạng tổng hợp cho kiểm thử UI',background:'Bối cảnh tổng hợp',assessment:'Đánh giá tổng hợp',recommendation:'Tiếp tục kiểm tra hồ sơ tổng hợp',exceptional:false,status:'PENDING',createdAt:'2026-12-21T01:00:00Z'};

let browser;
before(async () => { browser = await chromium.launch({ headless: true, channel: 'chrome' }); });
after(async () => { await browser?.close(); });
const url = (process.env.E2E_WEB_URL || 'http://127.0.0.1:3100') + '/dashboard/handovers';
async function setup(t, { actor = source, cases = [caseA, caseB], handovers = [], decisionError = null, requestError = null, coordinator = false, width = 1440, height = 900 } = {}) {
  const context = await browser.newContext({ viewport: { width, height } });
  t.after(() => context.close());
  const page = await context.newPage();
  page.setDefaultTimeout(3000);
  const state = { coordinator, doctors, consultations: structuredClone(cases), handovers: structuredClone(handovers) };
  const writes = [], errors = [];
  page.on('pageerror', e => errors.push(e.message));
  t.after(() => assert.deepEqual(errors, []));
  await page.route('**/api/**', async route => {
    const request = route.request(), path = new URL(request.url()).pathname, method = request.method();
    const respond = (data, status = 200) => route.fulfill({ status, json: { status, data } });
    if (method === 'OPTIONS') return route.fulfill({ status: 204 });
    if (path === '/api/session/refresh') return respond({ accessToken: 'synthetic-ux-fixture-session' });
    if (path === '/api/auth/me') return respond(actor);
    if (path === '/api/consultations/handovers' && method === 'GET') return respond(structuredClone(state));
    if (path === '/api/consultations/handovers' && method === 'POST') {
      const body = request.postDataJSON(); writes.push(body);
      if (requestError) return route.fulfill({ status: 409, json: { message: requestError } });
      const h = { ...pending, ...body }; state.handovers.unshift(h); return respond(h);
    }
    const match = path.match(/^\/api\/consultations\/handovers\/([^/]+)\/(accept|reject|cancel)$/);
    if (match && method === 'POST') {
      writes.push({ action: match[2], ...request.postDataJSON() });
      if (decisionError) return route.fulfill({ status: 409, json: { message: decisionError } });
      const h = state.handovers.find(h => h.id === match[1]);
      h.status = { accept: 'ACCEPTED', reject: 'REJECTED', cancel: 'CANCELLED' }[match[2]];
      h.decisionNote = request.postDataJSON().note; h.decidedAt = new Date().toISOString();
      if (match[2] === 'accept') state.consultations.push({ ...caseA, doctorId: actor.id, doctorName: actor.fullName });
      return respond(h);
    }
    return respond([]);
  });
  await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
  await page.getByRole('button', { name: 'Tải lại', exact: true }).waitFor();
  await page.locator('[aria-label="Đang tải bàn giao"]').waitFor({ state: 'hidden' });
  return { page, state, writes };
}
async function openForm(page) {
  const summary = page.locator('summary').filter({ hasText: /^Gửi bàn giao$/ });
  if (await summary.count() && await summary.locator('..').getAttribute('open') === null) await summary.click();
}
async function choose(page, label, text) {
  await page.getByRole('combobox', { name: label, exact: true }).click();
  await page.getByRole('option').filter({ hasText: text }).click();
}
async function draft(page) {
  await openForm(page);
  await choose(page, 'Ca khám cần bàn giao', 'Bệnh nhân Alpha');
  await choose(page, 'Bác sĩ nhận bàn giao', receiver.fullName);
  for (const key of ['reason', 'situation', 'background', 'assessment', 'recommendation']) await page.locator(`textarea[name="${key}"]`).fill(`${key} Alpha`);
}

test('đổi ca: hủy giữ nguyên, xác nhận xóa SBAR và người nhận trước khi gửi Beta', async t => {
  const { page, writes } = await setup(t); await draft(page);
  await choose(page, 'Ca khám cần bàn giao', 'Bệnh nhân Beta');
  const dialog = page.getByRole('dialog', { name: 'Đổi ca khám', exact: true });
  await dialog.waitFor();
  await dialog.getByRole('button', { name: 'Giữ ca hiện tại', exact: true }).click();
  assert.match(await page.getByRole('combobox', { name: 'Ca khám cần bàn giao', exact: true }).innerText(), /Alpha/);
  assert.equal(await page.locator('textarea[name="reason"]').inputValue(), 'reason Alpha');
  assert.match(await page.getByRole('combobox', { name: 'Bác sĩ nhận bàn giao', exact: true }).innerText(), /Người nhận/);
  await choose(page, 'Ca khám cần bàn giao', 'Bệnh nhân Beta');
  await dialog.getByRole('button', { name: 'Đổi ca', exact: true }).click();
  for (const key of ['reason', 'situation', 'background', 'assessment', 'recommendation']) assert.equal(await page.locator(`textarea[name="${key}"]`).inputValue(), '');
  assert.match(await page.getByRole('combobox', { name: 'Bác sĩ nhận bàn giao', exact: true }).innerText(), /Chọn từ danh sách/);
  await choose(page, 'Bác sĩ nhận bàn giao', receiver.fullName);
  for (const key of ['reason', 'situation', 'background', 'assessment', 'recommendation']) await page.locator(`textarea[name="${key}"]`).fill(`${key} Beta`);
  await page.getByRole('button', { name: 'Gửi yêu cầu bàn giao', exact: true }).click();
  await page.getByRole('status').filter({ hasText: 'Đã gửi bàn giao' }).waitFor();
  assert.equal(writes.length, 1); assert.equal(writes[0].consultationId, caseB.id);
  assert.equal(writes[0].reason, 'reason Beta');
  await openForm(page);
  assert.equal(await page.locator('textarea[name="reason"]').inputValue(), '');
});

for (const width of [1440, 390]) test(`yêu cầu chờ trước form/lịch sử, nút nhận trong màn đầu ${width}px`, async t => {
  const history = Array.from({ length: 12 }, (_, i) => ({ ...pending, id: `history-${i}`, status: 'REJECTED' }));
  const { page } = await setup(t, { actor: receiver, cases: [], handovers: [...history, pending], width, height: 844 });
  const button = page.getByRole('button', { name: 'Tiếp nhận bàn giao', exact: true });
  const box = await button.boundingBox(); assert.ok(box && box.y >= 0 && box.y + box.height < 844);
  assert.match(await page.getByRole('heading', { name: /Cần xử lý/ }).innerText(), /1/);
  assert.equal(await page.locator('textarea[name="reason"]').count(), 0);
  await openForm(page); await page.getByText('Bạn chưa có ca khám để bàn giao.', { exact: true }).waitFor();
});

test('lỗi 409 ở dialog, có bệnh nhân và giữ ghi nhận; lỗi cũ không sang yêu cầu khác', async t => {
  const { page, writes } = await setup(t, { actor: receiver, cases: [], handovers: [pending], decisionError: 'Ca khám đã thay đổi, vui lòng tải lại.' });
  await page.getByRole('button', { name: 'Tiếp nhận bàn giao', exact: true }).click();
  const dialog = page.getByRole('dialog', { name: 'Xác nhận bàn giao', exact: true });
  assert.match(await dialog.innerText(), /Bệnh nhân Alpha/);
  await dialog.getByRole('button', { name: 'Xác nhận', exact: true }).click();
  await dialog.getByText('Nhập ghi nhận quyết định bàn giao.', { exact: true }).waitFor();
  assert.equal(writes.length, 0);
  await dialog.getByLabel('Ghi nhận quyết định', { exact: true }).fill('Đã đối chiếu Alpha');
  await dialog.getByRole('button', { name: 'Xác nhận', exact: true }).click();
  await dialog.getByRole('alert').filter({ hasText: 'Ca khám đã thay đổi' }).waitFor();
  assert.equal(await dialog.getByLabel('Ghi nhận quyết định', { exact: true }).inputValue(), 'Đã đối chiếu Alpha');
  await dialog.getByRole('button', { name: 'Quay lại', exact: true }).click();
  await page.getByRole('button', { name: 'Từ chối', exact: true }).click();
  assert.equal(await dialog.getByRole('alert').count(), 0);
  assert.equal(await dialog.getByLabel('Ghi nhận quyết định', { exact: true }).inputValue(), '');
});

test('nháp: Tải lại giữ nội dung, liên kết và reload hỏi trước khi bỏ', async t => {
  const { page } = await setup(t); await draft(page);
  await page.getByRole('button', { name: 'Tải lại', exact: true }).click();
  await page.locator('[aria-label="Đang tải bàn giao"]').waitFor({ state: 'hidden' });
  assert.equal(await page.locator('textarea[name="reason"]').isVisible(), true);
  assert.equal(await page.locator('textarea[name="reason"]').inputValue(), 'reason Alpha');
  const navigationPrompt = page.waitForEvent('dialog');
  const click = page.getByRole('link', { name: 'Mở ca khám', exact: true }).click();
  const nav = await navigationPrompt; assert.match(nav.message(), /chưa gửi|chưa lưu/); await nav.dismiss(); await click;
  assert.equal(new URL(page.url()).pathname, '/dashboard/handovers');
  const reloadPrompt = page.waitForEvent('dialog');
  const reload = page.reload({ timeout: 4000 }).catch(() => null);
  const warning = await reloadPrompt; assert.equal(warning.type(), 'beforeunload'); await warning.dismiss(); await reload;
  assert.equal(await page.locator('textarea[name="reason"]').inputValue(), 'reason Alpha');
});

test('picker: trạng thái tiếng Việt, báo không có kết quả, Escape trả focus, click ngoài đóng', async t => {
  const { page } = await setup(t); await openForm(page);
  const picker = page.getByRole('combobox', { name: 'Ca khám cần bàn giao', exact: true });
  await picker.click(); assert.match(await page.getByRole('listbox').innerText(), /Đang khám/);
  assert.equal(await picker.getAttribute('aria-controls'), await page.getByRole('listbox').getAttribute('id'));
  assert.ok(await picker.getAttribute('aria-controls'));
  await page.getByRole('textbox', { name: 'Tìm ca khám cần bàn giao', exact: true }).fill('không-khớp-123');
  await page.getByText('Không có kết quả.', { exact: true }).waitFor();
  await page.keyboard.press('Escape'); assert.equal(await picker.getAttribute('aria-expanded'), 'false');
  assert.equal(await picker.evaluate(el => el === document.activeElement), true);
  await picker.click(); await page.getByRole('heading', { name: 'Bàn giao ca khám', exact: true }).click();
  assert.equal(await picker.getAttribute('aria-expanded'), 'false');
});

test('lịch sử thu gọn và lọc; nhận thành công vẫn có liên kết tiếp tục', async t => {
  const { page, writes } = await setup(t, { actor: receiver, cases: [], handovers: [pending, { ...pending, id: 'old-rejected', status: 'REJECTED', reason: 'Lý do lịch sử riêng' }] });
  assert.equal(await page.getByText('Lý do lịch sử riêng', { exact: true }).isVisible(), false);
  await page.getByRole('button', { name: 'Tiếp nhận bàn giao', exact: true }).click();
  await page.getByLabel('Ghi nhận quyết định', { exact: true }).fill('Đã đọc SBAR');
  await page.getByRole('button', { name: 'Xác nhận', exact: true }).click();
  await page.getByRole('link', { name: 'Tiếp tục ca đã nhận', exact: true }).waitFor();
  assert.equal(writes.length, 1); assert.equal(writes[0].action, 'accept');
  await choose(page, 'Trạng thái lịch sử', 'Đã từ chối');
  assert.equal(await page.getByRole('link', { name: 'Tiếp tục ca đã nhận', exact: true }).count(), 0);
  await page.locator('summary').filter({ hasText: /^Chi tiết bàn giao$/ }).click();
  assert.equal(await page.getByText('Lý do lịch sử riêng', { exact: true }).isVisible(), true);
  await choose(page, 'Trạng thái lịch sử', 'Đã hủy');
  await page.getByText('Không có lịch sử phù hợp.', { exact: true }).waitFor();
});


test('gửi lỗi giữ nháp; gửi thành công xóa cảnh báo reload', async t => {
  const { page, writes } = await setup(t, { requestError: 'Đã có yêu cầu chờ.' });
  await draft(page); await page.getByRole('button', { name: 'Gửi yêu cầu bàn giao', exact: true }).click();
  await page.getByRole('alert').filter({ hasText: 'Đã có yêu cầu chờ.' }).waitFor();
  assert.equal(await page.locator('textarea[name="reason"]').inputValue(), 'reason Alpha');
  assert.equal(writes.length, 1);
  const success = await setup(t); await draft(success.page);
  await success.page.getByRole('button', { name: 'Gửi yêu cầu bàn giao', exact: true }).click();
  await success.page.getByRole('status').filter({ hasText: 'Đã gửi bàn giao' }).waitFor();
  let prompts = 0;
  success.page.on('dialog', async dialog => { prompts++; await dialog.dismiss(); });
  await success.page.reload({ waitUntil: 'networkidle' });
  assert.equal(prompts, 0);
});

for (const action of ['reject', 'cancel']) test(`quyết định ${action} giữ đúng quyền và ghi nhận`, async t => {
  const { page, writes } = await setup(t, { actor: action === 'reject' ? receiver : source, cases: [], handovers: [pending] });
  assert.equal(await page.getByRole('button', { name: action === 'reject' ? 'Hủy yêu cầu' : 'Tiếp nhận bàn giao', exact: true }).count(), 0);
  await page.getByRole('button', { name: action === 'reject' ? 'Từ chối' : 'Hủy yêu cầu', exact: true }).click();
  await page.getByLabel('Ghi nhận quyết định', { exact: true }).fill('Ghi nhận kiểm thử');
  await page.getByRole('button', { name: 'Xác nhận', exact: true }).click();
  await page.getByRole('status').filter({ hasText: 'Đã lưu quyết định' }).waitFor();
  assert.deepEqual(writes, [{ action, note: 'Ghi nhận kiểm thử' }]);
  assert.equal(await page.getByRole('button', { name: 'Tiếp nhận bàn giao', exact: true }).count(), 0);
});
