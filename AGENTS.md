<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **careflow** (23803 symbols, 52888 relationships, 850 execution flows).

> Index stale? Run `node .gitnexus/run.cjs analyze --index-only` from the project root — it auto-selects an available runner. No `.gitnexus/run.cjs` yet? Bootstrap with `npx`, `bunx`, or `pnpm dlx` — e.g. `bunx gitnexus@latest analyze` (npm 11 npx crash; #1939).

## Always Do

- **MUST run impact before editing.** Use `impact({target: "symbolName", direction: "upstream"})` or `node .gitnexus/run.cjs impact "symbolName" --direction upstream --repo .`; report callers, processes, and risk. Never substitute grep for graph analysis.
- **MUST analyze graph changes before committing.** Use `detect_changes({scope: "all"})` (MCP) or `node .gitnexus/run.cjs detect-changes --scope all --repo .` (CLI fallback). `partial: true` or `truncated: true` is not a clean check — a zero means unseen, not unaffected; re-run it. For regression review: `detect_changes({scope: "compare", base_ref: "main"})` or `node .gitnexus/run.cjs detect-changes --scope compare --base-ref "main" --repo .`.
- MUST warn on HIGH/CRITICAL `risk` pre-edit; never use `riskSharedAxes` to waive a HIGH/CRITICAL `risk` warning. Compare File/symbol: MCP File omits axes; Graph-RAG expands File.
- **MUST treat `risk: UNKNOWN` as unresolved, not as low.** An empty caller set is not evidence the symbol is unused — it can also mean the callers are not resolvable by the index (plain-object property access, dynamic dispatch, cross-language calls). `impact` pairs `UNKNOWN` with a `riskNote` saying so. Confirm with a text search before treating the symbol as safe to change or delete; do not proceed on the strength of a zero.
- **MUST use `query({search_query: "concept"})` for concepts/flows, `context({name: "symbolName"})` for a named symbol, or `impact` for blast radius, on read-only callers, dependencies, imports, or execution flow.** Graph first; text search only for empty/`UNKNOWN`/literals.
- For security review, `explain({target: "fileOrSymbol"})` lists taint findings (source→sink flows; needs `analyze --pdg`).

## Never Do

- NEVER edit a function, class, or method before MCP/CLI impact analysis.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis, and never read `UNKNOWN` as an all-clear — it means the walk could not answer, which is the one verdict that requires confirming by other means.
- NEVER rename symbols with find-and-replace — use `rename` which understands the call graph.
- NEVER commit before MCP/CLI graph change analysis.

## Resources

| Resource | Use for |
| --- | --- |
| `gitnexus://repo/careflow/context` | Codebase overview, check index freshness |
| `gitnexus://repo/careflow/clusters` | All functional areas |
| `gitnexus://repo/careflow/processes` | All execution flows |
| `gitnexus://repo/careflow/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
| --- | --- |
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->

# Project Rules - CareFlow

## Language & Communication Rule
- **Always Answer in Vietnamese**: **LUÔN LUÔN trả lời người dùng bằng TIẾNG VIỆT** trong mọi phản hồi, giải thích và giao tiếp (trừ commit message bằng tiếng Anh theo quy tắc Git).

## Tone of Voice & Technical Communication Rule
- **No AI Voice / No Meta-Text**: Tuyệt đối không dùng văn phong AI mang tính thuyết giáo, cảm thán, giải thích thừa thãi hoặc phóng đại (tránh: "rất tuyệt vời", "bằng chứng thép", "tâm phục khẩu phục", "bấm vào nút này để..."). Để cấu trúc thiết kế, giao diện và dữ liệu tự nói lên bản chất.
- **Strict Neutrality & Academic Tone**: Luôn giữ giọng điệu trung lập, khách quan, gãy gọn và chuẩn mực kỹ thuật/học thuật. Đi thẳng vào số liệu thực nghiệm, nguyên nhân gốc rễ và giải pháp can thiệp.
- **Concise Headings & Buttons**: Tên đề mục, thẻ tab và nút bấm phải ngắn gọn, súc tích (1-4 từ), phản ánh đúng chức năng, không nhồi nhét câu văn diễn giải vào nhãn nút hay tiêu đề.

## Session Handover & Memory Continuity Rule
- **BẮT BUỘC ĐỌC ĐẦU MỖI PHIÊN (Mandatory First Read)**: Ở đầu mỗi phiên chat mới hoặc khi bắt đầu tiếp tục công việc, agent BẮT BUỘC phải đọc tệp `docs/SESSION_HANDOVER.md` trước tiên để nắm toàn bộ tiến độ, các quyết định kiến trúc, kinh nghiệm xử lý lỗi và danh sách nhiệm vụ tiếp theo.
- **CẬP NHẬT TRƯỚC KHI KẾT THÚC (Session End Update)**: Trước khi kết thúc phiên hoặc khi hoàn thành một milestone lớn, agent BẮT BUỘC phải tóm tắt và cập nhật trạng thái mới nhất vào `docs/SESSION_HANDOVER.md`.

## Git & Work Branch Strategy
- **Prescription Feat Scope:** Only code and edit features related to Prescription on the `feature/vi/prescription-service` branch. 
- **Isolation of Features:** Keep consultation-service and prescription-service cleanly implemented. Do not implement Lab Orders or EMR logic directly on this branch. Mock external dependencies when necessary, and document them clearly.
- **Commit discipline:** Ensure focused commits so that changes can be easily cherry-picked or reverted without affecting other services.
- **UI-Fix / UI-Workbench Branch Scope (STRICT UI-ONLY):**
  - Nhánh sửa giao diện (`feature/vi/ui-workbench` hoặc các nhánh `feature/.../ui-...`) **CHỈ ĐƯỢC PHÉP** chỉnh sửa và commit các file liên quan thuần túy đến UI/UX, Presentation Layer, Styling (CSS, Tailwind, layout TSX/JSX, icons, animations, visual states, dev mock fixtures/toolbars).
  - **TUYỆT ĐỐI KHÔNG** thay đổi logic nghiệp vụ (business domain logic), state machine, database schemas, API contracts, backend microservices, hoặc production authentication/authorization logic trên nhánh này.
  - Mọi công cụ dev/mock UI phải được bọc trong cờ môi trường dev (`process.env.NODE_ENV !== 'production'` hoặc `NEXT_PUBLIC_UI_DEV_MODE`) để không ảnh hưởng đến production build.
- **Branch Scope & No Push Main**: Chỉ lập trình và push code lên nhánh cá nhân của service đó (`feature/...`), **TUYỆT ĐỐI KHÔNG PUSH LÊN NHÁNH `main`**.
- **Pull Main Before Coding**: Trước khi lập trình bất kỳ tính năng mới nào, **BẮT BUỘC** phải pull code mới nhất từ `main` về (`git pull origin main`) để tránh xung đột và code bị outdated.
- **English Commit Messages**: All git commit messages **MUST be written in English** (e.g. `feat: ...`, `fix: ...`).
- **No Unrequested Commits**: KHÔNG tự động thực hiện `git add` hay `git commit` trừ khi được người dùng chỉ định rõ ràng.
- **Mandatory Pre-Merge Deploy Checklist**: Trước khi tạo PR hoặc merge vào `develop`/`main`, agent **BẮT BUỘC** phải rà soát và thực thi toàn bộ danh sách kiểm định tại [`docs/DEPLOY_CHECKLIST.md`](docs/DEPLOY_CHECKLIST.md) (bao gồm Backend `mvn test`, Frontend `npm run build`, và GitNexus `detect-changes`).

## DB Schema & Planning Rules
- **Đồng bộ DBML**: Mỗi khi lập trình xong một tính năng có bổ sung/chỉnh sửa DB Schema (JPA Entity, Flyway Migration, bảng/cột mới), **BẮT BUỘC** phải cập nhật lại sơ đồ DBML tương ứng tại thư mục `.planning/<service_name>/<service_name>-db.dbml`.
- **Thư mục Planning**: Tất cả tài liệu thiết kế, logic nghiệp vụ, và file `.dbml` phải được quản lý tập trung trong thư mục `.planning/` ở gốc dự án phân theo từng service:
  - `.planning/emr-service/`
  - `.planning/consultation-service/`
  - `.planning/prescription-service/`
  - `.planning/identity-service/`
- **Remote DB Default**: Mọi cấu hình kết nối DB phải ưu tiên chạy với Remote Server (`100.116.233.60:5432`). File `application-remote.yml` và `.env` không được commit lên Git.

## Automatic Data Seeding Strategy & Rules
- **Automatic DataInitializer Pattern**: Mọi microservice khi khởi chạy (`CommandLineRunner`) BẮT BUỘC phải tự động kiểm tra và seed dữ liệu mẫu hợp lệ (clean & ready-to-test data) cho ngày hiện tại (`LocalDate.now()`).
- **Quy tắc Xử lý Bản ghi đã tồn tại trong ngày / Master Data**:
  - **Dữ liệu Hàng đợi & Lượt khám theo ngày (`QueueEntry`, `VisitTicket`)**: Thực hiện **Reset / Clear dữ liệu cũ (`deleteAll()`) và seed lại danh sách active mới cho ngày hiện tại** để sau mỗi lần khởi động lại hệ thống luôn có hàng đợi sạch sẵn sàng cho việc test.
  - **Dữ liệu Danh mục & Master Data (`Patient`, `User`, `Drug`, `Department`, `Room`, `DoctorProfile`, `Config`)**: Sử dụng **Idempotent Seeding**: Ngoại trừ dữ liệu hàng đợi thay đổi theo ngày, tất cả các dữ liệu danh mục tĩnh/master data **chỉ khởi tạo 1 lần (kiểm tra `existsById` / `findByCode`), nếu đã có bản ghi rồi thì KHÔNG tạo thêm bản ghi trùng lặp**, không làm tăng rác CSDL và không làm crash ứng dụng.
- **Nguồn dữ liệu seed chuẩn**:
  - `careflow-patient-service`: Seed 6 bệnh nhân mẫu (`f0000001-0000-0000-0000-000000000001` đến `...0006`) đầy đủ tiền sử y tế, dị ứng thuốc và thẻ BHYT.
  - `careflow-queue-service`: Reset và seed danh sách lượt chờ khám active trong ngày cho `ROOM-01` (`NOI-001` đến `NOI-005`), lượt Cận lâm sàng (`LAB-HEMATOLOGY-01`), và lượt Quầy phát thuốc (`PHARMACY-MAIN-01`).
  - `careflow-hospital-directory-service`: Seed 11 Khoa chuyên môn (`NOI_TONG_QUAT`, `NHI`...), 12 Phòng khám/CLS (`ROOM-01` đến `ROOM-11`, `LAB-HEMATOLOGY-01`, `PHARMACY-MAIN-01`) và 6 Hồ sơ Bác sĩ mẫu.
  - `careflow-prescription-service`: Seed danh mục thuốc mẫu (`drugs_dictionary`).
  - `careflow-identity-service`: Seed tài khoản nội bộ & bệnh nhân mẫu (`PATIENT`, `DOCTOR`, `STAFF`, `LAB_TECHNICIAN`, `ADMIN`).
- **Quy tắc khi tạo tính năng/Entity mới**: Mỗi khi phát triển tính năng hoặc entity mới có danh sách/hàng đợi, BẮT BUỘC phải bổ sung logic seed data tương ứng vào lớp `DataInitializer.java` của microservice đó để mỗi lần chạy lại hệ thống đều có dữ liệu test tức thì.

## UI & Master Data Selection Controls Rule
- **Searchable Combobox & Real Data Only**: Mọi trường chọn dữ liệu Master (như Khoa chuyên môn, Phòng khám, Bác sĩ, Danh mục thuốc...) **BẮT BUỘC phải dùng Combobox/Select có Chips search từ Real Data API** (`directoryApi.getDepartments()`, v.v.).
- **Strict Existing Values Only**: Người dùng chỉ được chọn những giá trị đã tồn tại trong CSDL/hệ thống (gõ phím tìm kiếm chỉ để filter nhanh, không cho phép nhập text tự do). Nếu chưa có dữ liệu mới, người dùng bắt buộc phải qua trang quản lý Master Data tương ứng (như `/admin/facility`) để tạo mới rồi quay lại chọn.
- **Outside Click Dismiss**: Mọi dropdown combobox **BẮT BUỘC phải dùng `useRef` + `mousedown` listener để tự động đóng menu (`setShowDropdown(false)`) khi user click ra ngoài**, không được treo menu cố định vĩnh viễn.
- **Custom UI Over Native Select**: **TUYỆT ĐỐI KHÔNG dùng `<select>` HTML mặc định của trình duyệt** (tránh góc vuông thô và highlight cam). Mọi dropdown chọn (Vai trò, Trạng thái, Khoa, Phòng) phải tự dựng Custom Component với bo góc nhẹ (`rounded-lg`/`rounded-xl`), hiệu ứng tím SJD nhạt khi hover và bóng đổ `shadow-lg`.
- **Role Guard & 403 Forbidden Page**: Mọi truy cập vào route trang ngoài phân quyền vai trò hiện tại (`/admin`, `/lab`, `/staff`, `/dashboard`) BẮT BUỘC hiển thị trang Cảnh báo Không có quyền truy cập 403 (`AccessDenied.tsx`) kèm nút quay về trang chính theo vai trò của user, không cho phép hiển thị dữ liệu hoặc âm thầm chuyển hướng.

---

# Behavioral Guidelines (LLM Coding)

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

## Hướng dẫn sử dụng — nguồn duy nhất

- Mọi hướng dẫn thao tác người dùng và các luồng end-to-end phải đặt trong `huong-dan-su-dung/` ở gốc repo; mục lục là `huong-dan-su-dung/README.md`.
- Khi sửa chức năng/UI/API/quyền/trạng thái/dữ liệu demo, bắt buộc rà soát và cập nhật các bước, điều kiện, kết quả mong đợi và cách lặp lại liên quan trong cùng commit/PR; ghi mốc thay đổi ở `huong-dan-su-dung/CHANGELOG.md`. Không để code và hướng dẫn lệch nhau.
- Tài khoản/mật khẩu demo công khai chỉ quản lý tại `huong-dan-su-dung/01-tai-khoan-va-du-lieu.md`; không đưa token, secret MFA, recovery code, cấu hình private hoặc thông tin người thật lên Git.
- Không tạo/copy thêm hướng dẫn sử dụng trong service, `docs/` hoặc `.planning/`; README/đường dẫn cũ chỉ dẫn tới trang chuẩn. Contract thiết kế và báo cáo kiểm thử vẫn giữ đúng thư mục chuyên môn, không coi chúng là bản hướng dẫn thay thế.
- Khi chưa kiểm tra đầy đủ một nhánh E2E hoặc code runtime chưa được phát hành cùng tài liệu, phải ghi rõ phạm vi, phiên bản và phần còn chưa nghiệm thu.
