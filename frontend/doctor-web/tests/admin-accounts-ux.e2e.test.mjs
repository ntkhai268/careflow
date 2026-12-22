import { before, after, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { setup, choose, account, doctor } from './helpers/admin-fixture.mjs';
let browser;
before(async()=>{browser=await chromium.launch({channel:'chrome',headless:true});});
after(async()=>{await browser?.close();});
async function run(options,fn){const s=await setup(browser,'accounts',options);try{s.page.setDefaultTimeout(15000);await s.page.getByRole("heading",{name:"Tài khoản nội bộ",exact:true}).waitFor();await fn(s);assert.deepEqual(s.errors,[]);}finally{await s.close();}}
test('Lọc server về trang đầu và giữ lọc khi cập nhật',async()=>run({accounts:Array.from({length:26},(_,i)=>({...account,id:`user-${i}`,username:`doctor-${i}`}))},async({page,requests})=>{
 await page.getByRole('button',{name:'Trang sau',exact:true}).click();
 await choose(page,'Lọc vai trò','Bác sĩ');await choose(page,'Lọc trạng thái','Hoạt động');
 await page.getByRole('button',{name:'Tìm kiếm',exact:true}).click();
 await page.getByText('Trang 1',{exact:true}).waitFor();
 await page.getByRole('button',{name:'Khóa',exact:true}).first().click();await page.getByRole('button',{name:'Xác nhận',exact:true}).click();
 await page.getByRole('dialog').waitFor({state:'hidden'});
 const q=new URLSearchParams(requests.filter(r=>r.path==='/api/users/staff').at(-1).query);assert.equal(q.get('role'),'DOCTOR');assert.equal(q.get('status'),'ACTIVE');assert.equal(q.get('page'),'0');
}));
test('DISABLED có nút khôi phục',async()=>run({accountStatus:'DISABLED'},async({page})=>{await page.getByRole('button',{name:'Khôi phục',exact:true}).waitFor();}));
test('Readiness theo hồ sơ hợp lệ và bước tiếp tục',async()=>run({accounts:[account,{...account,id:'missing',username:'missing',passkeyCount:0},{...account,id:'wrong',username:'wrong'}],doctors:[doctor,{...doctor,id:'wrong-profile',userId:'wrong',assignedRoomId:'LAB-01'}]},async({page})=>{
 const rows=page.locator('tbody tr');await rows.first().getByText('Sẵn sàng',{exact:true}).waitFor();
 await rows.nth(1).getByText('Cần phân công',{exact:true}).waitFor();await rows.nth(2).getByText('Cần phân công',{exact:true}).waitFor();
}));
test('Lỗi directory không kết luận sẵn sàng',async()=>run({failRead:'/api/directory/rooms',accounts:[account]},async({page})=>{await page.locator('tbody').getByText('Chưa xác định',{exact:true}).waitFor();}));
test('Mobile hướng dẫn đóng và thao tác nằm trong màn hình',async()=>run({width:390,accounts:[account]},async({page})=>{
 const guide=page.getByText('Hướng dẫn',{exact:true});await guide.waitFor();assert.equal(await guide.evaluate(el=>el.parentElement.open),false);
 const button=page.getByRole('button',{name:'Phân công',exact:true});const box=await button.boundingBox();assert.ok(box.x>=0&&box.x+box.width<=390);await button.click();await page.getByRole('dialog').waitFor();
}));

test('Readiness vai trò và phân công không hợp lệ',async()=>run({accounts:[
 {...account,id:'admin-ready',role:'ADMIN',username:'admin-ready'},
 {...account,id:'lab-ready',role:'LAB_TECHNICIAN',username:'lab-ready'},
 {...account,id:'staff-mismatch',role:'STAFF',username:'staff-mismatch'},
 {...account,id:'no-key',role:'ADMIN',username:'no-key',passkeyCount:0},
 {...account,id:'inactive-profile',username:'inactive-profile'},
],doctors:[{...doctor,userId:'inactive-profile',isActive:false}],assignments:[
 {id:'a1',userId:'lab-ready',departmentCode:'NOI',roomId:'LAB-01',isActive:true},
 {id:'a2',userId:'staff-mismatch',departmentCode:'NHI',roomId:'ROOM-01',isActive:true}
]},async({page})=>{
 const rows=page.locator('tbody tr');
 for(const index of [0,1])await rows.nth(index).getByText('Sẵn sàng',{exact:true}).waitFor();
 for(const index of [2,4])await rows.nth(index).getByText('Cần phân công',{exact:true}).waitFor();
 await rows.nth(3).getByText('Cần passkey',{exact:true}).waitFor();
 assert.equal(await rows.nth(3).getByRole('link',{name:'Cấp passkey',exact:true}).getAttribute('href'),'/admin/security');
}));
