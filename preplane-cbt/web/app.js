'use strict';
const $=s=>document.querySelector(s), root=$('#main'), modal=$('#dialog');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const paths={
  home:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  book:'M12 5q-5-3-10-1v15q5-2 10 1 5-3 10-1V4q-5-2-10 1v15',
  paper:'M6 3h12v18H6z M9 8h6 M9 12h6 M9 16h4',
  chart:'M4 3v17h17 M8 15v-4 M13 15V6 M18 15V9',
  save:'M6 3h12v18l-6-4-6 4z', arrow:'M5 12h14m-6-6 6 6-6 6', down:'m6 9 6 6 6-6',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 7v5l3 2',
  flag:'M5 21V4c5-5 9 4 15 0v10c-6 4-10-5-15 0', gear:'M4 5h16M4 12h16M4 19h16M8 3v4m8 3v4m-6 3v4',
  check:'m4 12 5 5L20 6', science:'M9 3h6M10 3v6L4 19q0 2 2 2h12q2 0 2-2L14 9V3 M8 14h8',
  leaf:'M5 19C-1 4 13 6 21 3c0 10-1 20-16 16Zm-2 3L16 9',
  math:'M4 6h6M7 3v6m7-3h6M4 15l6 6m0-6-6 6m10-5h6m-6 4h6',
  bolt:'M14 2 4 14h7l-1 8 10-12h-7z',
  bank:'m2 9 10-6 10 6H2Zm3 2v7m5-7v7m4-7v7m5-7v7M2 21h20',
  pen:'m4 16 12-12 4 4-12 12H4z M14 6l4 4', close:'M6 6l12 12M18 6 6 18',
  next:'m9 6 6 6-6 6', target:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0'
};
const icon=(name,fill=false)=>`<svg aria-hidden="true" viewBox="0 0 24 24" fill="${fill?'currentColor':'none'}" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
const btn=(label,action,cls='',...args)=>`<button type="button" class="${cls}" data-do="${action}" data-args="${esc(JSON.stringify(args))}">${label}</button>`;
const pill=(text,cls='')=>`<span class="pill ${cls}">${esc(text)}</span>`;
const pct=(x,n)=>n?Math.round(x/n*100):0;
const date=t=>new Date(t*1000).toLocaleString('en-GB',{day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'});
const count=obj=>Object.values(obj).reduce((s,x)=>s+x,0);
const options=(items,value)=>items.map(x=>`<option value="${esc(x)}" ${x===value?'selected':''}>${esc(x)}</option>`).join('');
let state, screen='home', messageTimer, draft, searchState={}, busy=false;
const actions={};
async function api(route, data={}){
  const r=await fetch('/api/'+route,{method:'POST',headers:{'Content-Type':'application/json','X-Prep':'1'},body:JSON.stringify(data)});
  const result=await r.json();
  if(!r.ok) throw Object.assign(new Error(result.error),{status:r.status});
  return result;
}
function notify(msg){
  if(modal.open&&$('#notice')){$('#notice').textContent=msg;return}
  clearTimeout(messageTimer); $('#status').textContent=msg;
  messageTimer=setTimeout(()=>$('#status').textContent='',5200);
}
function show(title,html){
  modal.innerHTML=`<div class="stack"><div class="between"><h2 id="dialogTitle">${esc(title)}</h2><button type="button" data-do="close" aria-label="Close">${icon('close')}</button></div>${html}<p class="warn" id="notice" role="alert"></p></div>`;
  modal.setAttribute('aria-labelledby','dialogTitle');
  if(!modal.open) modal.showModal();
}
actions.close=()=>modal.close();
async function perform(action,...args){
  try{await actions[action](...args)}catch(e){notify(e.message)}
}
document.addEventListener('click',e=>{
  const el=e.target.closest('button[data-do]');
  if(el&&!el.disabled) perform(el.dataset.do,...JSON.parse(el.dataset.args||'[]'));
});
function title(name,detail,right=''){
  return `<div class="between heading"><div><h1>${esc(name)}</h1><p>${esc(detail)}</p></div>${right}</div>`;
}
function render(html,where,top=true){
  screen=where;
  const nav=[['home','home','Dashboard'],['practice','paper','Practice'],['library','book','Library'],['progress','chart','Progress']];
  nav.push(['tools','bolt','Tools']);
  if(state.user.admin)nav.push(['admin','gear','Editor']);
  const name=state.user.username||'Guest';
  const brand=`<svg viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="11" fill="#5540d1"/><path d="M8 10q5-1 10 2 5-3 10-2v15q-5-1-10 2-5-3-10-2Z" fill="#fff"/><path d="M18 13v13" stroke="#c7bfff" stroke-width="2"/><path d="m19 15 3 3 8-9" fill="none" stroke="#5945ce" stroke-width="5"/><path d="m19 15 3 3 8-9" fill="none" stroke="#dcff87" stroke-width="3"/></svg>PrepLane`;
  $('#bar').innerHTML=where==='test'?'':
    `<div>${btn(brand,'go','brand','home')}<nav>${nav.map(([id,s,label])=>btn(icon(s)+label,'go',id===where?'on':'',id)).join('')}</nav>
    ${btn(`<span class="avatar">${esc(name[0].toUpperCase())}</span><span class="trim">${esc(name)}</span>${icon('down')}`,'account','user')}</div>`;
  root.innerHTML=html;
  if(top){window.scrollTo(0,0);root.focus({preventScroll:true})}
}
const colours=[['book','#eae7ff','#5b47c7'],['math','#dff5f1','#137966'],['leaf','#e5f4d7','#42761c'],['science','#ffeadb','#b94f14'],['bolt','#fff1c9','#8a5d00'],['chart','#e2edff','#3464b9'],['bank','#ffe2ef','#ad3c71'],['pen','#e9e9f6','#4a4b87']];
function subjects(chosen=[],setup=false){
  return `<div class="cards">${Object.entries(state.catalog).map(([s,v],i)=>{
    const [mark,bg,fg]=colours[i], picked=chosen.includes(s);
    return btn(`<span class="tile" style="--tile:${bg};--tone:${fg}">${icon(mark)}</span><span><b>${s}</b><small>${count(v)} questions</small></span>${icon(picked?'check':'next')}`,
      setup?'choose':'subject','subject '+(picked?'selected':''),s);
  }).join('')}</div>`;
}
function ring(value,caption){
  return `<div class="ring" style="--value:${value}%"><div><strong>${value}%</strong><small>${esc(caption)}</small></div></div>`;
}
function stats(){
  const h=state.history;
  return {total:h.reduce((n,x)=>n+x.total,0),right:h.reduce((n,x)=>n+x.score,0),n:h.length};
}
function rows(list){
  if(!list.length)return `<div class="panel empty"><span class="tile">${icon('chart')}</span><div><h3>Your first score will appear here</h3><p>Finish a drill to see your accuracy and review each answer.</p></div>${btn('Try 5 questions','quick','outline')}</div>`;
  return `<div class="panel">${list.map(x=>`<div class="entry between"><div><h3>${esc(x.title)} · ${Object.keys(x.breakdown).join(', ')}</h3><small>${date(x.ended)} · ${x.score}/${x.total} correct · ${x.reason}</small></div><div class="row">${pill(pct(x.score,x.total)+'%',pct(x.score,x.total)>=state.user.goal?'green':'gold')}${btn('Review '+icon('next'),'review','outline',x.id)}</div></div>`).join('')}</div>`;
}
function activeBox(){const a=state.active;
  return a?`<div class="hint between wrap"><b>${a.title} · ${a.answered}/${a.total} answered</b>${btn('Resume paper','resume','primary',a.id)}</div>`:'';
}
function dashboard(){
  const {n,total,right}=stats(),a=state.active,v=pct(right,total);
  render(title(state.user.username?'Welcome, '+state.user.username:'Your study desk','Choose a subject or sit a full practice paper.',btn(icon('save')+'Saved ('+state.saved.length+')','library','outline',true))+
    `<section class="hero"><div class="heroart"><div><span class="eyebrow">${a?'PAPER IN PROGRESS':'UTME SIMULATOR'}</span>
      <h2>${a?'Pick up where you left off':'Ready for a mock exam?'}</h2>
      <p>${a?a.title+' · '+a.answered+' of '+a.total+' answered. '+(a.deadline?'The clock is still running.':'Your progress is saved.'):'Four subjects, 180 questions and two hours on the clock.'}</p>
      ${a?btn('Resume paper '+icon('arrow'),'resume','lime',a.id):btn('Set up mock '+icon('arrow'),'preset','lime',1)}</div><img alt="" src="/art.svg"></div>
      <div class="panel goal"><div class="between"><h2>Practice accuracy</h2>${btn(icon('target')+'Goal '+state.user.goal+'%','goal','link')}</div>
      ${ring(v,n?'all sessions':'no tests yet')}<p class="center">${n?right+' correct out of '+total+' questions':'Complete a practice set to track your goal.'}</p></div></section>
    <div class="section between"><h2>Practise by subject</h2>${btn('Custom test '+icon('arrow'),'preset','link',5)}</div>${subjects()}
    <div class="section between"><h2>Recent sessions</h2>${btn('See progress '+icon('arrow'),'go','link','progress')}</div>${rows(state.history.slice(0,3))}`,'home');
}
actions.go=async where=>{
  modal.close();state=await api('home');
  if(where!=='library'&&where!=='admin')searchState={};
  if(where==='home') dashboard();
  if(where==='practice') actions.preset(0);
  if(where==='library'||where==='admin') await actions.library(false,where==='admin');
  if(where==='progress') progress();
  if(where==='tools')await actions.tools();
};
actions.account=()=>{
  const name=state.user.username;
  show(name||'Guest account',name?
    `<p>Local profile · ${state.user.admin?'Administrator':'Student'}</p>${btn('Sign out','logout','outline')}`:
    `<p>Register to keep your current results under a local username. Signing in to another account leaves this guest session behind.</p>
     ${btn('Create account','auth','primary','register')}${btn('Sign in','auth','outline','login')}`);
};
actions.logout=async()=>{await api('logout');await actions.go('home')};
actions.auth=mode=>{
  const label=mode==='login'?'Sign in':'Create account';
  show(label,`<form class="stack" id="auth"><label>Username<input name="username" autocomplete="username" maxlength="28" minlength="3" pattern="[A-Za-z0-9_\\-]+" required></label>
   <label>Password<input name="password" type="password" autocomplete="${mode==='login'?'current':'new'}-password" required minlength="10" maxlength="128" placeholder="At least 10 characters"></label>
   <small>Only this local instance recognises your credentials. Use a unique password.</small><button class="primary">${label}</button></form>`);
  $('#auth').onsubmit=async e=>{e.preventDefault();try{await api(mode,Object.fromEntries(new FormData(e.target)));await actions.go('home')}catch(err){notify(err.message)}};
};
actions.goal=()=>{
  show('Practice goal',`<label>Target accuracy (%)<input type="number" id="goal" min="1" max="100" value="${state.user.goal}"></label>${btn('Save goal','setGoal','primary')}`);
};
actions.setGoal=async()=>{await api('goal',{goal:Number($('#goal').value)});await actions.go('home')};
const formats=[
 ['Quick drill','5 questions · untimed',5,0],['UTME mock','English + 3 subjects · 120 min',40,120],
 ['WAEC practice','20 objectives · 25 min',20,25],['NECO practice','20 objectives · 20 min',20,20],
 ['Post-UTME','10 per subject · 20 min',10,20],['Custom','Choose your own settings',10,10]
];
actions.preset=(i,s='English',topic='')=>{
  draft={i,title:formats[i][0],subjects:[s],count:formats[i][2],minutes:formats[i][3],topic,saved:false};
  if(topic) draft.count=Math.min(draft.count,state.catalog[s][topic]||1);
  setup(true);
};
actions.subject=s=>actions.preset(0,s);
actions.choose=s=>{
  const a=draft.subjects;
  if(s==='English'&&draft.i===1)return;
  if(a.includes(s)){if(a.length>1)a.splice(a.indexOf(s),1)}
  else if([0,2,3].includes(draft.i))draft.subjects=[s];
  else if(a.length<4)a.push(s);
  else return notify('Choose up to four subjects.');
  draft.topic='';setup(false);
};
function setup(top){
  const d=draft,full=d.i===1,s=d.subjects[0],single=d.subjects.length===1;
  render(title('Set up practice','Original practice questions. Exam names indicate practice formats only.')+`<div class="stack">${activeBox()}
    <div class="trio">${formats.map(([t,b],i)=>btn(`<b>${t}</b><small>${b}</small>`,'preset','preset '+(i===d.i?'selected':''),i)).join('')}</div>
    <div class="between"><h2>${full?'English + three other subjects':[0,2,3].includes(d.i)?'Choose a subject':'Choose up to four subjects'}</h2>${pill(d.subjects.length+' selected')}</div>
    ${subjects(d.subjects,true)}
    <div class="panel stack">${full?'<p>English has 60 questions. Each other subject has 40. The two-hour clock starts when you begin.</p>':
     `<div class="trio">${single?`<label>Topic<select id="topic"><option value="">All topics</option>${options(Object.keys(state.catalog[s]),d.topic)}</select></label>`:''}
     <label>Questions per subject<input type="number" id="amount" min="1" max="60" value="${d.count}"></label>
     <label>Minutes (0 for untimed)<input type="number" id="minutes" min="0" max="180" value="${d.minutes}"></label></div>
     <label class="checkbox"><input type="checkbox" id="savedOnly" ${d.saved?'checked':''}> Only questions I’ve saved</label>`}
    <div class="between wrap"><p id="summary"></p>${btn('Start practice '+icon('arrow'),'start','primary')}</div></div></div>`,'practice',top);
  function update(){
    if(!full){
      d.count=Number($('#amount').value);d.minutes=Number($('#minutes').value);
      d.topic=$('#topic')?.value||'';d.saved=$('#savedOnly').checked;
    }
    const max=Math.min(...d.subjects.map(x=>d.topic?state.catalog[x][d.topic]:count(state.catalog[x])));
    $('#summary').textContent=full?'180 questions · 120 min':(d.count*d.subjects.length)+' questions · '+(d.minutes?d.minutes+' min':'Untimed')+(d.saved?' · Saved only':' · Up to '+max+' per subject');
    $('[data-do="start"]').disabled=!!state.active||(full&&d.subjects.length!==4);
  }
  for(const el of root.querySelectorAll('input,select'))el.oninput=update;
  if($('#topic'))$('#topic').onchange=()=>{
    const topic=$('#topic').value;
    if(topic)$('#amount').value=Math.min(Number($('#amount').value),state.catalog[s][topic]);
    update();
  };
  update();
}
actions.start=async()=>{
  if(busy)return;
  busy=true;try{openPaper(await api('start',draft))}finally{busy=false}
};
actions.quick=()=>{if(state.active)return actions.resume(state.active.id);return actions.preset(0)};
actions.bookmark=async id=>{
  const value=!state.saved.includes(id);
  await api('bookmark',{qid:id,value});
  state.saved=value?[...state.saved,id]:state.saved.filter(x=>x!==id);
  document.querySelectorAll('[data-do="bookmark"]').forEach(b=>{
    if(JSON.parse(b.dataset.args)[0]===id)b.innerHTML=bookmarkLabel(id);
  });
  if(screen==='library'&&searchState.saved)await loadLibrary();
};
const bookmarkLabel=id=>icon('save',state.saved.includes(id))+(state.saved.includes(id)?'Saved':'Save');
const bookmark=id=>btn(bookmarkLabel(id),'bookmark','link',id);
function solution(q,answer=undefined){
  return `<div class="options">${q.choices.map((c,i)=>`<div class="choice ${q.correct===i?'correct':i===answer?'incorrect':''}"><b>${'ABCD'[i]}</b><span>${esc(c)}${i===answer?' · Your answer':''}${i===q.correct?' · Correct':''}</span></div>`).join('')}</div>
  <div class="explain"><b>Explanation</b><p>${esc(q.explanation)}</p></div>`;
}
actions.library=async(saved=false,admin=false)=>{
  if(state.active&&!admin){render(title('Question library','Finish the current paper to browse explanations.')+activeBox(),'library');return}
  searchState={subject:'',search:'',topic:'',page:0,saved,admin};await loadLibrary(true);
};
async function loadLibrary(top=false){
  const f=searchState,ad=f.admin,res=await api(ad?'manage':'library',f),pages=Math.ceil(res.count/12);
  if(!res.items.length&&f.page>0){f.page--;return loadLibrary(top)}
  if(f!==searchState)return;
  f.items=res.items;
  render(title(ad?'Question editor':'Question library',ad?'Review the bank, import questions and retire outdated items.':'Browse questions and check the reasoning behind each answer.',
      ad?btn('Import JSON','importBox','primary'):btn(icon('save')+(f.saved?'Show all':'Saved only'),'library','outline',!f.saved))+
    `<div class="stack"><form class="filters" id="search"><label>Find a question<input name="search" maxlength="180" value="${esc(f.search)}" placeholder="Keyword or topic"></label>
    <label>Subject<select name="subject" id="filterSubject"><option value="">All subjects</option>${options(Object.keys(state.catalog),f.subject)}</select></label>
    <label>Topic<select name="topic" id="filterTopic"><option value="">All topics</option>${options(Object.keys(state.catalog[f.subject]||{}),f.topic)}</select></label><button class="primary">Search</button></form>
    <div class="between"><b>${res.count} questions</b><small>${pages?'Page '+(f.page+1)+' of '+pages:''}</small></div>
    ${res.items.map(q=>`<article class="panel stack"><div class="between wrap"><div class="group">${pill(q.subject)}${pill(q.topic,'green')}</div>${ad?btn(q.active?'Retire':'Restore','toggle','outline',q.id,!q.active):bookmark(q.id)}</div>
     <h3 class="text">${esc(q.stem)}</h3>
     ${ad?`<details><summary>Show choices and explanation</summary><div class="stack spaced">${solution(q)}</div></details>`:
     `<div id="study-${q.id}" class="stack">${studyCard(q)}</div>`}</article>`).join('')||'<div class="panel"><p>No matches. Change your search or save a question first.</p></div>'}
    <div class="between">${f.page?btn('Previous','page','outline',-1):'<span></span>'}${f.page+1<pages?btn('Next','page','outline',1):''}</div></div>`,ad?'admin':'library',top);
  $('#filterSubject').onchange=e=>$('#filterTopic').innerHTML='<option value="">All topics</option>'+options(Object.keys(state.catalog[e.target.value]||{}),'');
  $('#search').onsubmit=e=>{e.preventDefault();Object.assign(f,Object.fromEntries(new FormData(e.target)),{page:0});loadLibrary().catch(e=>notify(e.message))};
}
function studyCard(q){
  return `<div class="options">${q.choices.map((c,i)=>btn(`<b>${'ABCD'[i]}</b><span>${esc(c)}</span>`,'study','choice',q.id,i)).join('')}</div>
    <div class="between wrap"><small>Self-check · excluded from scores</small>${btn('Show explanation','study','link',q.id,null)}</div>`;
}
actions.study=(id,answer)=>{
  const q=searchState.items.find(x=>x.id===id);
  const header=answer===null?'':answer===q.correct?pill('Correct','green'):pill('Try this concept again','gold');
  $('#study-'+id).innerHTML=`<div>${header}</div>${solution(q,answer)}<div class="group">${btn('Try again','revisit','outline',id)}${btn('Practise '+esc(q.topic)+' '+icon('arrow'),'preset','link',0,q.subject,q.topic)}</div>`;
};
actions.revisit=id=>$('#study-'+id).innerHTML=studyCard(searchState.items.find(x=>x.id===id));
actions.page=step=>{searchState.page+=step;return loadLibrary(true)};
actions.toggle=async(qid,active)=>{await api('toggle',{qid,active});state=await api('home');await loadLibrary()};
actions.importBox=()=>show('Add questions',`<p>Paste a JSON array with 1–100 original questions. Use 0 for the first correct choice, 1 for the second, and so on.</p><label>Question batch${state.features?.includes(13)?' · JSON or CSV with header subject,topic,stem,A,B,C,D,correct,explanation':''}<textarea id="batch" rows="10" spellcheck="false">[{"subject":"Mathematics","topic":"Algebra","stem":"Solve 3x + 2 = 20.","choices":["6","5","4","7"],"correct":0,"explanation":"Subtract 2 and divide by 3."}]</textarea></label>${state.features?.includes(13)?btn('Parse pasted CSV to JSON','previewCSV','outline'):''}${btn('Validate and import','importNow','primary')}`);
actions.importNow=async()=>{
  const res=await api('import',{items:JSON.parse($('#batch').value)});
  modal.close();state=await api('home');await actions.library(false,true);notify(res.added+' questions imported.');
};
function progress(){
  const {n,total,right}=stats(), h=state.history, by={};
  for(const x of h)for(const [s,p] of Object.entries(x.breakdown)){
    by[s]??={right:0,total:0};by[s].right+=p.right;by[s].total+=p.total;
  }
  render(title('Your progress','Accuracy includes skipped questions.',n?btn('Export CSV','csv','outline'):'')+
    `<div class="trio">${[['Papers completed',n],['Correct answers',right+' / '+total],['Overall accuracy',pct(right,total)+'%']].map(([l,v])=>`<div class="panel"><small>${l}</small><div class="score">${v}</div></div>`).join('')}</div>`+
    (n?`<div class="pair spaced"><div class="panel"><h2>Recent scores</h2><p>Up to 8 papers, latest on the right</p><div class="chart">${h.slice(0,8).reverse().map(r=>`<div style="height:${Math.max(1,pct(r.score,r.total))}%"><span>${pct(r.score,r.total)}%</span></div>`).join('')}</div></div>
      <div class="panel stack"><h2>Subjects to revisit first</h2>${Object.entries(by).sort((a,b)=>a[1].right/a[1].total-b[1].right/b[1].total).map(([s,v])=>`<div><div class="between">${btn(s+' '+icon('arrow'),'subject','link',s)}<small>${v.right}/${v.total} · ${pct(v.right,v.total)}%</small></div><div class="track"><div style="width:${pct(v.right,v.total)}%"></div></div></div>`).join('')}</div></div>`:'')+
    (state.features?.includes(1)?`<section class="panel stack spaced"><h2>Study plan</h2><p>Uses your last twelve finished papers. Allow one minute per question.</p>
    <div class="group"><label>Minutes<input id="study-minutes" type="number" min="1" max="30" value="10"></label>${btn('Build my plan','plan','primary')}</div><div id="plan-result" aria-live="polite"></div></section>`:'')+
    '<h2 class="section">Session history</h2>'+rows(h),'progress');
}
actions.csv=()=>{
  const body=['id,format,ended_utc,correct,total,accuracy_percent',...state.history.map(x=>[x.id,x.title,new Date(x.ended*1000).toISOString(),x.score,x.total,pct(x.score,x.total)].join(','))].join('\r\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([body],{type:'text/csv'}));a.download='preplane-scores.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
window.addEventListener('DOMContentLoaded',()=>perform('go','home'));
