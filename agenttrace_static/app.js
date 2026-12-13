"use strict";
const $ = id => document.getElementById(id);
let csrf = null, page = 1, taskId = null, analysisId = null, preflight = null, preview = null, eventCursor = 0;
let taskKey = crypto.randomUUID(), analysisKey = crypto.randomUUID(), polling = false;
let preflightPending = false, previewPending = false, executionPending = false, activeJob = null;
let preflightVersion = 0, previewVersion = 0, preflightExpiresAt = 0, preflightTimer = null;
const busyControls = new Set();
const el = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
const json = value => el("pre", JSON.stringify(value, null, 2));
const badge = text => el("span", text, "badge " + ({approved:"approved", edited:"edited", unreviewed:"unreviewed", rejected:"rejected", succeeded:"succeeded", failed:"failed"}[text] || ""));
const button = (text, action) => { const b = el("button", text); b.type = "button"; b.addEventListener("click", () => guard(action, b)); return b; };
function feedback(id, text, bad=false) {
  const target=$(id); target.textContent=text; target.className=text ? (bad ? "error" : "success") : "";
  if(bad) { target.focus(); target.scrollIntoView({block:"nearest"}); }
}
function message(text, bad=false) { feedback("notice",text,bad); }
async function guard(action, control, feedbackId="notice") {
  if(control && busyControls.has(control)) return;
  if(control) { busyControls.add(control); control.disabled=true; }
  try { await action(); }
  catch(e) { feedback(feedbackId,e.message || "요청 처리에 실패했습니다. 다시 확인하세요.",true); }
  finally {
    if(control) { busyControls.delete(control); control.disabled=false; if(control.id==="more-events")control.disabled=eventCursor===null; }
    refreshRunState();
  }
}
function executionBusy() { return executionPending || polling || activeJob!==null; }
function taskBlockReason() {
  if(executionBusy()) return "실행 요청 처리 중입니다. 완료 또는 실행 상태를 확인하세요.";
  if(preflightPending) return "프로젝트와 기존 변경을 확인하는 중입니다.";
  if(!preflight || $("project").value!==preflight.project.canonical_path) return "프로젝트와 기존 변경을 먼저 확인하세요.";
  if(Date.now()>=preflightExpiresAt) return "프로젝트 사전 확인이 만료되었습니다. 다시 확인하고 동의하세요.";
  if(!$("request").value.trim()) return "사용자 요청을 입력하세요. 공백만으로는 실행할 수 없습니다.";
  if($("request").value.length>65536) return "사용자 요청은 최대 65536자입니다.";
  if(!["read-only","workspace-write"].includes($("mode").value)) return "실행 권한을 선택하세요.";
  if($("mode").value==="workspace-write"&&!$("write-consent").checked) return "workspace-write 실행에는 이 작업의 코드 변경 동의가 필요합니다.";
  return "";
}
function analysisBlockReason() {
  if(executionBusy()) return "실행 요청 처리 중입니다. 완료 또는 실행 상태를 확인하세요.";
  if(previewPending) return "분석 입력 미리보기를 준비하는 중입니다.";
  if(!taskId || !preview) return "현재 Task의 분석 입력 미리보기를 먼저 확인하세요.";
  if(!$("analysis-consent").checked) return "미리보기의 전송·제외 자료를 확인한 뒤 분석 전송에 동의하세요.";
  return "";
}
function refreshRunState() {
  const taskReason=taskBlockReason(), analysisReason=analysisBlockReason(), running=executionBusy();
  $("run-task").disabled=Boolean(taskReason)||busyControls.has($("run-task"));
  $("run-analysis").disabled=Boolean(analysisReason)||busyControls.has($("run-analysis"));
  $("task-run-reason").textContent=taskReason || "실행 준비 완료. Task 실행은 실제 Coding Agent를 호출합니다.";
  $("analysis-run-reason").textContent=analysisReason || "분석 준비 완료. 분석 실행은 실제 Codex로 선별 자료를 전송합니다.";
  for(const id of ["project","request","mode","event-selection","change-selection","include-request","retry-of"]) $(id).disabled=running;
  $("write-consent").disabled=running || $("mode").value!=="workspace-write" || !preflight || Date.now()>=preflightExpiresAt;
  $("analysis-consent").disabled=running || previewPending || !preview;
  $("preflight").disabled=running || preflightPending || !$("project").value.trim() || busyControls.has($("preflight"));
  $("preview-button").disabled=running || previewPending || !taskId || busyControls.has($("preview-button"));
  $("resume-job").hidden=activeJob===null || polling;
  $("resume-job").disabled=executionPending || polling || busyControls.has($("resume-job"));
}
async function api(path, body, method) {
  const options = {method: method || (body === undefined ? "GET" : "POST"), credentials:"same-origin", headers:{}};
  if(body !== undefined) { options.headers["Content-Type"] = "application/json"; options.headers["X-CSRF-Token"] = csrf || ""; options.body = JSON.stringify(body); }
  let response;
  try { response=await fetch(path, options); }
  catch { throw new Error("서버 연결에 실패했습니다. 실행 요청이었다면 기록을 먼저 확인하세요. 재시도는 동일 요청 키를 사용합니다."); }
  let result;
  try { result=await response.json(); }
  catch { throw new Error("서버 응답을 읽지 못했습니다. 실행 여부를 단정하지 말고 저장 기록을 확인하세요."); }
  if(!response.ok) { if(response.status === 401) signedOut(); const failure=new Error(`${result.message || "요청 실패"} (${response.status})`); failure.status=response.status; throw failure; }
  return result;
}
function signedOut() { csrf=null; $("workspace").hidden=true; $("login").hidden=false; $("logout").hidden=true; }
function signedIn(token) { csrf=token; $("workspace").hidden=false; $("login").hidden=true; $("logout").hidden=false; }
function screen(name) { for(const id of ["history","new-task","detail"]) $(id).hidden = id !== name; }
function fold(title, value) { const d=el("details"); d.append(el("summary", title), json(value)); return d; }
$("login-form").addEventListener("submit", e => { e.preventDefault(); guard(async()=>{const r=await api("/api/session", {code:$("login-code").value}); $("login-code").value=""; signedIn(r.csrf_token); await history(); message("로그인했습니다.");}, e.submitter); });
$("logout").onclick=()=>guard(async()=>{await api("/api/session", {}, "DELETE"); signedOut(); message("로그아웃했습니다. 재로그인은 서버 재시작 후 가능합니다.");});
$("home").onclick=()=>guard(history);
$("new").onclick=()=>screen("new-task");
$("search").onsubmit=e=>{e.preventDefault();page=1;guard(history,e.submitter);};
$("previous").onclick=()=>{page--;guard(history);};
$("next").onclick=()=>{page++;guard(history);};
$("refresh").onclick=()=>guard(history);
async function history() {
  screen("history"); $("task-list").textContent="불러오는 중…";
  const params=new URLSearchParams({page,query:$("query").value,coding_status:$("coding").value,analysis_status:$("analysis-filter").value,review_status:$("review-filter").value});
  const r=await api("/api/tasks?"+params); $("task-list").replaceChildren();
  $("summary").textContent=`검색 결과 ${r.total}개 · 현재 페이지 미검토 Decision ${r.items.reduce((n,t)=>n+t.pending_reviews,0)}개`;
  if(!r.items.length) $("task-list").append(el("p","조건에 맞는 작업이 없습니다."));
  for(const t of r.items) {
    const card=el("article"); card.append(button(t.request.slice(0,160) || t.task_id,()=>openTask(t.task_id)));
    card.append(el("p",`${t.project || "프로젝트 미상/과거 기록"} · ${t.mode || "권한 미상"} · ${t.started_at ? new Date(t.started_at).toLocaleString() : "시각 미상"}`));
    card.append(badge(t.coding_status), badge("분석: "+t.analysis_status), badge(t.persistence_status));
    for(const s of t.review_statuses) card.append(badge(s));
    card.append(el("p",`${t.task_id} · 미검토 ${t.pending_reviews} · ${t.lifecycle}`,"muted"));
    if(t.lifecycle !== "finished") card.append(el("p","미완료/종료 확인 필요. 자동 재실행하지 않습니다.","muted"));
    if($("query").value || $("review-filter").value) for(const d of t.decisions) card.append(button("Decision: "+d.what.slice(0,90),async()=>{await openTask(t.task_id);await openAnalysis(d.analysis_id);document.getElementById("decision-"+d.decision_id)?.scrollIntoView();}));
    $("task-list").append(card);
  }
  $("page").textContent=`${r.page} / ${Math.max(1,Math.ceil(r.total/r.page_size))}`;$("previous").disabled=page<=1;$("next").disabled=page*r.page_size>=r.total;
  $("search-scope").textContent=r.scope+(r.warnings.length ? " · "+r.warnings.join(" ") : "");
}
function invalidateTask() {
  preflight=null; preflightVersion++; clearTimeout(preflightTimer); $("write-consent").checked=false;
  $("preflight-result").replaceChildren(); taskKey=crypto.randomUUID(); refreshRunState();
}
$("project").oninput=()=>{invalidateTask();feedback("task-feedback","");};
for(const [id,event] of [["request","input"],["mode","change"]]) $(id).addEventListener(event,()=>{
  taskKey=crypto.randomUUID();$("write-consent").checked=false;feedback("task-feedback","");refreshRunState();
});
$("write-consent").onchange=()=>{feedback("task-feedback","");refreshRunState();};
$("preflight").onclick=()=>guard(async()=>{
  if(executionBusy() || preflightPending) return;
  invalidateTask(); const version=preflightVersion, path=$("project").value;
  preflightPending=true;feedback("task-feedback","");refreshRunState();
  try {
    const r=await api("/api/projects/preflight",{path});
    if(version!==preflightVersion || path!==$("project").value) throw new Error("확인 중 프로젝트가 변경되었습니다. 새 경로를 다시 확인하세요.");
    preflight=r;preflightExpiresAt=Date.now()+r.expires_in*1000;$("project").value=r.project.canonical_path;
    preflightTimer=setTimeout(()=>{ $("write-consent").checked=false;refreshRunState(); },r.expires_in*1000);
    const box=$("preflight-result");box.replaceChildren(el("p","실행 대상: "+r.project.canonical_path),badge(r.baseline.status),el("p",r.notice));
    const dirty=Object.fromEntries(Object.entries(r.baseline.files).filter(([,v])=>v.status.index!==" "||v.status.worktree!==" "));
    box.append(fold("기존 미커밋 변경 · 제외/한도 확인",{files:dirty,issues:r.baseline.issues}),el("p","5분 이내 실행해야 하며 변경된 기준은 거부됩니다."));
  } finally { preflightPending=false;refreshRunState(); }
},$("preflight"),"task-feedback");
$("task-form").onsubmit=e=>{e.preventDefault();return guard(async()=>{
  const reason=taskBlockReason();if(reason) throw new Error(reason);
  const body={project:preflight.project.canonical_path,request:$("request").value,mode:$("mode").value,allow_write:$("mode").value==="workspace-write"&&$("write-consent").checked,baseline_token:preflight.baseline_token,idempotency_key:taskKey};
  executionPending=true;feedback("task-feedback","");refreshRunState();
  try {
    let job;
    try { job=await api("/api/tasks",body); }
    catch(e) { if(e.status===409) invalidateTask(); throw e; }
    invalidateTask();await watch(job);
  } finally { executionPending=false;refreshRunState(); }
},e.submitter || $("run-task"),"task-feedback");};
async function watch(job) {
  if(polling) return;polling=true;activeJob=job;$("job").hidden=false;$("job-open").hidden=true;refreshRunState();
  sessionStorage.setItem("agenttrace_job", job.job_id);
  try {
    while(true) {
      $("job-status").textContent=`${job.kind} · ${job.status} · ${job.resource_id || "ID 준비 중"}`;
      if(job.resource_id) {$("job-open").hidden=false;$("job-open").onclick=()=>guard(async()=>{if(job.kind==="coding") await openTask(job.resource_id);else {const r=await api("/api/analyses/"+job.resource_id);await openTask(r.analysis.task_id);await openAnalysis(job.resource_id);}});}
      if(job.status==="finished"||job.status==="failed") {
        sessionStorage.removeItem("agenttrace_job");activeJob=null;
        if(job.error) {message(job.error.message+" · "+job.error.code,true);break;}
        const status=job.kind==="coding"?job.result.status:job.result.analysis.status;
        message(`실행 종료: ${status}. Git·저장·검토 상태는 상세에서 별도로 확인하세요.`,status!=="succeeded");
        if(job.kind==="coding") await openTask(job.resource_id);
        else {await openTask(job.result.analysis.task_id);await openAnalysis(job.resource_id);}break;
      }
      await new Promise(resolve=>setTimeout(resolve,1200));job=await api("/api/jobs/"+job.job_id);
    }
  } finally {polling=false;refreshRunState();}
}
$("resume-job").onclick=()=>guard(async()=>{
  if(!activeJob || polling) return;
  try { await watch(await api("/api/jobs/"+activeJob.job_id)); }
  catch(e) {
    if(e.status===404) { activeJob=null;sessionStorage.removeItem("agenttrace_job");throw new Error("서버에 이전 요청 상태가 없습니다. 저장된 Task/Analysis의 미완료 여부를 확인하세요. 자동 재실행하지 않습니다."); }
    throw e;
  }
},$("resume-job"));
$("reload-detail").onclick=()=>guard(()=>openTask(taskId));
async function openTask(id) {
  taskId=id;analysisId=null;eventCursor=0;invalidatePreview();screen("detail");
  for(const name of ["task-detail","changes","events","analyses"]) $(name).textContent="불러오는 중…";
  $("analysis-detail").replaceChildren();
  const r=await api("/api/tasks/"+id); if(taskId!==id) return;
  const box=$("task-detail");box.replaceChildren(el("p",id,"record-title"),badge(r.task.status),badge(r.persistence_status),el("p",`${r.project?.canonical_path || "프로젝트 미상"} · ${r.execution?.mode || "권한 미상"}`),el("h3","사용자 요청"),el("pre",r.task.user_request),el("h3","Coding Agent 응답"));
  r.task.ai_responses.forEach(text=>box.append(el("pre",text)));
  if(r.task.error) box.append(el("pre",r.task.error,"error"));box.append(fold("실행 메타데이터 · 종료/저장 상태",r.execution));
  await Promise.all([loadChanges(id),loadEvents(id),loadAnalyses(id)]);
}
async function loadChanges(id) {
  try { const r=await api(`/api/tasks/${id}/changes`);if(taskId!==id)return;const box=$("changes");box.replaceChildren(badge(r.status),badge(r.persistence_status));
    box.append(fold("전후 기준 및 수집 한계",r.captures || r));
    if(!r.changes.length)box.append(el("p",r.no_changes?"관측된 변경 없음":"변경 정보가 없거나 수집되지 않았습니다."));
    for(const c of r.changes){const card=el("article");card.id="change-"+c.change_id;card.append(el("h3",c.path),badge(c.kind),badge(c.pre_existing?"기존 변경 있음":"기존 변경 없음"),badge(c.completeness),el("p","귀속: "+c.attribution),el("pre",c.interval_diff || "텍스트 구간 diff 없음"),fold("Change 상세",c));box.append(card);}
  }catch(e){$("changes").textContent=e.message;}
}
async function loadEvents(id) {
  const r=await api(`/api/tasks/${id}/events?after_sequence=${eventCursor}&limit=30`);if(taskId!==id)return;
  if(eventCursor===0)$("events").replaceChildren();if(!r.items.length&&eventCursor===0)$("events").append(el("p","저장된 Event 없음"));
  for(const item of r.items){const d=fold("Event "+item.sequence,item);d.id="event-"+item.sequence;$("events").append(d);}eventCursor=r.next_sequence;$("more-events").disabled=eventCursor===null;
}
$("more-events").onclick=()=>guard(()=>loadEvents(taskId),$("more-events"));
async function loadAnalyses(id) {
  try {const rows=await api(`/api/tasks/${id}/analyses`);if(taskId!==id)return;$("analyses").replaceChildren();if(!rows.length)$("analyses").append(el("p","분석을 아직 요청하지 않았습니다."));for(const row of rows){const a=row.analysis;$("analyses").append(button(`${a.analysis_id} · ${a.status} · ${row.persistence_status}`,()=>openAnalysis(a.analysis_id)));}}
  catch(e){$("analyses").textContent=e.message;}
}
function invalidatePreview(){preview=null;previewVersion++;$("analysis-consent").checked=false;$("preview-result").replaceChildren();analysisKey=crypto.randomUUID();refreshRunState();}
for(const id of ["event-selection","change-selection","include-request","retry-of"]) $(id).addEventListener("input",()=>{invalidatePreview();feedback("analysis-feedback","");});
$("analysis-consent").onchange=()=>{feedback("analysis-feedback","");refreshRunState();};
function selection(){return {event_sequences:$("event-selection").value.trim()?$("event-selection").value.split(",").map(s=>Number(s.trim())):null,change_ids:$("change-selection").value.trim()?$("change-selection").value.split(",").map(s=>s.trim()):null,include_request:$("include-request").checked};}
$("preview-form").onsubmit=e=>{e.preventDefault();return guard(async()=>{
  if(executionBusy() || previewPending) return;
  if(!taskId) throw new Error("분석할 Task를 먼저 선택하세요.");
  invalidatePreview();const id=taskId, version=previewVersion, selected=selection();
  previewPending=true;feedback("analysis-feedback","");refreshRunState();
  try {
    const r=await api(`/api/tasks/${id}/analysis-preview`,selected);
    if(taskId!==id || version!==previewVersion) throw new Error("미리보기 중 Task 또는 입력 선택이 변경되었습니다. 다시 미리보기하세요.");
    preview=r;$("preview-result").append(el("p","전송될 선별 입력 · 제외 자료 · 해시"),json(r));
    feedback("analysis-feedback","미리보기만 생성했습니다. 자료 확인 후 전송 동의가 필요합니다. Agent는 호출하지 않았습니다.");
  } finally {previewPending=false;refreshRunState();}
},e.submitter || $("preview-button"),"analysis-feedback");};
$("run-analysis").onclick=()=>guard(async()=>{
  const reason=analysisBlockReason();if(reason)throw new Error(reason);
  const id=taskId, body={...selection(),expected_input_hash:preview.input_hash,allow_analysis:true,retry_of:$("retry-of").value.trim()||null,idempotency_key:analysisKey};
  executionPending=true;feedback("analysis-feedback","");refreshRunState();
  try {
    let job;
    try {job=await api(`/api/tasks/${id}/analyses`,body);}
    catch(e) {if(e.status===409)invalidatePreview();throw e;}
    invalidatePreview();await watch(job);
  } finally {executionPending=false;refreshRunState();}
},$("run-analysis"),"analysis-feedback");
async function openAnalysis(id) {
  analysisId=id;const r=await api("/api/analyses/"+id);if(analysisId!==id)return;
  const box=$("analysis-detail");box.replaceChildren(el("h2","Decision / Evidence"),el("p",id,"record-title"),badge(r.analysis.status),badge("구조·참조: "+r.analysis.validation_status),badge(r.persistence_status),fold("분석 실행 및 오류",r.analysis));
  if(!r.result){box.append(el("p","검토 가능한 분석 결과가 없습니다. 실패 원인 또는 진행 상태를 확인하세요."));return;}
  box.append(el("p","근거 충분성·구조/참조 판정은 원본 분석 값입니다. Human Review는 별도 의견이며 자동 판정을 변경하지 않습니다."),fold("분석 한계",r.result.limitations));
  if(!r.result.decisions.length)box.append(el("p","추출된 Decision이 없습니다. 근거 부족·분석 한계를 확인하세요."));
  for(const d of r.result.decisions){const card=el("article");card.id="decision-"+d.decision_id;box.append(card);await renderDecision(card,id,d);}
}
async function renderDecision(card,id,d) {
  const endpoint=`/api/analyses/${id}/decisions/${d.decision_id}/reviews`;
  const view=await api(endpoint);card.replaceChildren(el("h3",d.what),badge(view.review_status),badge("근거: "+d.evidence_status),badge("AI 분류: "+d.rationale_kind),badge("의미 검토: "+d.semantic_status));
  const grid=el("div",undefined,"grid");const original=el("div"),current=el("div");original.append(el("h3","최초 AI 생성 결과"));current.append(el("h3","현재 검토 내용 · 버전 "+view.version));
  for(const key of ["what","why","how"]){original.append(el("strong",key.toUpperCase()),el("pre",d[key]===null?"기록된 내용 없음 (null)":d[key]));current.append(el("strong",`${key.toUpperCase()} · ${view.current.provenance[key]==="human"?"사용자 작성":"AI 원본"}`),el("pre",view.current.content[key]===null?"내용 없음 (null)":view.current.content[key]));}
  grid.append(original,current);card.append(grid,fold("한계 및 최초 참조",{limitations:d.limitations,code_change_refs:d.code_change_refs}));
  for(const ref of d.evidence_refs){const evidence=el("details");evidence.append(el("summary",`${ref.source_type} · ${ref.source_id} · ${ref.validation_status}`),el("pre",ref.quote===null?"직접 인용 없음":ref.quote),json(ref));
    evidence.append(button("보존 출처 확인",async()=>{if(ref.source_type==="event"){const r=await api(`/api/tasks/${taskId}/events?after_sequence=${ref.event_sequence-1}&limit=1`);evidence.append(json(r));}else{const r=await api(`/api/tasks/${taskId}/changes/${ref.change_id}`);evidence.append(json(r));}}));card.append(evidence);}
  for(const change of d.code_change_refs)card.append(button("연결된 Git Change 보기",()=>{const target=document.getElementById("change-"+change);if(target)target.scrollIntoView();else throw new Error("현재 표시된 Git 기록에서 연결을 찾지 못했습니다.");}));
  const form=el("form");const action=el("select");for(const [value,label] of [["approve","승인"],["edit","수정 (자동 승인 아님)"],["reject","거절"]]){const o=el("option",label);o.value=value;action.append(o);}const al=el("label","검토 유형");al.append(action);form.append(al);
  const inputs={};const edit=el("div");edit.hidden=true;for(const key of ["what","why","how"]){const label=el("label",key.toUpperCase());const input=el("textarea");input.maxLength=8192;input.value=view.current.content[key]||"";inputs[key]=input;label.append(input);edit.append(label);}edit.append(el("p","WHY/HOW를 비우면 null로 저장합니다. 수정한 필드만 사용자 작성으로 표시합니다."));form.append(edit);
  const reason=el("textarea");reason.maxLength=8192;const rl=el("label","검토 의견 (수정·거절 필수)");rl.append(reason);form.append(rl);const save=el("button","검토 저장");save.type="submit";form.append(save);const feedback=el("p");feedback.setAttribute("role","status");form.append(feedback);
  action.onchange=()=>{edit.hidden=action.value!=="edit";};let key=crypto.randomUUID();form.addEventListener("input",()=>{key=crypto.randomUUID();});
  form.onsubmit=e=>{e.preventDefault();guard(async()=>{feedback.textContent="저장 중…";let edited=null;if(action.value==="edit"){edited={};for(const k of ["what","why","how"]){const value=k!=="what"&&!inputs[k].value.trim()?null:inputs[k].value;if(value!==view.current.content[k])edited[k]=value;}if(!Object.keys(edited).length)throw new Error("수정할 내용을 입력하세요.");}
    try{await api(endpoint,{action:action.value,expected_version:view.version,revision_id:view.revision_id,idempotency_key:key,reason:reason.value,edited_content:edited});await renderDecision(card,id,d);message("검토를 저장했습니다. 최초 Decision/Evidence와 근거 상태는 보존했습니다.");}
    catch(e){feedback.textContent="저장 실패: "+e.message;throw e;}
  },save);};card.append(form,button("현재 검토 다시 조회",()=>renderDecision(card,id,d)),fold("전체 검토 이력 · 전후 내용 · 시각",view.history));
}
refreshRunState();
guard(async()=>{try{const r=await api("/api/session");signedIn(r.csrf_token);await history();const id=sessionStorage.getItem("agenttrace_job");if(id){activeJob={job_id:id};$("job").hidden=false;try{await watch(await api("/api/jobs/"+id));}catch(e){if(e.status===404){activeJob=null;sessionStorage.removeItem("agenttrace_job");}message("이전 실행 요청을 재조회하지 못했습니다. 실행 상태 다시 조회 또는 저장된 Task/Analysis 상태를 확인하세요.",true);}}}catch(e){signedOut();}});
