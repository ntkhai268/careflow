import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { chromium } from "playwright";
import { fixture, incomingHandover } from "./ui-preview-fixtures.mjs";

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
  if (process.env.NODE_ENV === "production") throw new Error("UI Workbench chỉ chạy trong môi trường phát triển.");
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
    let handover = incomingHandover;
    const handoverBase = `/api/consultations/handovers/${incomingHandover.id}`;
    const handoverStatuses = {
      [`${handoverBase}/accept`]: "ACCEPTED",
      [`${handoverBase}/reject`]: "REJECTED",
      [`${handoverBase}/cancel`]: "CANCELLED",
    };
    const missingFixtures = new Set();
    await context.route(/^https?:\/\/(?!127\.0\.0\.1:3000\/)/, route => route.abort());
    await context.route(/previewRole=/, route => {
      const url = new URL(route.request().url());
      const nextRole = url.searchParams.get("previewRole");
      const nextScenario = url.searchParams.get("previewScenario");
      if (pages[nextRole]?.includes(url.pathname) && Object.hasOwn(scenarios, nextScenario)) {
        role = nextRole;
        scenario = nextScenario;
        if (url.pathname === "/dashboard/handovers") handover = incomingHandover;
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
      if (role === "DOCTOR" && scenario !== "empty" && request.method() === "POST" && Object.hasOwn(handoverStatuses, path)) {
        if (handover.status !== "PENDING") return respond(409, { message: "Yêu cầu bàn giao mẫu đã được xử lý." });
        handover = {
          ...handover,
          status: handoverStatuses[path],
          decidedAt: new Date().toISOString(),
          decisionNote: request.postDataJSON().note,
        };
        return respond(200, { status: "success", data: handover });
      }
      const voice = path.startsWith("/api/ai/voice-prescription/jobs") || /^\/api\/ai\/(?:text|voice)-to-clinical-fields$/.test(path);
      if (!session && !voice && request.method() !== "GET") return respond(501, { message: "Thao tác này chưa có dữ liệu mô phỏng." });
      const data = fixture(path, role, scenario, handover);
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
        Object.assign(container.style, { position: "fixed", right: "12px", zIndex: "2147483647", touchAction: "none" });
        const positionStyle = document.createElement("style");
        positionStyle.textContent = `
          #consultation-actions { anchor-name: --workbench-footer; }
          [data-ui-preview] { bottom: 12px; }
          body:has(#consultation-actions:not(:empty)) [data-ui-preview] {
            bottom: 110px;
            bottom: calc(anchor(--workbench-footer top) + 12px);
          }
          [data-ui-preview][data-dragged="true"] {
            right: auto;
            bottom: auto;
          }
        `;
        document.head.append(positionStyle);
        const root = container.attachShadow({ mode: "open" });
        const style = document.createElement("style");
        style.textContent = `
          * { box-sizing: border-box; }
          .paddle {
            font: 13px/1.4 system-ui, -apple-system, sans-serif;
            background: rgba(11, 37, 52, 0.96);
            backdrop-filter: blur(10px);
            color: #F5F8FA;
            border: 1px solid rgba(139, 210, 238, 0.25);
            border-radius: 14px;
            box-shadow: 0 10px 28px rgba(11, 37, 52, 0.35);
            max-width: min(560px, calc(100vw - 16px));
            user-select: none;
            transition: box-shadow 0.15s ease, border-color 0.15s ease;
          }
          .paddle.dragging {
            box-shadow: 0 16px 36px rgba(11, 37, 52, 0.5);
            border-color: rgba(139, 210, 238, 0.55);
          }
          .header {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 8px 10px;
            cursor: grab;
          }
          .header.dragging { cursor: grabbing; }
          .grip {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            color: #8BD2EE;
            opacity: 0.75;
            font-size: 13px;
            letter-spacing: -1px;
            padding: 2px 4px;
          }
          .title {
            font-weight: 600;
            font-size: 13px;
            color: #FFFFFF;
            margin-right: auto;
            white-space: nowrap;
          }
          .icon-btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 26px;
            height: 26px;
            padding: 0 6px;
            border-radius: 8px;
            border: 1px solid transparent;
            background: transparent;
            color: #94B4C7;
            font: inherit;
            font-size: 12px;
            cursor: pointer;
            transition: background 0.15s ease, color 0.15s ease;
          }
          .icon-btn:hover { background: #12354A; color: #FFFFFF; }
          .controls {
            display: none;
            flex-wrap: wrap;
            align-items: center;
            gap: 8px;
            padding: 0 10px 10px;
            border-top: 1px solid rgba(139, 210, 238, 0.14);
            padding-top: 9px;
          }
          .paddle[data-open="true"] .controls { display: flex; }
          .menu { position: relative; }
          .menu-btn {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 6px 10px;
            border-radius: 9px;
            border: 1px solid rgba(139, 210, 238, 0.2);
            background: #12354A;
            color: #EBF8FE;
            font: inherit;
            font-size: 12px;
            font-weight: 500;
            cursor: pointer;
            transition: background 0.15s ease, border-color 0.15s ease;
          }
          .menu-btn:hover, .menu[data-open="true"] .menu-btn {
            background: #16425C;
            border-color: rgba(139, 210, 238, 0.5);
          }
          .menu-btn .caret { font-size: 10px; color: #8BD2EE; transition: transform 0.15s ease; }
          .menu[data-open="true"] .menu-btn .caret { transform: rotate(180deg); }
          .options {
            display: none;
            position: absolute;
            left: 0;
            min-width: 190px;
            max-width: min(300px, 80vw);
            max-height: 38vh;
            overflow-y: auto;
            padding: 4px;
            border-radius: 10px;
            border: 1px solid rgba(139, 210, 238, 0.28);
            background: #0F3144;
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.45);
            z-index: 10;
            gap: 2px;
          }
          .menu[data-open="true"] .options { display: grid; }
          .menu[data-drop="up"] .options { bottom: calc(100% + 6px); }
          .menu[data-drop="down"] .options { top: calc(100% + 6px); }
          .opt-btn {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            width: 100%;
            padding: 6px 9px;
            border: 0;
            border-radius: 7px;
            background: transparent;
            color: #D5E0E6;
            font: inherit;
            font-size: 12px;
            text-align: left;
            cursor: pointer;
            transition: background 0.12s ease, color 0.12s ease;
          }
          .opt-btn:hover { background: #16425C; color: #FFFFFF; }
          .opt-btn[data-active="true"] {
            background: rgba(2, 119, 168, 0.45);
            color: #8BD2EE;
            font-weight: 600;
          }
          .open-btn {
            padding: 6px 12px;
            border-radius: 9px;
            border: 0;
            background: #0277A8;
            color: #FFFFFF;
            font: inherit;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.15s ease, transform 0.1s ease;
          }
          .open-btn:hover { background: #0288BF; }
          .open-btn:active { transform: scale(0.97); }
        `;

        const paddle = document.createElement("div");
        paddle.className = "paddle";
        paddle.dataset.open = sessionStorage.getItem("preview-open") || "false";

        const header = document.createElement("div");
        header.className = "header";
        header.title = "Kéo để di chuyển thanh công cụ";

        const grip = document.createElement("span");
        grip.className = "grip";
        grip.textContent = "⋮⋮";

        const title = document.createElement("span");
        title.className = "title";
        title.textContent = "UI Workbench · dữ liệu mẫu";

        const resetPosBtn = document.createElement("button");
        resetPosBtn.type = "button";
        resetPosBtn.className = "icon-btn";
        resetPosBtn.textContent = "↺";
        resetPosBtn.title = "Đặt lại vị trí mặc định";
        resetPosBtn.hidden = !sessionStorage.getItem("preview-pos");

        const toggleBtn = document.createElement("button");
        toggleBtn.type = "button";
        toggleBtn.className = "icon-btn";
        const syncToggle = () => {
          const isOpen = paddle.dataset.open === "true";
          toggleBtn.textContent = isOpen ? "▾" : "▸";
          toggleBtn.setAttribute("aria-expanded", String(isOpen));
          toggleBtn.title = isOpen ? "Thu gọn" : "Mở rộng";
        };
        syncToggle();

        const controls = document.createElement("div");
        controls.className = "controls";

        const menus = [];
        const createMenu = (label, onChange = () => {}) => {
          const element = document.createElement("div");
          element.className = "menu";
          element.dataset.open = "false";
          element.dataset.drop = "up";
          const heading = document.createElement("button");
          heading.type = "button";
          heading.className = "menu-btn";
          const headingText = document.createElement("span");
          const caret = document.createElement("span");
          caret.className = "caret";
          caret.textContent = "▾";
          heading.append(headingText, caret);
          const options = document.createElement("div");
          options.className = "options";
          element.append(heading, options);

          const menu = {
            element,
            value: "",
            reset(choices, selected) {
              menu.value = Object.hasOwn(choices, selected) ? selected : Object.keys(choices)[0];
              headingText.textContent = label + " · " + choices[menu.value];
              options.replaceChildren(...Object.entries(choices).map(([value, text]) => {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "opt-btn";
                button.dataset.active = String(value === menu.value);
                button.textContent = text;
                button.addEventListener("click", () => {
                  menu.value = value;
                  headingText.textContent = label + " · " + text;
                  for (const child of options.children) {
                    child.dataset.active = String(child === button);
                  }
                  element.dataset.open = "false";
                  onChange();
                });
                return button;
              }));
            },
          };

          heading.addEventListener("click", () => {
            const nextOpen = element.dataset.open !== "true";
            for (const other of menus) other.element.dataset.open = "false";
            if (nextOpen) {
              const rect = container.getBoundingClientRect();
              element.dataset.drop = rect.top > window.innerHeight * 0.45 ? "up" : "down";
            }
            element.dataset.open = String(nextOpen);
          });

          menus.push(menu);
          document.addEventListener("mousedown", event => {
            if (!event.composedPath().includes(element)) element.dataset.open = "false";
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
        open.type = "button";
        open.className = "open-btn";
        open.textContent = "Mở trang";
        open.addEventListener("click", () => {
          const path = routes.value;
          sessionStorage.setItem("preview-role", role.value);
          sessionStorage.setItem("preview-scenario", scenario.value);
          location.assign(path + "?" + new URLSearchParams({ previewRole: role.value, previewScenario: scenario.value }));
        });

        const clampPosition = (left, top) => {
          const rect = container.getBoundingClientRect();
          const maxLeft = Math.max(8, window.innerWidth - rect.width - 8);
          const maxTop = Math.max(8, window.innerHeight - rect.height - 8);
          return {
            left: Math.min(Math.max(8, left), maxLeft),
            top: Math.min(Math.max(8, top), maxTop),
          };
        };

        const applyPosition = (left, top) => {
          const pos = clampPosition(left, top);
          container.dataset.dragged = "true";
          container.style.left = `${pos.left}px`;
          container.style.top = `${pos.top}px`;
          container.style.right = "auto";
          container.style.bottom = "auto";
          resetPosBtn.hidden = false;
          sessionStorage.setItem("preview-pos", JSON.stringify(pos));
        };

        const resetPosition = () => {
          delete container.dataset.dragged;
          container.style.left = "";
          container.style.top = "";
          container.style.right = "12px";
          container.style.bottom = "";
          resetPosBtn.hidden = true;
          sessionStorage.removeItem("preview-pos");
        };

        resetPosBtn.addEventListener("click", event => {
          event.stopPropagation();
          resetPosition();
        });

        const toggleOpen = () => {
          const next = paddle.dataset.open !== "true";
          paddle.dataset.open = String(next);
          sessionStorage.setItem("preview-open", String(next));
          syncToggle();
          if (container.dataset.dragged === "true") {
            requestAnimationFrame(() => {
              const rect = container.getBoundingClientRect();
              applyPosition(rect.left, rect.top);
            });
          }
        };

        toggleBtn.addEventListener("click", event => {
          event.stopPropagation();
          toggleOpen();
        });

        let dragState = null;
        header.addEventListener("pointerdown", event => {
          if (event.button !== 0) return;
          if (event.composedPath().some(el => el === toggleBtn || el === resetPosBtn)) return;
          const rect = container.getBoundingClientRect();
          dragState = {
            pointerId: event.pointerId,
            startX: event.clientX,
            startY: event.clientY,
            origLeft: rect.left,
            origTop: rect.top,
            moved: false,
          };
          header.setPointerCapture(event.pointerId);
        });

        header.addEventListener("pointermove", event => {
          if (!dragState || event.pointerId !== dragState.pointerId) return;
          const dx = event.clientX - dragState.startX;
          const dy = event.clientY - dragState.startY;
          if (!dragState.moved && Math.hypot(dx, dy) > 5) {
            dragState.moved = true;
            paddle.classList.add("dragging");
            header.classList.add("dragging");
          }
          if (dragState.moved) {
            applyPosition(dragState.origLeft + dx, dragState.origTop + dy);
          }
        });

        const endDrag = event => {
          if (!dragState || event.pointerId !== dragState.pointerId) return;
          const wasMoved = dragState.moved;
          dragState = null;
          paddle.classList.remove("dragging");
          header.classList.remove("dragging");
          if (!wasMoved) toggleOpen();
        };
        header.addEventListener("pointerup", endDrag);
        header.addEventListener("pointercancel", endDrag);

        window.addEventListener("resize", () => {
          if (container.dataset.dragged === "true") {
            const rect = container.getBoundingClientRect();
            applyPosition(rect.left, rect.top);
          }
        });

        document.addEventListener("keydown", event => {
          if (event.key !== "Escape") return;
          const hadOpenMenu = menus.some(m => m.element.dataset.open === "true");
          for (const m of menus) m.element.dataset.open = "false";
          if (!hadOpenMenu && paddle.dataset.open === "true") toggleOpen();
        });

        header.append(grip, title, resetPosBtn, toggleBtn);
        controls.append(role.element, routes.element, scenario.element, open);
        paddle.append(header, controls);
        root.append(style, paddle);
        document.body.append(container);

        const savedPos = sessionStorage.getItem("preview-pos");
        if (savedPos) {
          try {
            const parsed = JSON.parse(savedPos);
            if (typeof parsed.left === "number" && typeof parsed.top === "number") {
              applyPosition(parsed.left, parsed.top);
            }
          } catch {}
        }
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
          if (path === "/dashboard/prescriptions") {
            await page.getByRole("button", { name: /Mai Gia Hân/ }).press("Enter");
            await page.getByRole("button", { name: /Đơn nháp.*Ho và đau họng/ }).press("Space");
            await page.getByText("DEMO-001", { exact: true }).waitFor();
            await page.getByRole("button", { name: /Đã ký.*Viêm mũi/ }).press("Space");
            await page.getByText("DEMO-002", { exact: true }).waitFor();
            await page.getByText("2. Thuốc mẫu 2", { exact: true }).waitFor();
          }
          if (path === "/dashboard/handovers") {
            await page.getByRole("button", { name: "Tiếp nhận bàn giao" }).click();
            await page.getByRole("button", { name: "Xác nhận", exact: true }).click();
            await page.getByLabel("Ghi nhận quyết định").fill("Đã đọc thông tin bàn giao.");
            await page.getByRole("button", { name: "Xác nhận", exact: true }).click();
            await page.getByRole("link", { name: "Tiếp tục ca đã nhận" }).click();
            await page.getByText(incomingHandover.patientName, { exact: true }).first().waitFor({ timeout: 10000 });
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
