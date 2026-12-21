const base = process.env.E2E_WEB_URL || 'http://127.0.0.1:3100';
const actor = { id:'a0000000-0000-4000-8000-000000000001',username:'admin.synthetic',role:'ADMIN',fullName:'Quản trị tổng hợp',email:'admin@example.test' };
const account = {id:'d0000000-0000-4000-8000-000000000001',username:'doctor.synthetic',email:'doctor@example.test',displayName:'Bác sĩ tổng hợp',role:'DOCTOR',status:'ACTIVE',passkeyCount:1,lastLoginAt:null};
const departments = [{id:'NOI',code:'NOI',name:'Nội',isActive:true},{id:'NHI',code:'NHI',name:'Nhi',isActive:true}];
const rooms = [{id:'ROOM-01',departmentCode:'NOI',displayName:'Phòng Nội',roomType:'CONSULTATION',isActive:true},{id:'ROOM-02',departmentCode:'NHI',displayName:'Phòng Nhi',roomType:'CONSULTATION',isActive:true},{id:'LAB-01',departmentCode:'NOI',displayName:'Xét nghiệm',roomType:'LAB',isActive:true}];
const doctor = {id:'e0000000-0000-4000-8000-000000000001',userId:account.id,fullName:account.displayName,title:'BS',departmentCode:'NOI',assignedRoomId:'ROOM-01',licenseNumber:'SYNTHETIC-001',isActive:true,primaryForBooking:true};
const price = {code:'CONSULTATION',name:'Khám tổng hợp',description:'Fixture',amount:150000,currency:'VND',version:1,active:true,effectiveAt:'2026-12-21T00:00:00Z',estimatedMinutes:15};
const schedule = {roomId:'ROOM-01',version:1,definition:{effectiveFrom:'2026-12-21',timeZone:'Asia/Ho_Chi_Minh',weekdays:[1,2,3,4,5],windows:[{start:'07:30',end:'11:30',slotMinutes:30,capacity:5,onlineCapacity:4}],exceptions:[]},history:[]};
const policy = {version:1,maxCallAttempts:3,schedulerPolicy:'WEIGHTED',config:{avgConsultationMinutes:15,avgResultReviewMinutes:5,nearTurnThreshold:3,missedPolicy:'REQUEUE_BACK',active:true,dynamicWeightsEnabled:false,priorityWaitThresholdMinutes:30,normalWaitThresholdMinutes:60,resultWaitThresholdMinutes:30}};
const grant = {doctorId:account.id,active:true,grantedAt:'2026-12-21T00:00:00Z',grantedBy:actor.id,grantReason:'Ủy quyền tổng hợp'};
const source = {id:'synthetic-source',title:'Nguồn tổng hợp',revision:'TEST-1',department:'NOI',url:'https://example.test/synthetic',content:'Nội dung kiểm thử giao diện, không áp dụng lâm sàng.',hash:'synthetic-hash',status:'DRAFT',synthetic:true,reviewedAt:null,reviewer:null};
const identity = {check:{id:'synthetic-check',status:'PENDING',maskedDocumentNumber:'********0000',createdAt:'2026-12-21T00:00:00Z'},username:'patient.synthetic'};
const timing = {samples:0,meanMinutes:null,p50Minutes:null,p95Minutes:null};
const metrics = {booked:2,arrived:1,scheduledArrivals:1,walkIns:0,completed:1,cancelledBookings:0,cancellationPercent:0,missedVisits:0,missedCalls:0,reviewQueueEntries:0,initialWait:timing,reviewWait:timing,consultationDuration:timing,excludedWaitSamples:0,excludedDurationSamples:0,consultationsMissingContext:0};
const analytics = {from:'2026-12-15',to:'2026-12-21',timezone:'Asia/Ho_Chi_Minh',definitionVersion:'TEST',summary:metrics,daily:[{date:'2026-12-21',metrics}],groups:[],metadata:{dataset:'DEMO',recordCount:2,generatedAt:new Date().toISOString(),first_observed_at:null,last_observed_at:null,rejected_snapshots:0,sources:[],coverageNote:'Dữ liệu tổng hợp kiểm thử UI'}};
const rag = {generated_at:new Date().toISOString(),total_cases:0,ablation:{profiles_order:[],steps:[],wilcoxon_vs_v0:[]},ares_ppi:null,hard_negative:null,hnsw:null,stress_test:null,cases:[]};
const routes = ['', 'accounts','security','identity','facility','services','schedule','handovers','analytics','ai-sources','rag-eval'];



export async function setup(browser, route, options={}) {
 const context = await browser.newContext({viewport:{width:options.width||1440,height:900}});
 const page = await context.newPage(); page.setDefaultTimeout(5000);
 const state = {accounts:structuredClone(options.accounts||[account,{...account,id:actor.id,username:actor.username,role:'ADMIN'}]),departments:structuredClone(departments),rooms:structuredClone(rooms),doctors:structuredClone(options.doctors||[doctor]),assignments:structuredClone(options.assignments||[]),grants:[structuredClone(grant)],prices:[structuredClone(price)],sources:[structuredClone(source)],schedule:structuredClone(schedule),policy:structuredClone(policy)};
 if(options.accountStatus) state.accounts[0].status=options.accountStatus;
 const writes=[],requests=[]; const flags={...options};
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/**',async route=>{
  const req=route.request(),path=new URL(req.url()).pathname,method=req.method(); requests.push({path,method,query:new URL(req.url()).search});
  const ok=(data,status=200)=>route.fulfill({status,json:{status,data}});
  if(method==='OPTIONS')return route.fulfill({status:204});
  if(path==='/api/session/refresh')return ok({accessToken:'synthetic-admin-ui-audit'});
  if(path==='/api/auth/me')return ok({...actor,role:options.role||'ADMIN'});
  if(path==='/api/rag-eval') {
   if(method==='POST') {
    const body=req.postDataJSON();writes.push({path,method,body});
    if(flags.ragRunError)return route.fulfill({status:503,json:{detail:'Dịch vụ kiểm định chưa sẵn sàng'}});
    return route.fulfill({status:200,json:{...body,mode:'SYNTHETIC_UI',abstained:true,top1_rerank_score:null,generated_answer:'Kết quả mô phỏng kiểm thử UI',warnings:[],cited_indices:[],retrieval:null,safety:{},grounding_and_abstention:{},latency:{total_ms:1}}});
   }
   return route.fulfill({status:options.ragError?503:200,json:options.ragError?{error:'Báo cáo chưa sẵn sàng'}:(options.ragReport||rag)});
  }
  if(method!=='GET') {
   const body=req.postDataJSON(); writes.push({path,method,body});
   if(flags.failWrites)return route.fulfill({status:flags.failWrites,json:{message:flags.errorMessage||'Phiên bản đã thay đổi. Tải lại để đối chiếu.'}});
   if(path==='/api/users/staff'){const a={...account,...body,id:'new-synthetic-account',passkeyCount:0};state.accounts.unshift(a);return ok(a,201);}
   if(/^\/api\/users\/[^/]+\/status$/.test(path)){const a=state.accounts.find(a=>path.includes(a.id));a.status=body.status;return ok(a);}
   if(path==='/api/directory/departments'){state.departments.push({...body,isActive:true});return ok(body);}
   if(path.startsWith('/api/directory/departments/')){Object.assign(state.departments.find(d=>path.endsWith(d.code)),body);return ok(body);}
   if(path==='/api/directory/rooms'){state.rooms.push({...body,isActive:true});return ok(body);}
   if(path.startsWith('/api/directory/rooms/'))return ok(body);
   if(path.startsWith('/api/directory/doctors'))return ok({...doctor,...body});
   if(path.startsWith('/api/directory/staff/assignments'))return ok({...body,id:'assignment-synthetic'});
   if(path==='/api/auth/staff-passkeys/grants')return ok({activationCode:'MÃ MÔ PHỎNG — KHÔNG HỢP LỆ'});
   if(path.includes('/identity-document/requests/'))return ok({});
   if(path.endsWith('/coordinators')){state.grants=[{...grant,doctorId:body.doctorId,grantReason:body.reason}];return ok(state.grants[0]);}
   if(path.endsWith('/revoke')){state.grants[0].active=false;state.grants[0].revokeReason=body.note;return ok(state.grants[0]);}
   if(path==='/api/directory/services'){const p={...price,...body,version:body.expectedVersion+1,effectiveAt:new Date().toISOString()};state.prices=[p];return ok(p);}
   if(path.includes('/appointments/schedules/rooms/')){state.schedule={...state.schedule,definition:body.definition,version:body.expectedVersion+1};return ok(state.schedule);}
   if(path.includes('/queues/rooms/'))return ok({...state.policy,version:2,config:body});
   if(path==='/api/queues/hospital-check-in-config')return ok(body);
   if(path==='/api/analytics/reconcile')return ok([]);
   if(path==='/api/analytics/rebuild')return ok({rebuiltRecords:2});
   if(path==='/api/ai/knowledge'){const s={...source,...body,id:'new-synthetic-source'};state.sources.push(s);return ok(s);}
   if(path.endsWith('/retire')){state.sources[0].status='RETIRED';return ok({});}
   return route.fulfill({status:501,json:{message:'Unhandled audit write: '+path}});
  }
  if(options.failRead && path===options.failRead)return route.fulfill({status:503,json:{message:'Dịch vụ tạm thời không sẵn sàng'}});
  if(path==='/api/users/staff/roles')return ok(['DOCTOR','STAFF','LAB_TECHNICIAN','ADMIN']);
  if(path==='/api/users/staff'){
   const params=new URL(req.url()).searchParams,q=params.get('query')||'',role=params.get('role'),status=params.get('status'),page=Number(params.get('page')||0);
   const items=state.accounts.filter(a=>JSON.stringify(a).includes(q)&&(!role||a.role===role)&&(!status||a.status===status));
   return ok({items:items.slice(page*25,(page+1)*25),total:items.length,page,size:25});
  }
  if(path==='/api/directory/departments')return ok(state.departments);
  if(path==='/api/directory/rooms')return ok(state.rooms);
  if(path==='/api/directory/doctors'||path==='/api/directory/doctors/admin')return ok(state.doctors);
  if(path==='/api/directory/staff/assignments')return ok(state.assignments);
  if(path==='/api/directory/services/admin')return ok(state.prices);
  if(path==='/api/auth/staff-passkeys/accounts')return ok(state.accounts.map(a=>({...a,passkey_count:a.passkeyCount})));
  if(path==='/api/auth/mail/operations')return ok({webhookConfigured:false,pendingTooLong:0,counts:[]});
  if(path.endsWith('/identity-document/pending'))return ok([identity]);
  if(path.includes('/identity-document/requests/'))return ok({check:identity.check,fields:{documentNumber:'000000000000',fullName:'NGƯỜI TỔNG HỢP KIỂM THỬ',birthDate:'2000-01-01'}});
  if(path.endsWith('/coordinators'))return ok(state.grants);
  if(path.includes('/appointments/schedules/rooms/'))return ok({...state.schedule,roomId:path.split('/').at(-1)});
  if(path.includes('/queues/rooms/')&&path.endsWith('/config'))return ok(state.policy);
  if(path==='/api/queues/hospital-check-in-config')return ok({siteId:'TEST',facilityName:'Cơ sở tổng hợp',latitude:10,longitude:106,radiusMeters:200,maxAccuracyMeters:50});
  if(path==='/api/analytics/report')return ok(analytics);
  if(path==='/api/ai/knowledge')return ok(state.sources);
  return ok([]);
 });
 await page.goto(base+'/admin'+(route?'/'+route:''),{waitUntil:'networkidle',timeout:60000});
 return {page,state,writes,requests,flags,errors,close:()=>context.close()};
}

export { actor, account, departments, rooms, doctor, price, schedule, policy, grant, source };
export async function choose(page,label,text){await page.getByRole('combobox',{name:label,exact:true}).click();await page.getByRole('option').filter({hasText:text}).click();}
