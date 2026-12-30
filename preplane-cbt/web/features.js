'use strict';
// Only JSON crosses the feature boundary. Generated source is never served as a script.
const hasFeature=n=>state.features?.includes(n);
actions.tools=async()=>{
  const {items}=await api('tools');
  const ready=items.filter(x=>x.ready);
  render(title('CBT tools',ready.length+' of 24 modules installed on this computer.',btn('Refresh','tools','outline'))+
    `<div class="stack">
      <div class="panel stack">
        <label>Project feature<select id="tool-choice">${items.map(x=>`<option value="${x.task}" ${x===ready[0]?'selected':''}>${esc(x.title)} · ${x.ready?'Ready':'Pending'}</option>`).join('')}</select></label>
        <div id="tool-detail" class="stack"></div>
      </div>
      <div class="hint">Run <code>python3 qwen.py --all</code> in Ubuntu to install passing features, then refresh this list. Runs here use only test inputs. They cannot update a student’s score or authorise a payment.</div>
    </div>`,'tools');
  function detail(){
    const item=items[Number($('#tool-choice').value)-1];
    $('#tool-detail').innerHTML=`<small>enhancements/${esc(item.file)}</small>`+
      (!item.ready?`<p>Run the batch or use <code>python3 qwen.py ${item.task} --apply</code> to install this feature.</p>`:
      (item.sample?`<label>Arguments as JSON<textarea rows="9" id="tool-args" spellcheck="false">${esc(JSON.stringify(item.sample,null,2))}</textarea></label>`:
        '<p>This exercise runs a fixed simulation in a separate process. Database exercises use an empty in-memory database with sample rows.</p>')+
      `<div>${btn(item.sample?'Run feature':'Run simulation','runTool','primary',item.task)}</div><pre class="hint" id="tool-result" style="white-space:pre-wrap;overflow-wrap:anywhere" aria-live="polite">Your result appears here.</pre>`);
  }
  $('#tool-choice').onchange=detail;
  detail();
};
actions.runTool=async task=>{
  const out=$('#tool-result');
  out.textContent='Running…';
  try{
    const args=$('#tool-args')?JSON.parse($('#tool-args').value):null;
    const {result}=await api('tool',{task,args});
    out.textContent=JSON.stringify(result,null,2);
  }catch(e){out.textContent=e.message}
};
actions.plan=async()=>{
  const out=$('#plan-result');
  out.textContent='Checking your recent work…';
  try{
    const {plan}=await api('coach',{minutes:Number($('#study-minutes').value)});
    out.innerHTML=plan.map(p=>`<div class="between entry wrap"><div><h3>${esc(p.subject)} · ${esc(p.topic)}</h3>
      <small>${p.right} of ${p.seen} correct on the latest attempt per question</small></div>
      ${btn('Practise '+p.count,'planDrill','outline',p.subject,p.topic,p.count)}</div>`).join('')||
      '<p>Answer at least three different questions on one topic to build a plan.</p>';
  }catch(e){out.textContent=e.message}
};
actions.planDrill=(s,t,n)=>{
  const available=state.catalog[s]?.[t];
  if(!available)return notify('This topic is no longer available.');
  actions.preset(0,s,t);
  draft.count=Math.min(available,n);
  setup(true);
};
actions.previewCSV=async()=>{
  const {items}=await api('csv-preview',{text:$('#batch').value});
  $('#batch').value=JSON.stringify(items,null,2);
  notify(`Parsed ${items.length} questions. Review the JSON, then select Validate and import.`);
};
actions.reviewDay=async(ended,right,total)=>{
  const day=new Date((ended+3600)*1000).toISOString().slice(0,10);
  const grade=right===total?'correct':'wrong';
  const result=await api('tool',{task:4,args:[null,{id:'paper',day,grade}]});
  if(typeof result.result?.due!=='string')throw Error('No date returned.');
  notify('Suggested first review for this paper · '+result.result.due);
};
// The model suggests a destination only. Moving focus never selects an answer.
document.addEventListener('keydown',async e=>{
  if(screen!=='test'||modal.open||!hasFeature(19)||!e.target.closest?.('.numbergrid'))return;
  if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(e.key))return;
  e.preventDefault();
  const grid=e.target.closest('.numbergrid'),buttons=[...grid.querySelectorAll('button')];
  const index=buttons.indexOf(e.target);
  const columns=getComputedStyle(grid).gridTemplateColumns.split(' ').length;
  try{
    const {result}=await api('tool',{task:19,args:[index,e.key,buttons.length,columns]});
    if(grid.isConnected&&document.activeElement===e.target&&Number.isInteger(result)&&buttons[result])buttons[result].focus();
  }catch(err){notify(err.message)}
});
