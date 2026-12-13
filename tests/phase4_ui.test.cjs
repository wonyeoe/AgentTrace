// 실제 app.js를 실행하는 최소 DOM 회귀 검사. 실제 브라우저 레이아웃 검증은 별도다.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..', 'agenttrace_static');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const source = fs.readFileSync(path.join(root, 'app.js'), 'utf8');
const response = (value, status=200) => ({ok: status<400, status, json: async()=>value});
const deferred = () => { let resolve; const promise=new Promise(r=>resolve=r); return {promise,resolve}; };
const tick = async()=>{for(let i=0;i<20;i++) await Promise.resolve();};
async function setup() {
  class Element {
    constructor(id='') { Object.assign(this,{id,value:'',checked:false,disabled:false,hidden:false,textContent:'',children:[],listeners:{}}); }
    append(...children) {this.children.push(...children);}
    replaceChildren(...children) {this.children=children;this.textContent='';}
    setAttribute(name,value) {this[name]=value;}
    addEventListener(name,fn) {(this.listeners[name] ||= []).push(fn);}
    focus() {this.focused=true;}
    scrollIntoView() {this.scrolled=true;}
  }
  const elements=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element(m[1])]));
  const get=id=>{assert.ok(elements.has(id),`missing HTML element: ${id}`);return elements.get(id);};
  get('mode').value='read-only';
  const calls=[],timers=new Map(),storage=new Map();let sequence=0,now=1000;
  let handler=async()=>response({message:'login required'},401);
  class Clock extends Date {static now(){return now;}}
  const context=vm.createContext({document:{getElementById:get,createElement:()=>new Element()},
    crypto:{randomUUID:()=>`key-${++sequence}`},URLSearchParams,Date:Clock,
    sessionStorage:{setItem:(k,v)=>storage.set(k,v),getItem:k=>storage.get(k)||null,removeItem:k=>storage.delete(k)},
    setTimeout:(fn,delay)=>{const id=++sequence;timers.set(id,{fn,delay});return id;},clearTimeout:id=>timers.delete(id),
    fetch:async(url,options)=>{calls.push({url,options,body:options.body?JSON.parse(options.body):undefined});return handler(url,options);}});
  vm.runInContext(source,context);await tick();calls.length=0;
  const ui={get,calls,timers,storage,eval:code=>vm.runInContext(code,context),
    route:fn=>{handler=fn;},advance:ms=>{now+=ms;},
    fire:async(id,event,submitter)=>{const e={preventDefault(){},submitter:submitter?get(submitter):undefined};
      const target=get(id);await target['on'+event]?.(e);for(const fn of target.listeners[event]||[])await fn(e);},
    preflight:async()=>{get('project').value='C:/fixture';await ui.fire('project','input');
      handler=async()=>response({project:{canonical_path:'C:/fixture'},baseline_token:'token',expires_in:300,baseline:{status:'complete',files:{},issues:[]},notice:'fixture'});
      await ui.fire('preflight','click');},
    preview:async()=>{ui.eval("taskId='task-fixture'");handler=async()=>response({input_hash:'hash-fixture'});await ui.fire('preview-form','submit','preview-button');},
    readyTask:async()=>{await ui.preflight();get('request').value='한글 English task';await ui.fire('request','input');},
    consent:async(id)=>{get(id).checked=true;await ui.fire(id,'change');}};
  return ui;
}
const failedJob={job_id:'job-fixture',kind:'coding',status:'failed',error:{message:'모의 실패',code:'fixture'}};

test('Task 준비 조건: 경로, 사전 확인, 공백 요청, 정상 read-only 요청',async()=>{
  const u=await setup();assert.equal(u.get('run-task').disabled,true);await u.preflight();
  assert.equal(u.get('run-task').disabled,true);u.get('request').value='  ';await u.fire('request','input');
  assert.equal(u.get('run-task').disabled,true);u.get('request').value='작업';await u.fire('request','input');
  assert.equal(u.get('run-task').disabled,false);assert.equal(u.get('write-consent').disabled,true);
});
test('workspace-write 동의 선택/해제 및 요청·모드 변경 시 동의 초기화',async()=>{
  const u=await setup();await u.readyTask();u.get('mode').value='workspace-write';await u.fire('mode','change');
  assert.equal(u.get('run-task').disabled,true);assert.match(u.get('task-run-reason').textContent,/동의/);
  await u.consent('write-consent');assert.equal(u.get('run-task').disabled,false);
  u.get('write-consent').checked=false;await u.fire('write-consent','change');assert.equal(u.get('run-task').disabled,true);
  await u.consent('write-consent');await u.fire('request','input');assert.equal(u.get('write-consent').checked,false);
  await u.consent('write-consent');u.get('mode').value='read-only';await u.fire('mode','change');
  assert.equal(u.get('write-consent').checked,false);assert.equal(u.get('run-task').disabled,false);
});
test('동의 없는 강제 submit도 요청 없이 인라인 오류·포커스·스크롤',async()=>{
  const u=await setup();await u.readyTask();u.get('mode').value='workspace-write';await u.fire('mode','change');
  u.calls.length=0;await u.fire('task-form','submit','run-task');assert.equal(u.calls.length,0);
  const f=u.get('task-feedback');assert.match(f.textContent,/동의/);assert.equal(f.focused,true);assert.equal(f.scrolled,true);
  assert.equal(u.get('run-task').disabled,true);await u.consent('write-consent');assert.equal(f.textContent,'');
  assert.match(html,/<form[^>]*id="task-form"[^>]*novalidate/);
});
test('프로젝트 변경과 사전 확인 만료는 실행 및 이전 동의를 무효화',async()=>{
  const u=await setup();await u.readyTask();u.get('mode').value='workspace-write';await u.fire('mode','change');await u.consent('write-consent');
  u.advance(300001);for(const t of u.timers.values())if(t.delay===300000)t.fn();
  assert.equal(u.get('run-task').disabled,true);assert.equal(u.get('write-consent').checked,false);assert.match(u.get('task-run-reason').textContent,/만료/);
  u.get('project').value='C:/other';await u.fire('project','input');assert.equal(u.eval('preflight'),null);
});
test('프로젝트 확인 중 경로 변경: 이전 응답으로 활성화하지 않음',async()=>{
  const u=await setup();const d=deferred();u.route(()=>d.promise);u.get('project').value='C:/old';
  const pending=u.fire('preflight','click');await tick();u.get('project').value='C:/new';await u.fire('project','input');
  d.resolve(response({project:{canonical_path:'C:/old'},expires_in:300}));await pending;
  assert.equal(u.eval('preflight'),null);assert.equal(u.get('project').value,'C:/new');assert.match(u.get('task-feedback').textContent,/변경/);
});
test('사전 확인 통신 오류는 인라인 표시되고 재확인으로 복구',async()=>{
  const u=await setup();u.get('project').value='C:/fixture';u.route(()=>{throw Error('offline');});await u.fire('preflight','click');
  assert.match(u.get('task-feedback').textContent,/연결/);assert.equal(u.get('preflight').disabled,false);
  await u.readyTask();assert.equal(u.get('task-feedback').textContent,'');assert.equal(u.get('run-task').disabled,false);
});
test('Task POST 실패 후 동일 요청 키 유지, 409는 사전 확인 무효화',async()=>{
  const u=await setup();await u.readyTask();const key=u.eval('taskKey');u.route(()=>{throw Error('offline');});
  await u.fire('task-form','submit','run-task');assert.equal(u.eval('taskKey'),key);assert.equal(u.get('run-task').disabled,false);
  assert.equal(u.calls.at(-1).body.allow_write,false);
  u.route(()=>response({message:'baseline changed'},409));await u.fire('task-form','submit','run-task');
  assert.equal(u.eval('preflight'),null);assert.equal(u.get('run-task').disabled,true);assert.match(u.get('task-feedback').textContent,/409/);
});
test('Task 요청 중 입력 잠금과 중복 submit 방지, 실패 종료 후 복구',async()=>{
  const u=await setup();await u.readyTask();const d=deferred();u.calls.length=0;u.route(()=>d.promise);
  const pending=u.fire('task-form','submit','run-task');await tick();assert.equal(u.get('request').disabled,true);
  assert.equal(u.get('run-analysis').disabled,true);await u.fire('task-form','submit','run-task');assert.equal(u.calls.length,1);
  d.resolve(response(failedJob));await pending;assert.equal(u.get('request').disabled,false);assert.equal(u.eval('activeJob'),null);
});
test('Analysis 미리보기만으로 실행 불가, 동의 선택/해제 반영',async()=>{
  const u=await setup();await u.preview();assert.equal(u.get('run-analysis').disabled,true);
  assert.match(u.get('analysis-run-reason').textContent,/동의/);await u.consent('analysis-consent');assert.equal(u.get('run-analysis').disabled,false);
  u.get('analysis-consent').checked=false;await u.fire('analysis-consent','change');assert.equal(u.get('run-analysis').disabled,true);
});
test('Analysis 동의 없는 강제 click은 POST 없이 인라인 오류 표시',async()=>{
  const u=await setup();await u.preview();u.calls.length=0;await u.fire('run-analysis','click');assert.equal(u.calls.length,0);
  assert.match(u.get('analysis-feedback').textContent,/동의/);assert.equal(u.get('analysis-feedback').focused,true);assert.equal(u.get('run-analysis').disabled,true);
});
test('Analysis 선별·요청 포함·재분석 대상 변경은 미리보기 및 동의 무효화',async()=>{
  const u=await setup();for(const id of ['event-selection','change-selection','include-request','retry-of']){
    await u.preview();await u.consent('analysis-consent');await u.fire(id,'input');
    assert.equal(u.eval('preview'),null);assert.equal(u.get('analysis-consent').checked,false);assert.equal(u.get('run-analysis').disabled,true);
  }
});
test('Analysis 미리보기 중 입력 변경 후 도착한 응답 폐기',async()=>{
  const u=await setup();u.eval("taskId='task-fixture'");const d=deferred();u.route(()=>d.promise);
  const pending=u.fire('preview-form','submit','preview-button');await tick();await u.fire('event-selection','input');
  d.resolve(response({input_hash:'stale'}));await pending;assert.equal(u.eval('preview'),null);assert.match(u.get('analysis-feedback').textContent,/변경/);
});
test('Analysis 미리보기 실패 복구 및 해시 충돌 시 재동의 요구',async()=>{
  const u=await setup();u.eval("taskId='task-fixture'");u.route(()=>response({message:'preview failed'},500));
  await u.fire('preview-form','submit','preview-button');assert.equal(u.get('preview-button').disabled,false);assert.match(u.get('analysis-feedback').textContent,/500/);
  await u.preview();await u.consent('analysis-consent');u.route(()=>response({message:'hash changed'},409));await u.fire('run-analysis','click');
  assert.equal(u.calls.at(-1).body.expected_input_hash,'hash-fixture');assert.equal(u.eval('preview'),null);assert.equal(u.get('analysis-consent').checked,false);
  await u.preview();assert.equal(u.get('run-analysis').disabled,true);
});
test('Analysis 요청 중 중복 클릭 차단, 서버 오류 후 재시도 가능',async()=>{
  const u=await setup();await u.preview();await u.consent('analysis-consent');const d=deferred();u.calls.length=0;u.route(()=>d.promise);
  const pending=u.fire('run-analysis','click');await tick();assert.equal(u.get('event-selection').disabled,true);
  await u.fire('run-analysis','click');assert.equal(u.calls.length,1);d.resolve(response({message:'failure'},500));await pending;
  assert.equal(u.get('event-selection').disabled,false);assert.equal(u.get('run-analysis').disabled,false);
});
test('상태 조회 통신 실패는 새 실행 차단, 재조회는 GET만 사용',async()=>{
  const u=await setup();await u.readyTask();u.route(async(url)=>url==='/api/tasks'?response({job_id:'job-fixture',kind:'coding',status:'running'}):Promise.reject(Error('offline')));
  const pending=u.fire('task-form','submit','run-task');await tick();
  for(const t of u.timers.values())if(t.delay===1200)t.fn();await pending;
  assert.equal(u.get('run-task').disabled,true);assert.equal(u.get('resume-job').hidden,false);assert.equal(u.get('resume-job').disabled,false);
  u.calls.length=0;u.route(()=>response(failedJob));await u.fire('resume-job','click');
  assert.equal(u.calls.length,1);assert.equal(u.calls[0].options.method,'GET');assert.equal(u.eval('activeJob'),null);assert.equal(u.get('project').disabled,false);
});
test('비 JSON 응답도 인라인 안내, 오류 문자열은 textContent로 표시',async()=>{
  const u=await setup();await u.readyTask();u.route(()=>({ok:false,status:500,json:async()=>{throw Error('invalid');}}));
  await u.fire('task-form','submit','run-task');assert.match(u.get('task-feedback').textContent,/응답/);
  u.route(()=>response({message:'<img src=x onerror=alert(1)>'},400));await u.fire('task-form','submit','run-task');
  assert.match(u.get('task-feedback').textContent,/<img/);assert.equal(u.get('task-feedback').children.length,0);
});
