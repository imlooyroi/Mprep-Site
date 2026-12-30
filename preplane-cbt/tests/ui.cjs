// Dependency-free unit tests for rendering and save ordering. No browser is required.
const {strict:assert}=require('node:assert');
const vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const nodes=new Map();
function element(name){
  if(!nodes.has(name))nodes.set(name,{innerHTML:'',value:'',focus(){},close(){this.open=false},showModal(){this.open=true},
    setAttribute(){},getBoundingClientRect(){return {top:0}},querySelectorAll(){return []}});
  return nodes.get(name);
}
const context=vm.createContext({
  document:{querySelector:element,querySelectorAll:()=>[],addEventListener(){}},
  window:{scrollTo(){},addEventListener(){}},setInterval:()=>1,clearInterval(){},setTimeout(){},clearTimeout(){},
  console,assert
});
const run=s=>vm.runInContext(s,context);
for(const f of ['app','test','features'])run(fs.readFileSync(path.join(__dirname,'..','web',f+'.js'),'utf8'));
run(`
state={user:{username:'Kemi',goal:75,admin:0},catalog:{English:{Grammar:60},Biology:{Cells:40}},saved:[],history:[]};
dashboard();
assert(root.innerHTML.includes("Welcome, Kemi"));
assert(root.innerHTML.includes("Set up mock"));
state.features=[1,2,3,13,19];
progress();
assert(root.innerHTML.includes("Build my plan"));
assert($("#bar").innerHTML.includes("Tools"));
assert.equal(hasFeature(13),true);
assert.equal(hasFeature(21),false);
actions.importBox();
assert(modal.innerHTML.includes('Parse pasted CSV'));
modal.close();
assert.equal(pct(3,4),75);
assert.equal(timeString(7200),"02:00:00");
assert.equal(timeString(59),"00:00:59");
assert(!solution({choices:["<b>","Y","Z","N"],correct:0,explanation:"<img src=x>"},1).includes("<img"));
actions.calculator();
for(const key of ["8","÷","2","="])actions.key(key);
assert.equal(calc.value,"4");
const base={id:1,total:2,title:"Quick drill",now:1700000000,started:1700000000,deadline:null,revision:0,
  answers:[null,null],position:0,flags:[],paper:[1,2].map(id=>({id,subject:"English",topic:"Grammar",choices:["A","B","C","D"],stem:"Question "+id}))};
openPaper(base);
assert(root.innerHTML.includes("Question 1 of 2"));
let requests=[],release;
api=async (action,data)=>{
  requests.push({action,data});
  if(requests.length===1)await new Promise(resolve=>release=resolve);
  return {revision:data.revision+1,ended:null};
};
actions.answer(2);actions.flag();actions.jump(1);actions.answer(1);
assert.equal(requests.length,1);
assert.equal(requests[0].data.answers[1],null);
release();
`);
(async()=>{
  await run('saving');
  run(`
    assert.equal(requests.length,2);
    assert.equal(requests[1].data.revision,1);
    assert.deepEqual(requests[1].data.answers,[2,1]);
    assert.deepEqual(requests[1].data.flags,[0]);
    assert.equal(requests[1].data.position,1);
    assert.equal(generation,synced);
    api=async()=>{throw Object.assign(new Error('Stale tab'),{status:409})};
    actions.answer(null);
  `);
  await assert.rejects(run('saving'),/Stale tab/);
  run(`
    assert.equal(saveError,"Stale tab");
    assert(generation>synced);
    assert($('#sync').innerHTML.includes('Reload saved copy'));
    for(const q of sheet.paper){q.correct=2;q.explanation='Example explanation'}
    sheet.ended=sheet.started+20;sheet.score=1;sheet.reason="Submitted";
    sheet.breakdown={English:{right:1,total:2}};
    results('missed');
    assert(!root.innerHTML.includes('Question 1</h3>'));
    assert(root.innerHTML.includes('Question 2</h3>'));
    assert(root.innerHTML.includes('Example explanation'));
    results('flagged');
    assert(root.innerHTML.includes('Question 1</h3>'));
    assert(!root.innerHTML.includes('Question 2</h3>'));
  `);
  console.log('Passed dashboard, escaping, clock, calculator, answer queue, conflicts and result filters.');
})().catch(e=>{console.error(e);process.exitCode=1});
