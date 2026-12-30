"""Call installed CBT features with bounded inputs. Never pass a live database handle."""
import json

from . import runtime
from .checks import SAMPLE
from .contracts import MODULES, filename
from engine import Problem, require, number, validate
from qwen import tasks


def catalogue():
    active=runtime.installed()
    return [dict(task=n,title=task.splitlines()[0],file=filename(n),ready=n in active,
                 sample=SAMPLE.get(n)) for n,task in enumerate(tasks(),1)]


def tool(n,args=None):
    require(number(n,1,len(MODULES)),'Unknown feature.')
    if n not in SAMPLE:
        require(args is None,'This exercise uses its own test fixture.')
    else:
        require(args is None or isinstance(args,list),'Use a JSON array of arguments.')
    try:
        return runtime.invoke(n,args)
    except (ValueError,OSError,TypeError,RecursionError) as exc:
        raise Problem('Feature unavailable or invalid input. '+str(exc)[:220],422) from exc


def recent(db,uid):
    data=[]
    rows=db.execute('SELECT id,ended,paper,answers FROM attempts WHERE uid=? AND ended IS NOT NULL '
                    'ORDER BY ended DESC,id DESC LIMIT 12',(uid,))
    for row in rows:
        # No names, passwords, open attempts, original stems or choice text.
        paper=[{k:q[k] for k in ('id','subject','topic','correct')} for q in json.loads(row['paper'])]
        data.append(dict(id=row['id'],ended=row['ended'],paper=paper,answers=json.loads(row['answers'])))
    return data[::-1]


def coach(history,minutes):
    require(number(minutes,1,30),'Choose 1–30 minutes.')
    active=runtime.installed()
    if not history or 1 not in active:
        return []
    events=tool(2,[history]) if 2 in active else [
        [q['id'],q['subject'],q['topic'],None if a is None else q['correct']==a]
        for paper in history for q,a in zip(paper['paper'],paper['answers'])]
    topics=tool(1,[events,12])
    require(isinstance(topics,list) and len(topics)<=12,'Unexpected topic results.',422)
    available={(q['subject'],q['topic']) for p in history for q in p['paper']}
    candidates=[]
    for i,v in enumerate(topics,1):
        require(isinstance(v,list) and len(v)==4 and isinstance(v[0],str) and isinstance(v[1],str)
                and (v[0],v[1]) in available and number(v[3],3,2160) and number(v[2],0,v[3]),
                'Invalid topic record.',422)
        # A minute per question, with at most five minutes for a topic.
        candidates.append([i,min(5,v[3],minutes)*60,max(1,100-round(100*v[2]/v[3]))])
    if 3 in active:
        picks=tool(3,[candidates,minutes*60])
    else:
        remaining=minutes*60
        picks=[]
        for i,cost,_ in candidates:
            if cost<=remaining:
                picks.append(i)
                remaining-=cost
    require(isinstance(picks,list) and all(number(i,1,len(topics)) for i in picks)
            and len(set(picks))==len(picks) and sum(candidates[i-1][1] for i in picks)<=minutes*60,
            'Study plan exceeded its budget.',422)
    return [dict(subject=topics[i-1][0],topic=topics[i-1][1],right=topics[i-1][2],
                 seen=topics[i-1][3],count=candidates[i-1][1]//60) for i in picks]


def parse_csv(text):
    require(isinstance(text,str) and len(text)<=200000,'Use a CSV under 200,000 characters.')
    rows=tool(13,[text])
    require(isinstance(rows,list) and 1<=len(rows)<=100,'Expected 1–100 items.')
    for row in rows:
        validate(row)
    return rows
