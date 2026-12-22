import {test,before,after} from 'node:test';
import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import {setup} from './helpers/admin-fixture.mjs';
let browser;
before(async()=>{browser=await chromium.launch({headless:true,channel:'chrome'});});
after(async()=>{await browser?.close();});
async function open(t,options){const app=await setup(browser,'',options);t.after(async()=>{await app.close();assert.deepEqual(app.errors,[]);});return app;}
test('admin navigation groups include direct pricing link',async t=>{
 const {page}=await open(t);const nav=page.getByRole('navigation',{name:'Danh mục nghiệp vụ',exact:true});
 for(const group of ['Nhân sự','Cơ sở','Vận hành','AI'])await nav.getByText(group,{exact:true}).waitFor();
 assert.equal(await nav.getByRole('link',{name:'Bảng giá',exact:true}).getAttribute('href'),'/admin/services');
});
test('overview has work shortcuts without hiding them when Directory is unavailable',async t=>{
 const {page}=await open(t,{failRead:'/api/directory/doctors'});const main=page.locator('main');
 for(const [name,path] of [['Tài khoản','/admin/accounts'],['Cấp passkey','/admin/security'],['Lịch phòng','/admin/schedule'],['Quyền bàn giao','/admin/handovers'],['Bảng giá','/admin/services']])assert.equal(await main.getByRole('link',{name,exact:true}).getAttribute('href'),path);
 await main.getByRole('alert').waitFor();assert.match(await main.innerText(),/Chưa thể xác định/);
});
