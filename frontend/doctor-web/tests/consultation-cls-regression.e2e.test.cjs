const { chromium } = require("playwright");
const id = "c0000000-0000-4000-8000-000000000001",
  patient = "a0000000-0000-4000-8000-000000000002",
  doctor = "d0000000-0000-4000-8000-000000000001";
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
  });
  page.setDefaultTimeout(8000);
  const calls = [];
  const current = {
    id,
    patientId: patient,
    doctorId: doctor,
    status: "IN_PROGRESS",
    temperature: 38,
    bloodPressure: "120/80",
    heartRate: 80,
    spo2: 98,
    height: 170,
    weight: 65,
    symptoms: "test",
  };
  const item = {
    medicineName: "Synthetic Medicine",
    medicineCode: "MED001",
    unit: "viên",
    dosage: "1",
    frequency: "2",
    timing: "Sau ăn",
    duration: 5,
    quantity: 10,
    details: {},
  };
  let pres = {
    id: "p0000000-0000-4000-8000-000000000001",
    consultationId: id,
    patientId: patient,
    doctorId: doctor,
    status: "DRAFT",
    externalPurchase: false,
    notes: "Lời dặn thử nghiệm",
    items: [item],
  };
  let catalogFail = false;
  let saveFails = false;
  let labsFail = true;
  let synced = false;
  const order = {id:'abc12345-0000-4000-8000-000000000001', status:'RESULT_AVAILABLE', items:[{id:'i1',serviceName:'Test CLS', servicePointId:'LAB', resultValue:'42',unit:'mg',resultFlag:'HIGH',comment:'Nhận xét thử',referenceRange:'1-10'}]};
  await page.route("**/api/**", async (route) => {
    const req = route.request(),
      path = new URL(req.url()).pathname,
      method = req.method();
    const ok = (data, status = 200) =>
      route.fulfill({
        status,
        headers: { "Access-Control-Allow-Origin": "*" },
        json: { status, data },
      });
    calls.push([method, path]);
    if (method === "OPTIONS")
      return route.fulfill({
        status: 204,
        headers: {
          "Access-Control-Allow-Origin": "*",
          "Access-Control-Allow-Headers": "*",
          "Access-Control-Allow-Methods": "*",
        },
      });
    if (path.includes('/api/labs/orders/consultation/')) {
      if (labsFail) return route.fulfill({status:503,json:{message:'unavailable'}});
      return ok([{...order, status: synced ? 'REVIEWED' : 'RESULT_AVAILABLE'}]);
    }
    if (path.includes('/api/labs/orders/') && path.includes('synchron')) { synced = true; return ok({}); }
    if (path === '/api/labs/services') return ok([{serviceCode:'T01',serviceName:'CLS thử',servicePointId:'LAB'}]);
    if (path === '/api/labs/orders' && method === 'POST') return ok(order);
    if (path === `/api/consultations/${id}` && method === 'PUT' && saveFails) return route.fulfill({status:503,json:{message:'save failed'}});
    if (path === "/api/session/refresh")
      return ok({ accessToken: "synthetic" });
    if (path === "/api/auth/me")
      return ok({
        id: doctor,
        username: "doctor",
        role: "DOCTOR",
        fullName: "Test Doctor",
      });
    if (path === `/api/consultations/${id}`) {
      if (method === "PUT") {
        Object.assign(current, req.postDataJSON());
        for (const k of current.clearVitals || []) {
          const mapping = {
            TEMPERATURE: "temperature",
            BLOOD_PRESSURE: "bloodPressure",
            HEART_RATE: "heartRate",
            SPO2: "spo2",
            HEIGHT: "height",
            WEIGHT: "weight",
          };
          current[mapping[k]] = null;
        }
      }
      return ok(current);
    }
    if (path === `/api/patients/${patient}`)
      return ok({ id: patient, fullName: "Synthetic Patient", allergies: [] });
    if (path.includes("/api/prescriptions/consultation/"))
      return ok(pres ? [pres] : []);
    if (path === "/api/prescriptions/medicines")
      return catalogFail
        ? route.fulfill({ status: 503, json: { message: "unavailable" } })
        : ok([{ code: "MED001", name: "Synthetic Medicine", unit: "viên" }]);
    if (path === `/api/prescriptions/${pres?.id}` && method === "PUT") {
      pres = { ...pres, ...req.postDataJSON() };
      return ok(pres);
    }
    if (path.endsWith("/cancel") && path.includes("/api/prescriptions/")) {
      pres = null;
      return ok({ status: "CANCELLED" });
    }
    return ok([]);
  });
  page.on("pageerror", (e) => console.log("PAGEERROR", e.message));
  await page.goto(
    (process.env.E2E_WEB_URL || "http://127.0.0.1:13001") +
      "/consultation/" +
      id,
    { waitUntil: "networkidle", timeout: 30000 },
  );
  const assert = require("node:assert/strict");
  await page.getByRole('button', {name:/CLS/}).first().click();
  await page.getByText('Không tải được chỉ định CLS.').waitFor();
  labsFail = false;
  await page.getByRole('button',{name:'Thử lại'}).click();
  await page.getByText('Cờ kết quả: HIGH').waitFor();
  await page.getByText('Nhận xét KTV: Nhận xét thử').waitFor();
  await page.getByRole('button',{name:'Đồng bộ lượt CLS'}).click();
  await page.getByText('Bác sĩ đã đọc').waitFor();
  console.log('CLS load failure, retry, result details, sync refresh: OK');
  await page.getByRole('combobox',{name:'Dịch vụ cận lâm sàng'}).click();
  await page.getByRole('option',{name:/CLS thử/}).click();
  saveFails = true;
  await page.getByRole('button',{name:/Gửi 1 chỉ định CLS/}).click();
  await page.waitForTimeout(500);
  assert.equal(calls.filter(([method,path]) => method === 'POST' && path === '/api/labs/orders').length, 0);
  saveFails = false;
  await page.getByRole('button',{name:/Gửi 1 chỉ định CLS/}).click();
  await page.waitForTimeout(500);
  const createIndex = calls.findIndex(([method,path]) => method === 'POST' && path === '/api/labs/orders');
  assert.ok(createIndex > 0);
  assert.ok(calls.slice(0,createIndex).some(([method,path]) => method === 'PUT' && path === `/api/consultations/${id}`));
  console.log('save before create, failed save blocks order: OK');
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
