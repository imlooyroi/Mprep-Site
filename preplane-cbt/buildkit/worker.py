"""Run one source module in a resource-limited, syscall-filtered child process."""
import ast
import builtins
import importlib
import json
from pathlib import Path
import re
import sys

# Started with -I -S. Only the trusted harness directory is added.
sys.path.insert(0,str(Path(__file__).resolve().parent))
import checks
from contracts import JS, MODULES
from isolate import JavaScript, restrict

MODULE_ALLOWLIST = ('collections','collections.abc','itertools','functools','fractions',
                    'statistics','csv','io','datetime','copy','math','re','typing',
                    'operator','bisect','heapq','decimal','sqlite3','unittest','json',
                    'string','calendar','dataclasses')


def validate_source(source,n):
    if not source or len(source)>24000 or '\x00' in source:
        raise ValueError('Expected a complete function under 24,000 characters.')
    if n==18:
        if not re.match(r'(?is)^\s*(SELECT|WITH)\s',source):
            raise ValueError('Return one SQL SELECT or WITH query.')
        for key in (':class',':teacher',':school'):
            if key not in source:
                raise ValueError('Use parameter '+key)
        return source
    if n in JS:
        if not re.match(r'^\s*(?:async\s+)?function\s+'+MODULES[n-1]+r'\s*\(',source):
            raise ValueError('Start with function '+MODULES[n-1]+' or async function '+MODULES[n-1])
        return source
    tree=ast.parse(source,filename='<feature>')
    for node in tree.body:
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef)):
            continue
        if n==24 and isinstance(node,ast.ClassDef):
            continue
        if isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
            continue
        raise ValueError('Top level may contain imports and functions only. Remove sample calls and global code.')
    if not any(isinstance(t,ast.FunctionDef) and t.name==MODULES[n-1] for t in tree.body):
        raise ValueError('Missing def '+MODULES[n-1])
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            if any(item.name not in MODULE_ALLOWLIST for item in node.names):
                raise ValueError('Use only the requested standard-library imports.')
        if isinstance(node,ast.ImportFrom):
            if node.level or node.module not in MODULE_ALLOWLIST or any(x.name.startswith('_') or x.name=='*' for x in node.names):
                raise ValueError('Unsupported import. Name the symbols explicitly.')
        if isinstance(node,ast.Attribute) and node.attr.startswith('__'):
            raise ValueError('No special attribute access.')
        if isinstance(node,ast.Name) and node.id in ('eval','exec','compile','input','open','__import__','breakpoint','globals','locals','print'):
            raise ValueError('Remove executable examples and runtime I/O.')
    return compile(tree,'<feature>','exec')


def javascript(js, harness, source, n, args):
    name=MODULES[n-1]
    body=('"use strict";\n'+harness+'\nlet output;\nconst feature = (()=>{\n'+source+
          '\nreturn '+name+';})();\nexercise('+str(n)+',feature,'+json.dumps(args)+')'
          '.then(value=>{output=JSON.stringify({value})},err=>{output=JSON.stringify({error:String(err)})});')
    js.run(body)
    response=js.run('String(output)')
    if response=='undefined':
        raise ValueError('The returned Promise never settled.')
    obj=json.loads(response)
    if 'error' in obj:
        raise ValueError(obj['error'][:300])
    return obj['value']


def execute(request):
    n=request['task']
    source=request['source']
    args=request.get('args')
    js=None
    if n in JS:
        harness=Path(__file__).with_name('browser_checks.js').read_text(encoding='utf8')
        js=JavaScript()
    else:
        for name in MODULE_ALLOWLIST:
            importlib.import_module(name)
        # These standard modules lazily load codecs on first use.
        importlib.import_module('_strptime')
        importlib.import_module('encodings.utf_8_sig')
        importlib.import_module('difflib')
    # Exercise lazy runtime setup before enabling the filter. Preflight also
    # evaluates a tiny expression under the same restrictions as a real check.
    restrict()
    if request.get('preflight'):
        if js and js.run('1+2')!='3':
            raise RuntimeError('JavaScriptCore check failed.')
        return True
    code=validate_source(source,n)
    if js:
        return javascript(js,harness,source,n,args)
    namespace={'__name__':'cbt_feature'}
    if n==18:
        fn=code
    else:
        def allowed_import(name,*a,**kw):
            if name not in MODULE_ALLOWLIST:
                raise ImportError('Unsupported module '+name)
            return builtins.__import__(name,*a,**kw)
        namespace['__builtins__']={**vars(builtins),'__import__':allowed_import}
        exec(code,namespace)
        fn=namespace[MODULES[n-1]]
    if args is not None:
        if n not in checks.SAMPLE or not isinstance(args,list):
            raise ValueError('This task uses a fixed simulation.')
        return checks.call(n,fn,args)
    return checks.check(n,fn,namespace)


if __name__=='__main__':
    try:
        value=execute(json.load(sys.stdin))
        message=json.dumps({'ok':True,'value':value},allow_nan=False)
        if len(message)>524288:
            raise ValueError('Output is too large.')
    except BaseException as err:
        message=json.dumps({'ok':False,'error':type(err).__name__+': '+str(err)[:360]})
    sys.stdout.write(message)
