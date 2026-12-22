import { before, after, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { setup, choose } from './helpers/admin-fixture.mjs';
let browser;
before(async()=>{browser=await chromium.launch({channel:'chrome',headless:true});});
after(async()=>{await browser?.close();});
async function run(route,options,fn){const s=await setup(browser,route,options);try{await fn(s);assert.deepEqual(s.errors,[]);}finally{await s.close();}}
test('Thu hồi xác nhận riêng, hủy không ghi, lỗi giữ lý do',async()=>run('handovers',{failWrites:409},async({page,writes})=>{
 await page.getByRole('textbox',{name:'Lý do cấp quyền',exact:true}).fill('Lý do cấp đang soạn');
 await page.getByRole('button',{name:'Thu hồi quyền',exact:true}).click();const d=page.getByRole('dialog');await d.waitFor();
 assert.match(await d.innerText(),/Bác sĩ tổng hợp/);assert.match(await d.innerText(),/NOI/);assert.match(await d.innerText(),/ROOM-01/);assert.equal(writes.length,0);
 await d.getByRole('button',{name:'Hủy',exact:true}).click();assert.equal(writes.length,0);
 await page.getByRole('button',{name:'Thu hồi quyền',exact:true}).click();await d.getByRole('textbox',{name:'Lý do thu hồi',exact:true}).fill('Thu hồi tổng hợp');await d.getByRole('button',{name:'Xác nhận',exact:true}).click();await d.getByRole('alert').waitFor();assert.equal(await d.getByRole('textbox').inputValue(),'Thu hồi tổng hợp');assert.equal(await page.getByRole('textbox',{name:'Lý do cấp quyền',exact:true}).inputValue(),'Lý do cấp đang soạn');assert.equal(writes[0].body.note,'Thu hồi tổng hợp');
}));
test('Ngừng nguồn có xác nhận mục tiêu và lỗi tại chỗ',async()=>run('ai-sources',{failWrites:409},async({page,writes})=>{
 await page.getByRole('button',{name:'Ngừng dùng nguồn'}).click();const d=page.getByRole('dialog');await d.waitFor();assert.match(await d.innerText(),/Nguồn tổng hợp/);assert.match(await d.innerText(),/TEST-1/);assert.match(await d.innerText(),/Nội/);assert.equal(writes.length,0);await d.getByRole('button',{name:'Hủy',exact:true}).click();assert.equal(writes.length,0);await page.getByRole('button',{name:'Ngừng dùng nguồn'}).click();await d.getByRole('button',{name:'Xác nhận',exact:true}).click();await d.getByRole('alert').waitFor();
}));
test('Nhập nguồn thành công xóa form và liên kết bản mới',async()=>run('ai-sources',{},async({page})=>{
 await page.getByLabel('Tên tài liệu',{exact:true}).fill('Nguồn mới');await page.getByLabel('Phiên bản/ngày ban hành').fill('TEST-2');await page.getByLabel('URL nguồn HTTPS').fill('https://example.test/new');await choose(page,'Khoa áp dụng','Nội');await page.getByLabel('Nội dung nguồn').fill('Nội dung tổng hợp');await page.getByRole('button',{name:'Nhập nguồn'}).click();await page.getByRole('status').filter({hasText:'Đã nhập'}).waitFor();assert.equal(await page.getByLabel('Tên tài liệu',{exact:true}).inputValue(),'');await page.getByRole('link',{name:'Xem bản mới'}).click();assert.equal(new URL(page.url()).hash,'#source-new-synthetic-source');
}));
test('Facility dialog có nhãn, Escape và trả focus',async()=>run('facility',{},async({page,writes})=>{
 const open=page.getByRole('button',{name:'+ Thêm khoa',exact:true});await open.click();const d=page.getByRole('dialog');await d.waitFor();await d.getByLabel('Mã Khoa',{exact:true}).fill('TEST');await d.getByLabel('Tên Khoa chuyên môn',{exact:true}).fill('Khoa thử');await page.keyboard.press('Escape');await d.waitFor({state:'hidden'});assert.equal(await open.evaluate(el=>el===document.activeElement),true);assert.equal(writes.length,0);
}));
test('Facility phòng và bác sĩ có nhãn, dropdown Escape giữ dialog',async()=>run('facility',{},async({page,writes})=>{
 await page.getByRole('button',{name:'+ Thêm phòng',exact:true}).click();const d=page.getByRole('dialog');await d.getByLabel('Mã Phòng',{exact:true}).fill('TEST-ROOM');await d.getByLabel('Tên phòng hiển thị',{exact:true}).fill('Phòng thử');await d.getByRole('combobox',{name:'Khoa trực thuộc',exact:true}).click();await page.keyboard.press('Escape');assert.equal(await d.isVisible(),true);await page.keyboard.press('Escape');await d.waitFor({state:'hidden'});
 await page.getByRole('button',{name:'Sửa hồ sơ',exact:true}).click();await d.getByLabel('Họ và Tên Bác sĩ',{exact:true}).fill('Tên thử');for(const label of ['Mã Tài khoản (User ID từ Identity)','Học hàm / Học vị','Số CCHN','Chuyên khoa sâu'])assert.equal(await d.getByLabel(label,{exact:true}).count(),1);await page.keyboard.press('Escape');await d.waitFor({state:'hidden'});assert.equal(writes.length,0);
}));
test('Cấp và thu hồi có thông báo kết quả',async()=>run('handovers',{},async({page,writes})=>{
 await choose(page,'Bác sĩ được ủy quyền','Bác sĩ tổng hợp');await page.getByLabel('Lý do cấp quyền',{exact:true}).fill('Cấp tổng hợp');await page.getByRole('button',{name:'Cấp quyền điều phối',exact:true}).click();await page.getByRole('status').filter({hasText:'Đã cấp quyền'}).waitFor();await page.getByRole('button',{name:'Thu hồi quyền',exact:true}).click();const d=page.getByRole('dialog');await d.getByLabel('Lý do thu hồi',{exact:true}).fill('Thu hồi tổng hợp');await d.getByRole('button',{name:'Xác nhận',exact:true}).click();await page.getByRole('status').filter({hasText:'Đã thu hồi quyền'}).waitFor();assert.equal(writes.length,2);
}));
test('Lỗi nhập nguồn giữ toàn bộ form',async()=>run('ai-sources',{failWrites:409},async({page})=>{
 await page.getByLabel('Tên tài liệu',{exact:true}).fill('Nguồn lỗi');await page.getByLabel('Phiên bản/ngày ban hành').fill('TEST-2');await page.getByLabel('URL nguồn HTTPS').fill('https://example.test/new');await choose(page,'Khoa áp dụng','Nội');await page.getByLabel('Nội dung nguồn').fill('Nội dung tổng hợp');await page.getByRole('button',{name:'Nhập nguồn'}).click();await page.getByRole('alert').waitFor();assert.equal(await page.getByLabel('Tên tài liệu',{exact:true}).inputValue(),'Nguồn lỗi');assert.equal(await page.getByLabel('Nội dung nguồn').inputValue(),'Nội dung tổng hợp');
}));
test('Cấp quyền đang gửi khóa nội dung tránh xóa nháp mới',async()=>run('handovers',{},async({page})=>{
 let release;const gate=new Promise(resolve=>{release=resolve;});await page.route('**/api/consultations/handovers/coordinators*',async route=>{if(route.request().method()==='POST'){await gate;await route.fallback();}else await route.fallback();});
 await choose(page,'Bác sĩ được ủy quyền','Bác sĩ tổng hợp');const note=page.getByLabel('Lý do cấp quyền',{exact:true});await note.fill('Đang cấp');await page.getByRole('button',{name:'Cấp quyền điều phối',exact:true}).click();try{await page.waitForTimeout(100);assert.equal(await page.getByRole('textbox',{name:/Lý do cấp quyền/}).isDisabled(),true);}finally{release();}
}));
test('Nhập nguồn đang gửi khóa form',async()=>run('ai-sources',{},async({page})=>{
 let release;const gate=new Promise(resolve=>{release=resolve;});await page.route('**/api/ai/knowledge',async route=>{if(route.request().method()==='POST'){await gate;await route.fallback();}else await route.fallback();});
 await page.getByLabel('Tên tài liệu',{exact:true}).fill('Nguồn đang gửi');await page.getByLabel('Phiên bản/ngày ban hành').fill('TEST-2');await page.getByLabel('URL nguồn HTTPS').fill('https://example.test/new');await choose(page,'Khoa áp dụng','Nội');await page.getByLabel('Nội dung nguồn').fill('Nội dung tổng hợp');await page.getByRole('button',{name:'Nhập nguồn'}).click();try{await page.waitForTimeout(100);assert.equal(await page.getByLabel('Nội dung nguồn').isDisabled(),true);}finally{release();}
}));
