"""Generate and apply tested CBT features, or ask for a single draft."""
import argparse
from datetime import datetime
import http.client
import json
from pathlib import Path
import re
import time

ROOT=Path(__file__).resolve().parent
MODEL='qwen3.5:2b-q4_K_M'
PREFERRED=(MODEL,'qwen3.5:2b','qwen2.5-coder:3b','qwen2.5-coder:1.5b')
SYSTEM=(
    "You are building PrepLane, a Nigerian computer-based exam practice web app. "
    "Solve exactly this one task. Use Python standard library, SQLite or plain JavaScript as requested. "
    "Give complete code, no placeholders. Respect the required output shape and edge cases. "
    "Never perform network, shell or file operations in the solution. "
    "Where tests are requested include concise checks. Do not claim you ran anything."
)


def tasks():
    text=(ROOT/'docs'/'QWEN_TASKS.md').read_text(encoding='utf8')
    return re.split(r'^## (?=\d\d\. )',text,flags=re.MULTILINE)[1:]


def installed_models():
    """Keep the exact spelling Ollama reports, including the quantization suffix."""
    conn=http.client.HTTPConnection('127.0.0.1',11434,timeout=10)
    try:
        conn.request('GET','/api/tags')
        resp=conn.getresponse()
        data=json.loads(resp.read())
        if resp.status!=200:
            raise ValueError(data.get('error','Could not list Ollama models.'))
        names=[]
        for entry in data['models']:
            name=entry.get('name') or entry.get('model')
            if (name and not entry.get('remote_host') and not entry.get('remote_model')
                    and not name.casefold().endswith((':cloud','-cloud'))):
                names.append(name)
        return names
    finally:
        conn.close()


def select_model(names, requested=None):
    installed={name.casefold():name for name in names}
    candidates=(requested,) if requested else PREFERRED
    for name in candidates:
        if name.casefold() in installed:
            return installed[name.casefold()]
    if not names:
        raise ValueError('No local models found. Check which server your ollama list command uses.')
    if requested:
        raise ValueError(f'{requested} is unavailable locally. Installed models: '+', '.join(names))
    available=[name for name in names if name.casefold().startswith('qwen')]
    if len(available)==1:
        return available[0]
    raise ValueError('Choose a local model with --model NAME. Installed models: '+', '.join(names))


def ask(task, model, context, *, system=SYSTEM, seed=42):
    request=dict(model=model,stream=False,keep_alive='2m',
                 messages=[dict(role='system',content=system),dict(role='user',content=task.strip())],
                 options=dict(num_ctx=context,num_predict=context-640,temperature=0.15,seed=seed))
    if model.casefold().startswith('qwen3.5:'):
        request['think']=False
    conn=http.client.HTTPConnection('127.0.0.1',11434,timeout=900)
    started=time.monotonic()
    try:
        conn.request('POST','/api/chat',json.dumps(request),{'Content-Type':'application/json'})
        resp=conn.getresponse()
        data=json.loads(resp.read())
        if resp.status!=200:
            raise ValueError(data.get('error','Ollama returned HTTP '+str(resp.status)))
        answer=data['message']['content']
        if not isinstance(answer,str) or not answer.strip():
            raise ValueError('Empty answer returned.')
        elapsed=round(time.monotonic()-started,2)
        tokens=data.get('eval_count',0)
        duration=data.get('eval_duration',0)
        speed=round(tokens*1e9/duration,2) if duration else None
        return answer,dict(model=model,context=context,elapsed_seconds=elapsed,output_tokens=tokens,
                           tokens_per_second=speed,reason=data.get('done_reason','unknown'))
    finally:
        conn.close()


def main():
    bank=tasks()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',nargs='?',type=int,choices=range(1,len(bank)+1))
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--ask',action='store_true',help='Save one Markdown draft only')
    mode.add_argument('--all',action='store_true',help='Generate, test and install tasks 1–24 in order. Resume on rerun.')
    mode.add_argument('--apply',action='store_true',help='Generate, test and install one numbered task, including a replacement')
    mode.add_argument('--status',action='store_true',help='Show local feature files')
    mode.add_argument('--check',action='store_true',help='Run all installed feature checks without Ollama')
    mode.add_argument('--undo',type=int,choices=range(1,len(bank)+1),metavar='N',help='Restore the previous generated version of N')
    parser.add_argument('--attempts',type=int,choices=range(1,6),default=3,help='Maximum calls per task (default 3)')
    parser.add_argument('--model',metavar='NAME',help='Installed model tag from ollama list (default: detect local Qwen)')
    parser.add_argument('--context',type=int,choices=[2048,3072,4096],default=2048)
    args=parser.parse_args()
    if args.task and (args.all or args.status or args.check or args.undo):
        parser.error('For a single task use N --apply or N --ask.')
    if args.apply and not args.task:
        parser.error('Select a task number before --apply.')
    if args.all or args.apply or args.status or args.check or args.undo:
        from buildkit import batch
        try:
            if args.status or args.check:
                ok=batch.inspect(verify=args.check)
                if args.check and not ok:
                    raise SystemExit(1)
                return
            if args.undo:
                with batch.exclusive(ROOT):
                    batch.rt.undo(args.undo)
                print('Restored the previous state of task',args.undo)
                return
            model=select_model(installed_models(),args.model)
            numbers=list(range(1,len(bank)+1)) if args.all else [args.task]
            states=batch.build(bank,numbers,model,ask,args.context,args.attempts,args.apply)
            if not batch.report(states):
                raise SystemExit(1)
        except KeyboardInterrupt:
            raise SystemExit('Stopped. Run --all to resume from the last passing task.')
        except (OSError,http.client.HTTPException,ValueError,KeyError) as exc:
            raise SystemExit(f'{exc}\nInstalled features were kept. Re-run --all after resolving the problem.') from exc
        return
    if not args.task:
        if args.ask:
            parser.error('Select one task number.')
        print('\n'.join(t.splitlines()[0] for t in bank))
        return
    task=bank[args.task-1].strip()
    if not args.ask:
        print(SYSTEM+'\n\n'+task)
        return
    try:
        model=select_model(installed_models(),args.model)
        print('Requesting a local draft from',model,'…',flush=True)
        text,metrics=ask(task,model,args.context)
    except (OSError,http.client.HTTPException,ValueError,KeyError) as exc:
        raise SystemExit(f'{exc}\nCheck ollama list and the Ollama server at 127.0.0.1:11434 in Ubuntu.') from exc
    folder=ROOT/'drafts'
    folder.mkdir(exist_ok=True)
    stem=f'{args.task:02d}-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    draft=folder/(stem+'.md')
    draft.write_text(text,encoding='utf8')
    (folder/(stem+'.json')).write_text(json.dumps(dict(metrics,task=args.task),indent=2),encoding='utf8')
    print('Draft saved to',draft.relative_to(ROOT))
    print(json.dumps(metrics,indent=2))
    if metrics['reason']=='length':
        print('Length limit reached. Check for incomplete code before using the answer.')
    print('Review the draft manually. No generated code was executed or installed.')


if __name__=='__main__':
    main()
