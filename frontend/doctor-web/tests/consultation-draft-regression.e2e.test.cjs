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
  await page.getByRole("button", { name: "Thu gọn", exact: true }).click();
  await page
    .getByRole("button", { name: /Thêm ghi chú đơn thuốc chung/ })
    .click();
  assert.equal(
    await page
      .locator('textarea[placeholder*="Ghi chú về chế độ"]')
      .inputValue(),
    "Lời dặn thử nghiệm",
  );
  console.log("note collapse: OK");
  await page.getByPlaceholder("36.5").fill("");
  await page.getByLabel("Mua thuốc bên ngoài").check();
  await page.getByRole("button", { name: "LƯU TOA NHÁP" }).click();
  await page.getByText("Lưu thông tin nháp thành công.").waitFor();
  assert.equal(current.temperature, null);
  assert.equal(pres.externalPurchase, true);
  console.log("vital clear + draft external purchase save: OK");
  await page.reload({ waitUntil: "networkidle" });
  assert.equal(await page.getByPlaceholder("36.5").inputValue(), "");
  assert.equal(await page.getByLabel("Mua thuốc bên ngoài").isChecked(), true);
  console.log("reload preserves changes: OK");
  await page.getByPlaceholder("36.5").fill("37");
  let warned = false;
  page.once("dialog", async (d) => {
    warned = d.type() === "beforeunload";
    await d.dismiss();
  });
  await page.reload().catch(() => {});
  assert.equal(warned, true);
  assert.equal(await page.getByPlaceholder("36.5").inputValue(), "37");
  console.log("unsaved reload warning: OK");
  await page.getByRole("button", { name: "Xóa toàn bộ đơn" }).click();
  await page.getByRole("button", { name: "Hủy toa nháp" }).click();
  await page.getByRole("button", { name: "XÁC NHẬN", exact: true }).click();
  await page.getByText("Đã hủy toa nháp.").waitFor();
  assert.equal(pres, null);
  console.log("cancel empty draft: OK");
  catalogFail = true;
  page.once("dialog", (d) => d.accept());
  await page.reload({ waitUntil: "networkidle" });
  await page.getByRole("button", { name: "+ THÊM THUỐC" }).click();
  await page
    .getByPlaceholder("Nhập tên thuốc hoặc mã thuốc...")
    .fill("Amoxicillin");
  assert.equal(
    await page.getByText("Amoxicillin 500mg", { exact: true }).count(),
    0,
  );
  console.log("catalog failure has no hardcoded medicines: OK");
  await browser.close();
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
