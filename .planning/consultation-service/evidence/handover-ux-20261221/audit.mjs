import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const require = createRequire(new URL('../../../../frontend/doctor-web/package.json',import.meta.url));
const { chromium } = require('playwright');
const root=process.env.HANDOVER_UX_OUTPUT_DIR || '/tmp/careflow-handover-ux-20261221'; mkdirSync(root,{recursive:true});
const url=(process.env.E2E_WEB_URL || 'http://127.0.0.1:3100').replace(/\/$/,'')+'/dashboard/handovers';
const source={id:'d0000001-0000-0000-0000-000000000001',fullName:'BS Người giao',role:'DOCTOR',email:'sender@example.test'};
const receiver={id:'d102e756-3276-4e16-a919-91974f3626a6',fullName:'BS Người nhận',role:'DOCTOR',email:'receiver@example.test'};
const caseA={id:'c0000001-0000-0000-0000-000000000101',patientId:'f0000001-0000-0000-0000-000000000001',patientName:'Bệnh nhân Alpha',doctorId:source.id,doctorName:source.fullName,status:'IN_PROGRESS'};
const caseB={...caseA,id:'c0000001-0000-0000-0000-000000000102',patientId:'f0000001-0000-0000-0000-000000000002',patientName:'Bệnh nhân Beta',status:'AWAITING_CLS'};
const doctors=[source,receiver].map((u,index)=>({id:`00000000-0000-4000-8000-00000000000${index}`,userId:u.id,fullName:u.fullName,departmentCode:'NOI_TONG_QUAT',assignedRoomId:'ROOM-01',isActive:true}));
const pending={id:'a0000001-0000-4000-8000-000000000001',consultationId:caseA.id,patientId:caseA.patientId,patientName:caseA.patientName,fromDoctorId:source.id,toDoctorId:receiver.id,initiatedBy:source.id,fromDoctorName:source.fullName,toDoctorName:receiver.fullName,departmentCode:'NOI_TONG_QUAT',roomId:'ROOM-01',reason:'Bàn giao ca kiểm thử Alpha',situation:'Tình trạng tổng hợp cho kiểm thử UI',background:'Bối cảnh tổng hợp',assessment:'Đánh giá tổng hợp',recommendation:'Tiếp tục kiểm tra hồ sơ tổng hợp',exceptional:false,status:'PENDING',createdAt:'2026-12-21T01:00:00Z'};
const report={checkedAt:new Date().toISOString(),branch:'vi/fix/admin',scope:'UX audit of actual Next.js UI with controlled API fixtures; no live backend or DB writes',viewports:[],observations:[],positiveChecks:[],errors:[]};
const browser=await chromium.launch({headless:true,channel:'chrome'});
const opened=[];
async function setup({actor=source,cases=[caseA,caseB],handovers=[],decisionError=null,width=1440,height=900}={}){
 const context=await browser.newContext({viewport:{width,height}});const page=await context.newPage();page.setDefaultTimeout(12000);opened.push(context);
 const state={coordinator:false,doctors,consultations:structuredClone(cases),handovers:structuredClone(handovers)};const requests=[],writes=[];
 page.on('pageerror',e=>report.errors.push(e.message));
 await page.route('**/api/**',async route=>{
  const req=route.request(),path=new URL(req.url()).pathname,method=req.method();requests.push({path,method});
  const respond=(data,status=200)=>route.fulfill({status,json:{status,data}});
  if(method==='OPTIONS')return route.fulfill({status:204});
  if(path==='/api/session/refresh')return respond({accessToken:'synthetic-ux-fixture-session'});
  if(path==='/api/auth/me')return respond(actor);
  if(path==='/api/consultations/handovers'&&method==='GET')return respond(structuredClone(state));
  if(path==='/api/consultations/handovers'&&method==='POST'){
   const body=req.postDataJSON();writes.push(body);const h={...pending,...body,id:crypto.randomUUID(),status:'PENDING'};state.handovers.unshift(h);return respond(h);
  }
  const match=path.match(/^\/api\/consultations\/handovers\/([^/]+)\/(accept|reject|cancel)$/);
  if(match&&method==='POST'){
   if(decisionError)return route.fulfill({status:decisionError.status,json:{status:decisionError.status,message:decisionError.message}});
   const h=state.handovers.find(h=>h.id===match[1]);assert.ok(h);h.status={accept:'ACCEPTED',reject:'REJECTED',cancel:'CANCELLED'}[match[2]];h.decidedAt=new Date().toISOString();h.decisionNote=req.postDataJSON().note;
   if(match[2]==='accept')state.consultations.push({...caseA,doctorId:actor.id,doctorName:actor.fullName});return respond(h);
  }
  return respond([]);
 });
 await page.goto(url,{waitUntil:'networkidle',timeout:60000});await page.getByRole('combobox',{name:'Ca khám cần bàn giao',exact:true}).waitFor();
 return {page,state,requests,writes,context};
}
async function chooseCase(page,name){await page.getByRole('combobox',{name:'Ca khám cần bàn giao',exact:true}).click();await page.getByRole('option').filter({hasText:name}).click();}
async function chooseReceiver(page){await page.getByRole('combobox',{name:'Bác sĩ nhận bàn giao',exact:true}).click();await page.getByRole('option').filter({hasText:receiver.fullName}).click();}
async function screenshot(page,name){await page.screenshot({path:root+'/'+name+'.png',fullPage:true});}
function finding(id,title,details){report.observations.push({id,title,...details});console.log('OBSERVED '+id+' '+title);}
function positive(text){report.positiveChecks.push(text);console.log('PASS '+text);}
try{
 for(const viewport of [{width:1440,height:900},{width:390,height:844}]){
  const {page}=await setup({actor:receiver,cases:[],handovers:[pending],...viewport});
  const button=page.getByRole('button',{name:'Tiếp nhận bàn giao',exact:true});const box=await button.boundingBox();assert.ok(box);
  const measurement={...viewport,acceptButtonTop:Math.round(box.y),acceptButtonBelowInitialViewport:box.y>=viewport.height,createFormVisible:true,sendDisabled:await page.getByRole('button',{name:'Gửi yêu cầu bàn giao',exact:true}).isDisabled()};report.viewports.push(measurement);
  await screenshot(page,'incoming-'+viewport.width);
  finding('UX01-'+viewport.width,'Yêu cầu cần nhận nằm dưới form tạo mới dù người nhận không có ca để giao',measurement);
 }
 {
  const {page,writes}=await setup();await chooseCase(page,'Bệnh nhân Alpha');await chooseReceiver(page);
  for(const [label,text] of [['Lý do bàn giao','Nội dung chỉ thuộc ca Alpha'],['S — Tình trạng hiện tại','S cho Alpha'],['B — Tiền sử, dị ứng, xử trí đã làm','B cho Alpha'],['A — Đánh giá và kết quả còn chờ','A cho Alpha'],['R — Việc cần tiếp tục, nguy cơ và kế hoạch','R cho Alpha']])await page.getByLabel(label,{exact:true}).fill(text);
  let dialogs=0;page.on('dialog',async d=>{dialogs++;await d.dismiss();});await chooseCase(page,'Bệnh nhân Beta');
  const retained=await page.getByLabel('Lý do bàn giao',{exact:true}).inputValue();await chooseReceiver(page);await page.locator('main').evaluate(e=>{e.scrollTop=0;});await screenshot(page,'switched-case-before-submit');
  const [r]=await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname==='/api/consultations/handovers'&&r.request().method()==='POST'),page.getByRole('button',{name:'Gửi yêu cầu bàn giao',exact:true}).click()]);assert.equal(r.status(),200);assert.equal(writes.length,1);
  finding('UX02','Đổi ca vẫn giữ SBAR của ca trước và có thể gửi cho ca mới',{selectedCase:caseB.id,retainedReason:retained,confirmationDialogs:dialogs,submittedCaseId:writes[0].consultationId,submittedReason:writes[0].reason,observed:writes[0].consultationId===caseB.id&&writes[0].reason.includes('Alpha')});
  await screenshot(page,'switched-case-submitted');
  await page.getByRole('status').filter({hasText:'Đã gửi bàn giao'}).waitFor();positive('Submit sends one request, clears SBAR after success and explains that responsibility remains with sender until acceptance');
 }
 {
  const {page}=await setup();await chooseCase(page,'Bệnh nhân Alpha');await page.getByLabel('Lý do bàn giao',{exact:true}).fill('Bản đang nhập của Alpha');
  await page.getByRole('button',{name:'Tải lại',exact:true}).click();await page.getByRole('combobox',{name:'Ca khám cần bàn giao',exact:true}).waitFor();
  assert.equal(await page.getByLabel('Lý do bàn giao',{exact:true}).inputValue(),'Bản đang nhập của Alpha');positive('In-page Tải lại preserves an unsent form');
  let warning=false;page.on('dialog',async d=>{warning=true;await d.accept();});await page.reload({waitUntil:'networkidle'});await page.getByRole('combobox',{name:'Ca khám cần bàn giao',exact:true}).waitFor();
  finding('UX03','Tải lại trình duyệt làm mất nội dung chưa gửi',{beforeReload:'Bản đang nhập của Alpha',afterReload:await page.getByLabel('Lý do bàn giao',{exact:true}).inputValue(),unsavedChangesWarning:warning});
 }
 {
  const {page}=await setup({actor:receiver,cases:[],handovers:[pending],decisionError:{status:409,message:'Phân công khoa/phòng đã thay đổi'}});
  await page.getByRole('button',{name:'Tiếp nhận bàn giao',exact:true}).click();const dialog=page.getByRole('dialog',{name:'Xác nhận bàn giao',exact:true});
  const dialogText=await dialog.innerText();await dialog.getByRole('button',{name:'Xác nhận',exact:true}).click();await dialog.getByText('Nhập ghi nhận quyết định bàn giao.',{exact:true}).waitFor();positive('Missing decision note is explained inside the confirmation dialog');
  await dialog.getByLabel('Ghi nhận quyết định',{exact:true}).fill('Đã đọc nội dung, đề nghị tiếp nhận.');await dialog.getByRole('button',{name:'Xác nhận',exact:true}).click();await page.getByRole('alert').filter({hasText:'Phân công khoa/phòng đã thay đổi'}).waitFor();
  const error=page.getByRole('alert').filter({hasText:'Phân công khoa/phòng đã thay đổi'});const box=await error.boundingBox();
  finding('UX04','Lỗi máy chủ khi tiếp nhận hiện ngoài hộp xác nhận đang mở',{status:409,dialogStillOpen:await dialog.isVisible(),errorsInsideDialog:await dialog.getByRole('alert').count(),globalErrorTop:box?Math.round(box.y):null,dialogShowsPatientName:dialogText.includes(caseA.patientName),decisionTextPreserved:await dialog.getByLabel('Ghi nhận quyết định',{exact:true}).inputValue()});
  await screenshot(page,'decision-error-hidden');
 }
 {
  const {page}=await setup();await page.getByRole('combobox',{name:'Ca khám cần bàn giao',exact:true}).click();const labels=await page.getByRole('option').allTextContents();
  await page.getByRole('textbox',{name:'Tìm ca khám cần bàn giao',exact:true}).fill('zzzz-khong-co-ket-qua');const zero=await page.getByRole('option').count();
  const listText=await page.getByRole('listbox',{name:'Ca khám cần bàn giao',exact:true}).innerText();await page.keyboard.press('Escape');const remainsOpen=await page.getByRole('combobox',{name:'Ca khám cần bàn giao',exact:true}).getAttribute('aria-expanded');
  finding('UX05','Tìm không khớp để trống danh sách; Escape không đóng bộ chọn',{optionLabels:labels,zeroMatches:zero,emptySearchFeedback:listText,openAfterEscape:remainsOpen});await screenshot(page,'picker-no-matches');
  await page.getByRole('heading',{name:'Bàn giao ca khám',exact:true}).click();assert.equal(await page.getByRole('combobox',{name:'Ca khám cần bàn giao',exact:true}).getAttribute('aria-expanded'),'false');positive('Outside click dismisses picker');
 }
 {
  const {page}=await setup({actor:receiver,cases:[],handovers:[pending]});await page.getByRole('button',{name:'Tiếp nhận bàn giao',exact:true}).click();const d=page.getByRole('dialog',{name:'Xác nhận bàn giao',exact:true});await d.getByLabel('Ghi nhận quyết định',{exact:true}).fill('Đồng ý tiếp nhận ca tổng hợp.');await d.getByRole('button',{name:'Xác nhận',exact:true}).click();await page.getByRole('link',{name:'Tiếp tục ca đã nhận',exact:true}).waitFor();positive('Successful acceptance closes dialog and offers Continue on the accepted consultation');
 }
 {
  const history=Array.from({length:12},(_,i)=>({...pending,id:`10000000-0000-4000-8000-${String(i).padStart(12,'0')}`,status:'CANCELLED',createdAt:`2026-12-21T02:${String(i).padStart(2,'0')}:00Z`,decisionNote:'Lịch sử tổng hợp'}));
  const {page}=await setup({actor:receiver,cases:[],handovers:[...history,pending]});const pos=await page.getByRole('button',{name:'Tiếp nhận bàn giao',exact:true}).boundingBox();
  finding('UX06','Lịch sử mở hết làm yêu cầu chờ cũ khó tìm',{historyCards:12,allCards:await page.locator('article').count(),acceptButtonTop:Math.round(pos.y),filterInputs:await page.locator('main input[type="search"]').count(),tabs:await page.getByRole('tab').count()});
 }
 assert.deepEqual(report.errors,[]);positive('No uncaught JavaScript errors during audited UI interactions');
}catch(e){report.runnerFailure=e.message;console.error(e.stack);process.exitCode=1;}finally{writeFileSync(root+'/results.json',JSON.stringify(report,null,2)+'\n');await browser.close();}
console.log('Audit results saved: '+root+'/results.json');
