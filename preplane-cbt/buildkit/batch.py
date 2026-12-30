"""One request at a time. Failed tasks leave the installed version untouched."""
import contextlib
import datetime
import json
import re
import secrets

from . import runtime as rt
from .contracts import JS, ROOT, MODULES, SYSTEM, filename, instruction


@contextlib.contextmanager
def exclusive(root):
    try:
        import fcntl
    except ImportError:
        raise SystemExit('Automatic writing requires Ubuntu or WSL2.')
    directory=root/'.qwen'
    if directory.is_symlink():
        raise SystemExit('Use a regular .qwen directory.')
    directory.mkdir(exist_ok=True)
    with (directory/'lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Another PrepLane build is already running.')
        yield


def extract(n,text):
    """Accept plain source or one language-appropriate fenced block."""
    if not isinstance(text,str) or not text.strip() or len(text)>40000:
        raise rt.Rejected('Empty or oversized response.')
    lang=('js','javascript','mjs') if n in JS else ('sql','sqlite') if n==18 else ('py','python','python3')
    blocks=re.findall(r'```([^\n]*)\n(.*?)```',text,re.S)
    if blocks:
        candidates=[code for tag,code in blocks if tag.strip().lower() in (*lang,'')]
        pattern=r'\b'+MODULES[n-1]+r'\s*\('
        text=next((code for code in candidates if n==18 or re.search(pattern,code)), '')
    elif '```' in text:
        raise rt.Rejected('Incomplete code block. Return only complete source.')
    if n in JS:
        text=re.sub(r'^\s*export\s+(?:default\s+)?','',text)
        text=re.sub(r'^(?:\s*//[^\n]*\n)+','',text)
    elif n!=18:
        # Small models occasionally append a demo even when asked for only a module.
        text=re.split(r'''(?m)^if __name__\s*==\s*['"]__main__['"]\s*:''',text,1)[0]
    if not text.strip():
        raise rt.Rejected('Could not find a source block for '+filename(n))
    return text.strip()+'\n'


def validate_environment(numbers):
    if any(n not in JS for n in numbers):
        rt.run(1,'',preflight=True)
    if any(n in JS for n in numbers):
        rt.run(19,'',preflight=True)


def build(bank,numbers,model,ask,context=2048,attempts=3,replace=False,root=ROOT):
    if len(bank)!=len(MODULES):
        raise rt.Rejected('Assignment list and contracts disagree.')
    results={}
    with exclusive(root):
        validate_environment(numbers)
        log=root/'.qwen'/'run.jsonl'
        if log.is_symlink():
            raise rt.Rejected('Refusing a symlinked log file.')
        for n in numbers:
            label=f'[{n:02d}/{len(bank)}] enhancements/{filename(n)}'
            print(label,flush=True)
            try:
                old=rt.load(n,root)
                if old and not replace:
                    try:
                        rt.run(n,old[1])
                        results[n]='kept'
                        print('  Already installed and passing.',flush=True)
                        continue
                    except rt.Rejected:
                        print('  Rechecking failed. Generating a replacement.',flush=True)
            except rt.Rejected as exc:
                print('  Protected:',exc,flush=True)
                results[n]='protected'
                continue
            error=prior=''
            for i in range(1,attempts+1):
                print(f'  {model} · attempt {i}/{attempts}',flush=True)
                prompt=instruction(n,bank[n-1],error,prior)
                metrics={}
                seed=secrets.randbelow(2**31)
                try:
                    text,metrics=ask(prompt,model,context,system=SYSTEM,seed=seed)
                    prior=text
                    if metrics.get('reason')=='length':
                        raise rt.Rejected('Truncated. Make the code shorter and omit examples.')
                    source=extract(n,text)
                    rt.run(n,source)
                    rt.install(n,source,model,old,root)
                except (ValueError,KeyError) as exc:
                    error=str(exc)[:400]
                    results[n]='failed'
                    print('  Failed:',error,flush=True)
                else:
                    error=''
                    results[n]='installed'
                    print('  Passed and installed.',flush=True)
                record=dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            task=n,attempt=i,model=model,seed=seed,status=results[n],error=error,metrics=metrics)
                with log.open('a',encoding='utf8') as handle:
                    handle.write(json.dumps(record)+'\n')
                if results[n]=='installed':
                    break
            if results[n]=='failed':
                print('  No change. Continuing to the next task.',flush=True)
    return results


def inspect(root=ROOT,verify=False):
    good=[]
    for n in range(1,len(MODULES)+1):
        try:
            item=rt.load(n,root)
            status='pending'
            if item:
                if verify:
                    rt.run(n,item[1])
                status=('passed' if verify else 'installed')+' · '+item[0]['model']
                good.append(n)
        except (rt.Rejected,OSError) as exc:
            status=str(exc)
        print(f'{n:02d}  {filename(n):25s} {status}',flush=True)
    print(f'{len(good)}/{len(MODULES)} '+('passing' if verify else 'installed'))
    return len(good)==len(MODULES)


def report(results):
    failed=[str(n) for n,state in results.items() if state in ('protected','failed')]
    print(f"{len(results)-len(failed)}/{len(results)} passing. "
          f"{sum(s=='installed' for s in results.values())} files written.")
    if failed:
        print('Needs attention: '+', '.join(failed)+'. Re-run --all to retry pending tasks.')
    return not failed
