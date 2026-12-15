import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { chromium } from "playwright";
import { fixture } from "./ui-preview-fixtures.mjs";

const require = createRequire(import.meta.url);

const origin = "http://127.0.0.1:3000";
const pages = {
  DOCTOR: ["/dashboard/general", "/dashboard/queue", "/dashboard/prescriptions", "/dashboard/handovers", "/consultation/preview-consultation", "/dashboard", "/account/security"],
  STAFF: ["/staff/checkin", "/staff/pharmacy", "/staff/identity"],
  LAB_TECHNICIAN: ["/lab/queue"],
  ADMIN: ["/admin", "/admin/facility", "/admin/accounts", "/admin/schedule", "/admin/services", "/admin/analytics", "/admin/handovers", "/admin/identity", "/admin/security", "/admin/ai-sources", "/admin/rag-eval"],
  PUBLIC: ["/", "/login", "/login/methods", "/login/mfa", "/forgot-password", "/staff-enrollment"],
};
const roleNames = { DOCTOR: "Bác sĩ", STAFF: "Nhân viên", LAB_TECHNICIAN: "Kỹ thuật viên", ADMIN: "Quản trị", PUBLIC: "Trang công khai" };
const scenarios = { normal: "Dữ liệu mẫu", empty: "Danh sách rỗng", loading: "Đang tải", error: "Lỗi API" };

async function serverReady() {
  try {
    return (await fetch(origin, { signal: AbortSignal.timeout(2000), redirect: "manual" })).status < 500;
  } catch {
    return false;
  }
}

async function openPreview() {
  let server;
  let browser;
  const close = async () => {
    server?.kill();
    await browser?.close();
  };
  for (const signal of ["SIGINT", "SIGTERM"]) process.once(signal, () => void close());

  try {
    if (!(await serverReady())) {
      server = spawn(process.execPath, [require.resolve("next/dist/bin/next"), "dev", "--webpack", "--hostname", "127.0.0.1"], { stdio: "inherit" });
      for (let attempt = 0; attempt < 60 && !(await serverReady()); attempt++) {
        if (server.exitCode !== null) throw new Error("Next.js đã dừng. Chạy npm run dev rồi chạy lại chế độ xem trước.");
        await new Promise(resolve => setTimeout(resolve, 500));
      }
      if (!(await serverReady())) throw new Error("Không thể kết nối máy chủ Next.js cục bộ.");
    }

    const check = process.argv.includes("--check");
    browser = await chromium.launch({
      headless: check,
      channel: "chrome",
      args: check ? [] : ["--start-maximized"],
    });
    const context = await browser.newContext({
      serviceWorkers: "block",
      viewport: check ? { width: 1280, height: 720 } : null,
    });
    let role = "DOCTOR";
    let scenario = "normal";
    const missingFixtures = new Set();
    await context.route(/^https?:\/\/(?!127\.0\.0\.1:3000\/)/, route => route.abort());
    await context.route(/previewRole=/, route => {
      const url = new URL(route.request().url());
      const nextRole = url.searchParams.get("previewRole");
      const nextScenario = url.searchParams.get("previewScenario");
      if (pages[nextRole]?.includes(url.pathname) && Object.hasOwn(scenarios, nextScenario)) {
        role = nextRole;
        scenario = nextScenario;
      }
      return route.continue();
    });
    await context.route("**/api/**", async route => {
      const request = route.request();
      const path = new URL(request.url()).pathname;
      const session = path === "/api/session/refresh" || path === "/api/auth/me";
      if (role === "PUBLIC" && session) return route.fulfill({ status: 401, json: { message: "Chưa đăng nhập" } });
      if (request.method() === "OPTIONS") return route.fulfill({ status: 204, headers: {
        "access-control-allow-origin": origin,
        "access-control-allow-credentials": "true",
        "access-control-allow-methods": "GET, POST, PUT, DELETE, OPTIONS",
        "access-control-allow-headers": request.headers()["access-control-request-headers"] || "*",
      } });
      const headers = { "access-control-allow-origin": origin, "access-control-allow-credentials": "true" };
      const respond = (status, json) => route.fulfill({ status, headers, json });
      if (!session && scenario === "loading") await new Promise(resolve => setTimeout(resolve, 5000));
      if (!session && scenario === "error") return respond(503, { message: "Lỗi mô phỏng trong chế độ xem trước." });
      const voice = path.startsWith("/api/ai/voice-prescription/jobs") || /^\/api\/ai\/(?:text|voice)-to-clinical-fields$/.test(path);
      if (!session && !voice && request.method() !== "GET") return respond(501, { message: "Thao tác này chưa có dữ liệu mô phỏng." });
      const data = fixture(path, role, scenario);
      if (data === undefined) {
        missingFixtures.add(path);
        return respond(501, { message: `Chưa có dữ liệu mô phỏng cho ${path}.` });
      }
      return respond(200, path === "/api/rag-eval" ? data : { status: "success", data });
    });

    const page = await context.newPage();
    const mountToolbar = () => page.evaluate(({ pages, roleNames, scenarios }) => {
        if (document.querySelector("[data-ui-preview]")) return;
        const container = document.createElement("aside");
        container.dataset.uiPreview = "";
        container.setAttribute("aria-label", "Công cụ xem trước UI");
        Object.assign(container.style, { position: "fixed", right: "12px", zIndex: "2147483647" });
        const positionStyle = document.createElement("style");
        positionStyle.textContent = `
          #consultation-actions { anchor-name: --workbench-footer; }
          [data-ui-preview] { bottom: 12px; }
          body:has(#consultation-actions:not(:empty)) [data-ui-preview] {
            bottom: 110px;
            bottom: calc(anchor(--workbench-footer top) + 12px);
          }
        `;
        document.head.append(positionStyle);
        const root = container.attachShadow({ mode: "open" });
        const style = document.createElement("style");
        style.textContent = "details{font:14px system-ui;background:#25182a;color:white;border-radius:12px;padding:10px;box-shadow:0 4px 16px #0005} summary{cursor:pointer} .controls{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;max-width:min(540px,90vw)} .controls details{background:#382541;padding:6px}.options{display:grid;gap:4px;max-height:38vh;overflow:auto}.options button{text-align:left}button{font:inherit;padding:6px;border-radius:6px;max-width:100%;cursor:pointer}button:hover{background:#eadbf1}";
        const details = document.createElement("details");
        const title = document.createElement("summary");
        title.textContent = "UI Workbench · dữ liệu mẫu";
        const controls = document.createElement("div");
        controls.className = "controls";
        const createMenu = (label, onChange = () => {}) => {
          const element = document.createElement("details");
          const heading = document.createElement("summary");
          const options = document.createElement("div");
          options.className = "options";
          element.append(heading, options);
          const menu = {
            element,
            value: "",
            reset(choices, selected) {
              menu.value = Object.hasOwn(choices, selected) ? selected : Object.keys(choices)[0];
              heading.textContent = label + " · " + choices[menu.value];
              options.replaceChildren(...Object.entries(choices).map(([value, text]) => {
                const button = document.createElement("button");
                button.textContent = text;
                button.addEventListener("click", () => {
                  menu.value = value;
                  heading.textContent = label + " · " + text;
                  element.open = false;
                  onChange();
                });
                return button;
              }));
            },
          };
          document.addEventListener("mousedown", event => {
            if (!event.composedPath().includes(element)) element.open = false;
          });
          return menu;
        };
        const routes = createMenu("Trang");
        const role = createMenu("Vai trò", () => updateRoutes());
        function updateRoutes() {
          routes.reset(Object.fromEntries(pages[role.value].map(path => [path, path])), location.pathname);
        }
        role.reset(roleNames, sessionStorage.getItem("preview-role") || "DOCTOR");
        updateRoutes();
        const scenario = createMenu("Trạng thái");
        scenario.reset(scenarios, sessionStorage.getItem("preview-scenario") || "normal");
        const open = document.createElement("button");
        open.textContent = "Mở trang";
        open.addEventListener("click", () => {
          const path = routes.value;
          sessionStorage.setItem("preview-role", role.value);
          sessionStorage.setItem("preview-scenario", scenario.value);
          location.assign(path + "?" + new URLSearchParams({ previewRole: role.value, previewScenario: scenario.value }));
        });
        controls.append(role.element, routes.element, scenario.element, open);
        details.append(title, controls);
        root.append(style, details);
        document.body.append(container);
    }, { pages, roleNames, scenarios });
    if (check) {
      const errors = [];
      const browserErrors = [];
      page.on("requestfailed", request => browserErrors.push(request.url() + " " + request.failure()?.errorText));
      page.on("console", message => {
        if (message.type() === "error") browserErrors.push(message.text());
      });
      page.on("pageerror", error => errors.push(page.url() + " " + error.message));
      for (const [group, paths] of Object.entries(pages)) {
        role = group;
        for (const path of paths) {
          const response = await page.goto(origin + path);
          if (!response?.ok() || (group !== "PUBLIC" && new URL(page.url()).pathname === "/login")) errors.push(`Không mở được ${path}`);
          if (group !== "PUBLIC" && path !== "/account/security") {
            try {
              await page.locator("main").waitFor({ timeout: 10000 });
            } catch (error) {
              console.error(path, page.url(), errors, browserErrors, (await page.locator("body").innerText()).slice(0, 500));
              throw error;
            }
          }
          if (path === "/consultation/preview-consultation") {
            await page.getByText("Bệnh nhân mẫu", { exact: true }).first().waitFor({ timeout: 10000 });
            await mountToolbar();
            await page.getByText("UI Workbench · dữ liệu mẫu").waitFor({ timeout: 5000 });
          }
          console.log(`${response?.status()} ${path} → ${new URL(page.url()).pathname}`);
        }
      }
      if (missingFixtures.size) errors.push("API chưa có fixture: " + [...missingFixtures].sort().join(", "));
      if (errors.length) throw new Error(errors.join("\n"));
      return;
    }

    page.on("load", () => {
      if (page.url().startsWith(origin + "/")) void mountToolbar().catch(() => {});
    });
    await page.goto(origin + pages.DOCTOR[0]);
    await new Promise(resolve => browser.once("disconnected", resolve));
  } finally {
    await close();
  }
}

openPreview().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
