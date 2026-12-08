const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {chromium}=require('playwright');
test('shows structured allergy warnings returned by the clinical service',async()=>{
 const source=readFileSync('../../careflow-identity-service/src/main/java/com/careflow/identity/config/DataInitializer.java','utf8');
 const pw=source.match(/passwordEncoder\.encode\("([^"]+)"\)/)[1];
 const browser=await chromium.launch({headless:true,channel:'chrome'});
 try {const p=await browser.newPage({viewport:{width:1440,height:1000}});
 await p.goto('http://localhost:3000/login',{waitUntil:'networkidle'}); await p.locator('#email').fill('an@careflow.vn'); await p.locator('#password').fill(pw);
 await Promise.all([p.waitForResponse(r=>r.url().includes('/api/session/login')&&r.status()===200),p.locator('button[type=submit]').click()]);
 await p.goto('http://localhost:3000/consultation/192ba78e-7ed6-43c3-b32e-e84f17161b0b',{waitUntil:'networkidle'});
 await p.getByRole('button',{name:/6\. Trợ lý AI/}).click();
 await p.route('**/api/ai/clinical-suggestions', route=>route.fulfill({status:200,json:{status:200,data:{interactionId:'fixture',mode:'TEST',summary:'Kết quả mô phỏng',suggestions:[],missingInformation:[],warnings:['CHỐNG CHỈ ĐỊNH DỊ ỨNG TRỰC TIẾP: cảnh báo thử nghiệm'],disclaimer:'Dữ liệu kiểm thử',model:{provider:'test',name:'test',version:'1'}}}}));
 await p.getByPlaceholder('Nhập câu hỏi lâm sàng, biệt dược, liều dùng hoặc tra cứu phác đồ...').fill('Kiểm tra dị ứng mô phỏng');
 await p.getByRole('button',{name:'Tra cứu',exact:true}).click();
 await p.getByText('Kết quả mô phỏng',{exact:true}).waitFor({timeout:10000});
 assert.equal(await p.getByText('CHỐNG CHỈ ĐỊNH DỊ ỨNG TRỰC TIẾP: cảnh báo thử nghiệm',{exact:true}).count(),1);
 } finally {await browser.close();}
});

test('shows every structured warning even without a prescription',async()=>{
 const source=readFileSync('../../careflow-identity-service/src/main/java/com/careflow/identity/config/DataInitializer.java','utf8');
 const pw=source.match(/passwordEncoder\.encode\("([^"]+)"\)/)[1]; const browser=await chromium.launch({headless:true,channel:'chrome'});
 try {const p=await browser.newPage();await p.goto('http://localhost:3000/login',{waitUntil:'networkidle'});await p.locator('#email').fill('an@careflow.vn');await p.locator('#password').fill(pw);
 await Promise.all([p.waitForResponse(r=>r.url().includes('/api/session/login')&&r.status()===200),p.locator('button[type=submit]').click()]);
 await p.route('**/api/prescriptions/consultation/**',r=>r.fulfill({status:200,json:{status:200,data:[]}}));
 await p.goto('http://localhost:3000/consultation/192ba78e-7ed6-43c3-b32e-e84f17161b0b',{waitUntil:'networkidle'}); await p.getByRole('button',{name:/6\. Trợ lý AI/}).click();
 await p.route('**/api/ai/clinical-suggestions',r=>r.fulfill({status:200,json:{status:200,data:{interactionId:'fixture',mode:'TEST',summary:'Kết quả mô phỏng',suggestions:[],missingInformation:[],warnings:['DDI kiểm thử','Dị ứng kiểm thử','Cảnh báo khác kiểm thử'],disclaimer:'Kiểm thử',model:{provider:'test',name:'test',version:'1'}}}}));
 await p.getByPlaceholder('Nhập câu hỏi lâm sàng, biệt dược, liều dùng hoặc tra cứu phác đồ...').fill('Kiểm tra mô phỏng');await p.getByRole('button',{name:'Tra cứu',exact:true}).click();await p.getByText('Kết quả mô phỏng',{exact:true}).waitFor({timeout:10000});
 for(const warning of ['DDI kiểm thử','Dị ứng kiểm thử','Cảnh báo khác kiểm thử']) assert.equal(await p.getByText(warning,{exact:true}).count(),1);
 } finally {await browser.close();}
});

test('forwards synthetic allergy context to the live AI backend and renders its warning',async()=>{
 const source=readFileSync('../../careflow-identity-service/src/main/java/com/careflow/identity/config/DataInitializer.java','utf8');
 const pw=source.match(/passwordEncoder\.encode\("([^"]+)"\)/)[1]; const browser=await chromium.launch({headless:true,channel:'chrome'});
 try {const p=await browser.newPage({viewport:{width:1440,height:1000}});p.setDefaultTimeout(45000);
 await p.goto('http://localhost:3000/login',{waitUntil:'networkidle'});await p.locator('#email').fill('an@careflow.vn');await p.locator('#password').fill(pw);
 await Promise.all([p.waitForResponse(r=>r.url().includes('/api/session/login')&&r.status()===200),p.locator('button[type=submit]').click()]);
 await p.goto('http://localhost:3000/consultation/192ba78e-7ed6-43c3-b32e-e84f17161b0b',{waitUntil:'networkidle'});await p.getByRole('button',{name:/6\. Trợ lý AI/}).click();
 let backendBody;
 await p.route('**/api/ai/clinical-suggestions',async route=>{
  const requestBody=route.request().postDataJSON();
  requestBody.pageData=JSON.stringify({diagnosis:'Viêm mũi họng cấp (fixture E2E)',symptoms:'Đau họng nhẹ (fixture E2E)',allergyNotes:'Penicillin (CRITICAL)',prescribedDrugs:'Amoxicillin 500mg (1 viên)'});
  const response=await route.fetch({postData:JSON.stringify(requestBody)});backendBody=await response.json();await route.fulfill({response,body:JSON.stringify(backendBody)});
 });
 await p.getByPlaceholder('Nhập câu hỏi lâm sàng, biệt dược, liều dùng hoặc tra cứu phác đồ...').fill('Kiểm tra chống chỉ định dị ứng trực tiếp giữa Penicillin và Amoxicillin trong dữ liệu kiểm thử.');
 const [response]=await Promise.all([p.waitForResponse(r=>r.url().includes('/api/ai/clinical-suggestions')),p.getByRole('button',{name:'Tra cứu',exact:true}).click()]);
 assert.equal(response.status(),200);await p.getByText('Kết quả phân tích lâm sàng:',{exact:true}).waitFor();
 const warnings=backendBody?.data?.warnings||[];const warning=warnings.find(w=>w.includes('CHỐNG CHỈ ĐỊNH DỊ ỨNG TRỰC TIẾP'));
 assert.ok(warning,`Live backend did not return a structured allergy warning: ${JSON.stringify({mode:backendBody?.data?.mode,warnings})}`);
 await p.getByRole('alert').getByText(warning,{exact:true}).waitFor();
 await p.screenshot({path:'../../docs/e2e-evidence/2026-12-04/237-web-rag-live-backend-warning.png'});
 } finally {await browser.close();}
});
