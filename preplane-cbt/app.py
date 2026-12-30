"""PrepLane, a single-machine practice app. Run python3 app.py."""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import engine as exam
from engine import ROOT, Problem, require, number
from buildkit import integration, runtime

DEFAULT_DB = ROOT / 'data' / 'practice.sqlite3'
ASSETS = {'/':'index.html','/app.js':'app.js','/style.css':'style.css','/art.svg':'art.svg','/test.js':'test.js','/features.js':'features.js'}
MIME = {'js':'text/javascript','html':'text/html','css':'text/css','svg':'image/svg+xml'}


def connect(path):
    db = sqlite3.connect(path,timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db


def secret(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1,dklen=32)
    return salt+'$'+digest.hex()


def session(db,uid,old,now):
    token = secrets.token_urlsafe(32)
    db.execute('DELETE FROM sessions WHERE expires<=? OR token=?',(now,old))
    db.execute('INSERT INTO sessions VALUES(?,?,?)',(token,uid,now+2592000))
    return token


def authenticate(db,action,b,user,token,now):
    if action=='logout':
        db.execute('DELETE FROM sessions WHERE token=?',(token,))
        return {},''
    name, pw = b.get('username'), b.get('password')
    require(isinstance(name,str) and re.fullmatch(r'[A-Za-z0-9_-]{3,28}',name),
            'Use 3–28 letters, digits, underscores or hyphens for the username.')
    require(isinstance(pw,str) and 10<=len(pw)<=128,'Use a password of 10–128 characters.')
    row = db.execute('SELECT * FROM users WHERE username=?',(name,)).fetchone()
    if action=='register':
        require(not row,'That username is taken.',409)
        require(user and user['username'] is None,'Sign out before registering.')
        uid=user['id']
        db.execute('UPDATE users SET username=?,password=? WHERE id=?',(name,secret(pw),uid))
    else:
        expected = row['password'] if row else '0'*32+'$'+'0'*64
        ok = hmac.compare_digest(expected,secret(pw,expected.split('$')[0]))
        require(row and ok,'Incorrect username or password.',401)
        uid=row['id']
    return {},session(db,uid,token,now)


def overview(db, user):
    uid = user['id']
    active = db.execute('SELECT id,title,started,deadline,total,answers FROM attempts WHERE uid=? AND ended IS NULL',(uid,)).fetchone()
    if active:
        active = dict(active)
        active['answered'] = sum(v is not None for v in json.loads(active.pop('answers')))
    history = [dict(r) for r in db.execute('SELECT id,title,started,ended,score,total,reason,breakdown FROM attempts WHERE uid=? AND ended IS NOT NULL ORDER BY ended DESC,id DESC',(uid,))]
    for r in history:
        r['breakdown'] = json.loads(r['breakdown'])
    catalog = {s:{} for s in exam.SUBJECTS}
    for sub,topic,n in db.execute('SELECT subject,topic,count(*) FROM questions WHERE active=1 GROUP BY subject,topic ORDER BY topic'):
        catalog[sub][topic]=n
    saved = [r[0] for r in db.execute('SELECT qid FROM saved JOIN questions ON id=qid WHERE uid=? AND active=1',(uid,))]
    return dict(user={k:user[k] for k in ('username','admin','goal')},active=active,history=history,
                catalog=catalog,saved=saved,features=runtime.installed())


def browse(db,uid,b,admin):
    if not admin:
        require(not db.execute('SELECT 1 FROM attempts WHERE uid=? AND ended IS NULL',(uid,)).fetchone(),
                'Finish your open paper before visiting the question library.',409)
    subject,topic,query,page = (b.get(k,'') for k in ['subject','topic','search','page'])
    require(all(isinstance(v,str) and len(v)<=180 for v in (subject,topic,query)) and number(page,0,100000),'Invalid search.')
    where = ['1' if admin else 'active=1']
    args = []
    for col,val in [('subject',subject),('topic',topic)]:
        if val:
            where.append(col+'=?')
            args.append(val)
    if query:
        where.append("instr(lower(stem || ' ' || topic),lower(?))>0")
        args.append(query)
    if b.get('saved'):
        where.append('id IN (SELECT qid FROM saved WHERE uid=?)')
        args.append(uid)
    tail = ' FROM questions WHERE '+' AND '.join(where)
    count = db.execute('SELECT count(*)'+tail,args).fetchone()[0]
    rows = db.execute('SELECT *'+tail+' ORDER BY id DESC LIMIT 12 OFFSET ?',args+[12*page])
    items = [dict(exam.randomized(r),active=r['active']) for r in rows]
    return dict(items=items,count=count)


def route(db,action,b,token,now):
    user = db.execute('SELECT u.* FROM users u JOIN sessions s ON s.uid=u.id WHERE s.token=? AND expires>?',(token,now)).fetchone()
    new_token=None
    if action in ('login','register','logout'):
        return authenticate(db,action,b,user,token,now)
    if action=='home' and not user:
        uid = db.execute('INSERT INTO users DEFAULT VALUES').lastrowid
        new_token=session(db,uid,token,now)
        user=db.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
    require(user,'Your session ended. Refresh the page.',401)
    uid=user['id']
    exam.expire(db,uid,now)
    if action=='home':
        return overview(db,user),new_token
    if action=='tools':
        return dict(items=integration.catalogue()),None
    if action in ('tool','coach','csv-preview'):
        if action=='csv-preview':
            require(user['admin'],'Administrator access required.',403)
        history=integration.recent(db,uid) if action=='coach' else []
        # End the read before invoking an isolated worker so exam writes are not blocked.
        db.commit()
        if action=='coach':
            return dict(plan=integration.coach(history,b.get('minutes',10))),None
        if action=='csv-preview':
            return dict(items=integration.parse_csv(b.get('text'))),None
        return dict(result=integration.tool(b.get('task'),b.get('args'))),None
    if action=='goal':
        require(number(b.get('goal'),1,100),'Choose a target from 1 to 100.')
        db.execute('UPDATE users SET goal=? WHERE id=?',(b['goal'],uid))
    elif action=='start':
        return exam.view(exam.start(db,uid,b,now)),None
    elif action=='attempt':
        return exam.view(exam.get_attempt(db,uid,b.get('id'))),None
    elif action in ('save','finish'):
        row=exam.revise(db,uid,b,now,action=='finish')
        if row['ended'] is None:
            return dict(revision=row['revision'],ended=None),None
        return exam.view(row),None
    elif action=='bookmark':
        qid=b.get('qid')
        require(number(qid,1,2**63-1) and type(b.get('value')) is bool, 'Invalid bookmark.')
        require(db.execute('SELECT 1 FROM questions WHERE id=? AND active=1',(qid,)).fetchone(), 'This question has been retired.',404)
        if b['value']:
            db.execute('INSERT OR IGNORE INTO saved VALUES(?,?)',(uid,qid))
        else:
            db.execute('DELETE FROM saved WHERE uid=? AND qid=?',(uid,qid))
    elif action=='library':
        return browse(db,uid,b,False),None
    elif action in ('manage','import','toggle'):
        require(user['admin'],'Administrator access required.',403)
        if action=='manage':
            return browse(db,uid,b,True),None
        if action=='import':
            rows=b.get('items')
            require(isinstance(rows,list) and 1<=len(rows)<=100,'Send 1–100 questions per batch.')
            exam.insert_questions(db,rows)
            return dict(added=len(rows)),None
        require(number(b.get('qid'),1,2**63-1) and type(b.get('active')) is bool,'Invalid change.')
        cur=db.execute('UPDATE questions SET active=? WHERE id=?',(int(b['active']),b['qid']))
        require(cur.rowcount==1,'Question not found.',404)
    else:
        raise Problem('Unknown action.',404)
    return {},None


class Handler(BaseHTTPRequestHandler):
    server_version = 'PrepLane'
    def send(self,status,data,kind='application/json',token=None):
        if isinstance(data,dict):
            data=json.dumps(data,ensure_ascii=False).encode('utf8')
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'; form-action 'self'")
        if token is not None:
            self.send_header('Set-Cookie',f'prep={token}; Max-Age={2592000 if token else 0}; Path=/; HttpOnly; SameSite=Strict')
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        host=self.headers.get('Host','')
        return host in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}') and self.headers.get('Origin','http://'+host)=='http://'+host

    def do_GET(self):
        name=ASSETS.get(urlsplit(self.path).path)
        if not self.allowed() or not name:
            return self.send(404,{'error':'Not found'})
        self.send(200,(ROOT/'web'/name).read_bytes(),MIME[name.split('.')[-1]])

    def do_POST(self):
        try:
            require(self.allowed() and self.headers.get('X-Prep')=='1','Open the local app to continue.',403)
            require(self.path.startswith('/api/') and self.headers.get_content_type()=='application/json','Expected JSON.')
            size=int(self.headers.get('Content-Length',0))
            require(0<size<=1_000_000,'Request too large or empty.',413)
            body=json.loads(self.rfile.read(size))
            require(isinstance(body,dict),'Invalid request.')
            cookie=SimpleCookie(self.headers.get('Cookie',''))
            token=cookie['prep'].value if 'prep' in cookie else ''
            with closing(connect(self.server.path)) as db, db:
                db.execute('BEGIN IMMEDIATE')
                now=int(time.time())
                response,new_token=route(db,self.path[5:],body,token,now)
            self.send(200,dict(response,now=now),token=new_token)
        except Problem as exc:
            self.send(exc.status,{'error':str(exc)})
        except (ValueError,RecursionError,UnicodeError,OverflowError):
            self.send(400,{'error':'Invalid request format.'})
        except sqlite3.Error:
            self.send(503,{'error':'Database unavailable. Retry after a moment.'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',default=8000,type=int)
    p.add_argument('--admin',metavar='USERNAME',help='promote an existing local account and exit')
    p.add_argument('--revoke',metavar='USERNAME',help='remove admin access and exit')
    args=p.parse_args()
    path=Path(os.environ.get('PREPLANE_DB',DEFAULT_DB))
    path.parent.mkdir(exist_ok=True,parents=True)
    with closing(connect(path)) as db:
        exam.init(db)
        if args.admin or args.revoke:
            name=args.admin or args.revoke
            with db:
                if not db.execute('UPDATE users SET admin=? WHERE username=?',(int(bool(args.admin)),name)).rowcount:
                    p.error('Register that username in PrepLane first.')
            print('Updated access for',name)
            return
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as http:
        http.path=path
        print(f'PrepLane is ready at http://127.0.0.1:{http.server_port}  (Ctrl+C to stop)',flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=='__main__':
    main()
