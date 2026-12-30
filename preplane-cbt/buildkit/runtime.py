"""Only verified, fixed-name feature files are used. Never import model code here."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from .contracts import ROOT, JS, MODULES, filename


class Rejected(ValueError):
    """The generated output did not satisfy the contract."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def path_for(n, root=ROOT):
    folder=root/'enhancements'
    if folder.is_symlink():
        raise Rejected('Refusing a symlinked enhancements folder.')
    return folder/filename(n)


def load(n,root=ROOT):
    path=path_for(n,root)
    if path.is_symlink():
        raise Rejected('Refusing a symlinked feature.')
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size>100000:
        raise Rejected('Unmanaged file. Your version was left alone.')
    data=path.read_bytes()
    header,_,body=data.partition(b'\n')
    try:
        info=json.loads(header.split(b' PrepLane ',1)[1])
        if (info['task']==n and info['sha256']==digest(body)
                and re.fullmatch('[a-f0-9]{64}|none',info['previous'])):
            return info,body.decode('utf8'),data
    except (ValueError,KeyError,IndexError,TypeError,UnicodeError):
        pass
    raise Rejected('Local edits or unrecognized file. Your version was left alone.')


def run(n,source,args=None,preflight=False):
    """No application credentials, network access, writable files or live DB in the worker."""
    filename(n)
    payload=json.dumps(dict(task=n,source=source,args=args,preflight=preflight),allow_nan=False).encode()
    if len(payload)>2_000_000:
        raise Rejected('Input too large for a feature call.')
    with tempfile.TemporaryDirectory() as tmp:
        try:
            result=subprocess.run([sys.executable,'-I','-S','-B',str(Path(__file__).with_name('worker.py'))],
                                  input=payload,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                  cwd=tmp,env={'LANG':'C.UTF-8'},timeout=8,check=False)
        except subprocess.TimeoutExpired as exc:
            raise Rejected('Timeout. Check loops and algorithm complexity.') from exc
    parsed=None
    try:
        if result.returncode or len(result.stdout)>550000:
            raise ValueError()
        parsed=json.loads(result.stdout)
        if not isinstance(parsed,dict) or parsed.get('ok') is not True or 'value' not in parsed:
            raise ValueError()
    except (UnicodeError,ValueError,RecursionError) as exc:
        message='Worker failed or exceeded its limits.'
        if isinstance(parsed,dict):
            message=str(parsed.get('error',message))
        raise Rejected(''.join(c if c.isprintable() else ' ' for c in message[:380])) from exc
    return parsed['value']


def invoke(n,args=None,root=ROOT):
    item=load(n,root)
    if item is None:
        raise Rejected(f'Task {n} is not installed.')
    return run(n,item[1],args)


def installed(root=ROOT):
    active=[]
    for n in range(1,len(MODULES)+1):
        try:
            if load(n,root):
                active.append(n)
        except (OSError,Rejected):
            continue
    return active


def atomic(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(f.name,path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def backup(root,key):
    folder=root/'.qwen'/'backups'
    if folder.is_symlink() or (root/'.qwen').is_symlink():
        raise Rejected('Refusing a symlinked backup folder.')
    return folder/key


def install(n,source,model,old,root=ROOT):
    # Call only after testing the exact text being installed.
    path=path_for(n,root)
    key='none'
    if old:
        key=digest(old[2])
        atomic(backup(root,key),old[2])
    body=source.encode('utf8')
    info=dict(task=n,model=model,sha256=digest(body),previous=key)
    prefix='//' if n in JS else '--' if n==18 else '#'
    data=(prefix+' PrepLane '+json.dumps(info)+'\n').encode()+body
    if load(n,root)!=old:
        raise Rejected('File changed while Qwen was working. Skipping it.')
    atomic(path,data)


def undo(n,root=ROOT):
    current=load(n,root)
    if not current:
        raise Rejected('Task is not installed.')
    path=path_for(n,root)
    key=current[0]['previous']
    if key=='none':
        atomic(backup(root,digest(current[2])),current[2])
        path.unlink()
    else:
        file=backup(root,key)
        if not file.exists() or file.is_symlink() or digest(file.read_bytes())!=key:
            raise Rejected('Previous version unavailable. No change made.')
        atomic(path,file.read_bytes())
