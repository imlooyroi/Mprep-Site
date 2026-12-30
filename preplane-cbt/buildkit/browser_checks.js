// Runs inside an isolated JavaScriptCore context. No browser or native APIs.
async function exercise(number, fn, args) {
  const expect = (got, want) => {
    if (JSON.stringify(got)!==JSON.stringify(want))
      throw Error('Expected '+JSON.stringify(want)+', got '+JSON.stringify(got));
  };
  if(number===19) {
    if(args!==null) return fn(...args);
    for(const [i,k,j] of [[7,'ArrowDown',9],[8,'ArrowUp',4],[9,'ArrowDown',9],
        [8,'ArrowLeft',8],[3,'ArrowRight',3],[9,'Home',8],[8,'End',9],[1,'z',1],
        [2,'ArrowRight',3],[5,'ArrowLeft',4],[0,'ArrowUp',0]]) {
      expect(fn(i,k,10,4),j);
    }
    let invalid=0;
    for (const a of [[-1,'Home',10,4],[1,'End',1,4],[0,'End',5,0],[0,'End',0,1]]) {
      try { fn(...a); } catch { invalid++; }
    }
    expect(invalid,4);
    return fn(7,'ArrowDown',10,4);
  }
  if(number===20) {
    let release, active=0, high=0;
    const calls=[];
    const gate=new Promise(resolve=>{release=resolve;});
    const s=fn(async (snapshot,rev)=>{
      high=Math.max(high,++active);
      if(calls.length===0) await gate;
      calls.push([snapshot.answer[0],rev]);
      active--;
      return rev+1;
    },4);
    const a={answer:['A']};
    s.edit(a);
    await Promise.resolve();
    a.answer[0]='X';
    s.edit({answer:['B']});s.edit({answer:['C']});
    release();
    await s.flush();
    expect(high,1);
    expect(calls,[['A',4],['C',5]]);
    let attempts=0;
    const r=fn(async (snapshot,rev)=>{
      if(++attempts===1) throw Error('offline');
      expect(snapshot.id,7);expect(rev,0);
      return 1;
    },0);
    r.edit({id:7});
    let failed=false;
    try{await r.flush();}catch{failed=true;}
    expect(failed,true);
    expect(attempts,1);
    await r.flush();
    expect(attempts,2);
    return {calls,maxConcurrent:high,recoveryAttempts:attempts};
  }
  const events=[];
  let active='old';
  const store={active:async()=>active,
    stage:async(v,id,item)=>{expect(item,'q'+id);events.push(['stage',v,id]);},
    activate:async v=>{events.push(['activate',v]);active=v;},
    discard:async v=>{events.push(['discard',v]);}};
  const get=async id=>'q'+id;
  const pack={version:'new',ids:[1,2,3]};
  let failed=false;
  try{await fn(pack,store,get,async id=>id!==3);}catch{failed=true;}
  expect(failed,true);
  expect(active,'old');
  expect(events.filter(x=>x[0]==='discard'),[['discard','new']]);
  expect(events.filter(x=>x[0]==='activate'),[]);
  events.length=0;
  await fn(pack,store,get,async()=>true);
  expect(events,[['stage','new',1],['stage','new',2],['stage','new',3],['activate','new']]);
  await fn(pack,store,get,async()=>true);
  expect(events.length,4);
  return {active,events};
}
