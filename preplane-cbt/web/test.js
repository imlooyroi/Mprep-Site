'use strict';
let sheet, tick, offset=0, generation=0, synced=0, saving=null, saveError='', closingPaper=false;
const answered=()=>sheet.answers.filter(x=>x!==null).length;
const timeString=s=>[Math.floor(s/3600),Math.floor((s%3600)/60),s%60].map(v=>String(v).padStart(2,'0')).join(':');
const left=()=>sheet.deadline?Math.max(0,sheet.deadline-Math.floor((Date.now()+offset)/1000)):null;
actions.resume=async id=>openPaper(await api('attempt',{id}));
actions.review=actions.resume;
function openPaper(data){
  clearInterval(tick);modal.close();sheet=data;
  synced=generation=0;saveError='';saving=null;closingPaper=false;
  offset=data.now*1000-Date.now();
  if(data.ended)return results('all');
  displayPaper();tick=setInterval(updateClock,500);
}
function updateClock(){
  if(screen!=='test'||!sheet.deadline)return;
  const t=left(),el=$('#clock');
  if(el){el.textContent=timeString(t);el.classList.toggle('warn',t<=60)}
  if(!t&&!closingPaper)perform('expire');
}
function syncStatus(){
  const el=$('#sync');
  if(el)el.innerHTML=saveError?`<span class="warn">${esc(saveError)}</span> ${btn('Retry save','retrySave','link')} ${btn('Reload saved copy','reloadBox','link')}`:
      synced===generation?'All changes saved':'Saving answers…';
}
function payload(){
  return {id:sheet.id,revision:sheet.revision,position:sheet.position,answers:sheet.answers.slice(),flags:sheet.flags.slice()};
}
// Exactly one write in flight. A later tap is included in the next snapshot.
function flush(){
  if(saving)return saving;
  saving=(async()=>{
    while(synced<generation&&!sheet.ended){
      const captured=generation, out=await api('save',payload());
      if(out.ended){await completed(out);return}
      sheet.revision=out.revision;
      synced=captured;saveError='';syncStatus();
    }
  })().catch(e=>{
    saveError=e.status===409?e.message:'Unsaved. Check the local server and retry.';
    syncStatus();throw e;
  }).finally(()=>saving=null);
  return saving;
}
actions.retrySave=flush;
actions.reloadBox=()=>show('Reload saved copy?',`<p>Any unsaved choices in this tab will be discarded. The server keeps the most recent accepted answers.</p>${btn('Reload','resume','primary',sheet.id)}`);
function change(update){
  if(closingPaper||screen!=='test'||left()===0)return;
  const old=document.activeElement;
  const action=old?.dataset?.do;
  const index=Array.from(root.querySelectorAll('button')).indexOf(old);
  update();generation++;saveError='';displayPaper(false);
  if(action==='answer'||action==='flag'){
    const next=root.querySelectorAll('button')[index];
    if(next?.dataset.do===action)next.focus({preventScroll:true});
  }
  flush().catch(()=>{});
}
window.addEventListener('beforeunload',e=>{
  if(screen==='test'&&generation!==synced){e.preventDefault();e.returnValue=''}
});
function displayPaper(top=true){
  const i=sheet.position,q=sheet.paper[i],n=sheet.total,a=sheet.answers[i],flag=sheet.flags.includes(i);
  const first=new Map();
  sheet.paper.forEach((v,j)=>{if(!first.has(v.subject))first.set(v.subject,j)});
  render(`<div class="between examhead"><div class="row">${btn('Exit','leave','outline')}<h2>${esc(sheet.title)}</h2></div>
    <div class="row">${btn('Calculator','calculator','outline')}<span class="inline timer">${icon('clock')}<span id="clock">${sheet.deadline?timeString(left()):'Untimed'}</span></span></div></div>
    <div class="examgrid"><div class="stack"><div class="group">${[...first].map(([s,j])=>btn(s,'jump',s===q.subject?'on':'outline',j)).join('')}</div>
    <article class="panel paper stack"><div class="between wrap">${pill('Question '+(i+1)+' of '+n)}<div class="group">${bookmark(q.id)}${btn(icon('flag',flag)+(flag?'Flagged':'Flag'),'flag',flag?'gold':'outline')}</div></div>
    <div class="question">${esc(q.stem)}</div>
    <div class="notes" role="group" aria-label="Answer choices">${q.choices.map((v,k)=>btn(`<b>${'ABCD'[k]}</b><span>${esc(v)}</span>`,'answer','choice '+(k===a?'selected':''),k)).join('')}</div>
    <div class="between wrap">${btn('Previous','jump','outline',i-1)}${btn('Clear answer','answer','link',null)}
    ${i+1<n?btn('Next '+icon('arrow'),'jump','primary',i+1):btn('Review & submit','submitBox','primary')}</div></article>
    <p class="small keyboard">A–D choose an option · N next · P previous · F flag · S review submission</p>
    </div><aside class="panel stack"><div class="between"><h3>Answer sheet</h3><b>${answered()}/${n}</b></div>
    <div class="track"><div style="width:${pct(answered(),n)}%"></div></div>
    <div class="numbergrid">${sheet.paper.map((_,j)=>btn(String(j+1),'jump',(j===i?'here ':'')+(sheet.answers[j]!==null?'answered ':'')+(sheet.flags.includes(j)?'flag':''),j)).join('')}</div>
    <div class="group">${pill(answered()+' answered','green')}${pill(n-answered()+' blank')}${pill(sheet.flags.length+' flagged','gold')}</div>
    <div id="sync" class="small" aria-live="polite"></div>${btn('Submit paper','submitBox','primary')}</aside></div>`,'test',top);
  const prev=$('.paper [data-do="jump"]');if(prev)prev.disabled=i===0;
  document.querySelectorAll('.choice').forEach((el,k)=>el.setAttribute('aria-pressed',String(k===a)));
  document.querySelectorAll('.numbergrid button').forEach((el,j)=>{
    const mark=sheet.flags.includes(j)?', flagged':'';
    el.setAttribute('aria-label',`Question ${j+1}, ${sheet.answers[j]===null?'blank':'answered'}${mark}`);
    if(j===i)el.setAttribute('aria-current','step');
  });
  const grid=$('.numbergrid'),here=$('.here');
  grid.scrollTop=here.getBoundingClientRect().top-grid.getBoundingClientRect().top-grid.clientHeight/2;
  syncStatus();
}
actions.answer=k=>change(()=>sheet.answers[sheet.position]=k);
actions.jump=i=>{
  if(i<0||i>=sheet.total)return;
  change(()=>sheet.position=i);window.scrollTo(0,0);
};
actions.flag=()=>change(()=>{
  const i=sheet.position;
  sheet.flags=sheet.flags.includes(i)?sheet.flags.filter(x=>x!==i):[...sheet.flags,i];
});
document.addEventListener('keydown',e=>{
  if(screen!=='test'||modal.open||e.isComposing||e.target?.matches?.('input,textarea,select,[contenteditable]')||e.ctrlKey||e.altKey||e.metaKey||e.repeat)return;
  const key=e.key.toUpperCase();
  if(/^[A-D]$/.test(key))actions.answer('ABCD'.indexOf(key));
  else if(key==='N'||key==='P')actions.jump(sheet.position+(key==='N'?1:-1));
  else if(key==='F')actions.flag();
  else if(key==='S')actions.submitBox();
  else return;
  e.preventDefault();
});
actions.leave=()=>show('Return to dashboard?',`<p>Your saved answers will be here when you return. ${sheet.deadline?'The timer keeps running while you are away.':'You can resume this untimed practice later.'}</p>${btn('Save and exit','exitNow','primary')}`);
actions.exitNow=async()=>{
  if(closingPaper)return;
  closingPaper=true;
  try{await flush();if(sheet.ended)return;await actions.go('home');clearInterval(tick)}
  finally{closingPaper=false}
};
actions.submitBox=()=>show('Submit this paper?',`<p>${answered()} of ${sheet.total} answered. ${sheet.total-answered()} unanswered and ${sheet.flags.length} flagged. Blank answers count as incorrect. Submission is final.</p>
  ${sheet.answers.includes(null)?btn('Go to first blank','goBlank','outline'):''}
  ${btn('Submit now','submitNow','primary')}${btn('Keep working','close','outline')}`);
actions.goBlank=()=>{modal.close();actions.jump(sheet.answers.indexOf(null))};
async function completed(out){
  clearInterval(tick);modal.close();sheet=out;generation=synced=0;
  state.active=null;
  results('all');
}
actions.submitNow=async()=>{
  if(closingPaper)return;
  closingPaper=true;
  try{await flush();if(!sheet.ended)await completed(await api('finish',payload()))}
  finally{closingPaper=false}
};
let nextCheck=0;
actions.expire=async()=>{
  if(Date.now()<nextCheck||closingPaper)return;
  nextCheck=Date.now()+2500;closingPaper=true;modal.close();
  try{
    if(saving)await saving.catch(()=>{});
    if(sheet.ended)return;
    const data=await api('attempt',{id:sheet.id});
    if(data.ended)await completed(data);
    else offset=data.now*1000-Date.now();
  }catch(e){notify('Time is up. Reconnecting to retrieve your saved score…')}
  finally{closingPaper=false}
};
function results(filter){
  const n=sheet.total,score=sheet.score,missed=n-score,blank=n-answered();
  const questions=sheet.paper.map((q,i)=>({q,i,a:sheet.answers[i]})).filter(({q,i,a})=>filter==='all'||
    (filter==='missed'&&q.correct!==a)||(filter==='flagged'&&sheet.flags.includes(i))||(filter==='blank'&&a===null));
  render(title('Practice results',sheet.title+' · '+sheet.reason+' · '+date(sheet.ended),btn('Dashboard','go','outline','home'))+
    `<div class="pair"><section class="panel stack"><div class="between wrap"><div>${pill(pct(score,n)>=state.user.goal?'Goal reached':'Practice score',pct(score,n)>=state.user.goal?'green':'')}
    <div class="score">${score} / ${n} correct</div><p>${missed-blank} wrong · ${blank} blank · ${timeString(sheet.ended-sheet.started)}</p></div>
    ${ring(pct(score,n),'accuracy')}</div><div class="group">${missed?btn('Retry mistakes','mistakes','primary'):btn('New test','go','primary','practice')}${btn('Print results','print','outline')}${state.features?.includes(4)?btn('Next review date','reviewDay','outline',sheet.ended,score,n):''}</div></section>
    <section class="panel stack"><h2>Subject breakdown</h2>${Object.entries(sheet.breakdown).map(([s,p])=>`<div><div class="between"><b>${esc(s)}</b><small>${p.right}/${p.total} · ${pct(p.right,p.total)}%</small></div><div class="track"><div style="width:${pct(p.right,p.total)}%"></div></div></div>`).join('')}</section></div>
    <div class="between section wrap"><h2>Answer review</h2><div class="group">${[['all','All'],['missed','Missed'],['blank','Blank'],['flagged','Flagged']].map(([x,t])=>btn(t,'filter',x===filter?'on':'outline',x)).join('')}</div></div>
    <div class="stack">${questions.map(({q,i,a})=>`<article class="panel stack"><div class="between wrap"><div class="group">${pill((i+1)+' · '+q.subject)}${pill(q.topic,'green')}${pill(a===null?'Blank':q.correct===a?'Correct':'Incorrect',q.correct===a?'green':'red')}${sheet.flags.includes(i)?pill('Flagged','gold'):''}</div>${bookmark(q.id)}</div>
    <h3 class="text">${esc(q.stem)}</h3>${solution(q,a)}</article>`).join('')||'<p>No answers match this filter.</p>'}</div>`,'review',false);
  if(filter==='all')window.scrollTo(0,0);
}
actions.print=()=>window.print();
actions.filter=results;
actions.mistakes=async()=>openPaper(await api('start',{title:'Retry mistakes',from:sheet.id}));
let calc;
actions.calculator=()=>{
  calc={value:'0',previous:null,operation:null,reset:false};
  show('Calculator',`<div class="calc"><output id="display">0</output>${['C','⌫','÷','×','7','8','9','−','4','5','6','+','1','2','3','=','0','.','±'].map(v=>btn(v,'key',v==='='?'primary':'outline',v)).join('')}</div>`);
};
actions.key=k=>{
  const c=calc;
  if(k==='C'||c.value==='Error')return actions.calculator();
  if(/^[0-9.]$/.test(k)){
    if(c.reset){c.value='0';c.reset=false}
    if(!(k==='.'&&c.value.includes('.'))&&c.value.length<15)c.value=c.value==='0'&&k!=='.'?k:c.value+k;
  }else if(k==='⌫')c.value=c.value.slice(0,-1).replace(/^[-]$/,'')||'0';
  else if(k==='±')c.value=String(-Number(c.value));
  else{
    if(c.operation&&!c.reset){
      const a=c.previous,b=Number(c.value),r={'+':a+b,'−':a-b,'×':a*b,'÷':a/b}[c.operation];
      c.value=Number.isFinite(r)?String(Number(r.toPrecision(12))):'Error';
    }
    c.previous=Number(c.value);c.operation=k==='='?null:k;c.reset=true;
  }
  $('#display').textContent=c.value;
};
