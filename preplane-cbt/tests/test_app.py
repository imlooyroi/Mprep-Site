"""Run from the project root with python3 -m unittest discover -s tests -v."""
import copy
import itertools
import json
import tempfile
import threading
import unittest
from collections import Counter
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path

import app
import engine

QUIZ=dict(title='Custom',subjects=['English'],count=5,minutes=1)
SAMPLE=dict(subject='English',topic='Review',stem='Which word names a colour?',
            choices=['Stone','Purple','Paper','Chair'],correct=1,explanation='Purple is a colour.')


def payload(a):
    return {k:copy.deepcopy(a[k]) for k in ['id','revision','answers','flags','position']}


class Practice(unittest.TestCase):
    def setUp(self):
        self.db=app.connect(':memory:')
        engine.init(self.db)
        self.addCleanup(self.db.close)
        self.t=10000
        self.cookie=''
        self.home=self.call('home')
        self.uid=self.db.execute('SELECT id FROM users').fetchone()[0]

    def call(self,name,**kwargs):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            result,token=app.route(self.db,name,kwargs,self.cookie,self.t)
        if token is not None:
            self.cookie=token
        return result

    def admin(self):
        with self.db:
            self.db.execute('UPDATE users SET admin=1 WHERE id=?',(self.uid,))

    def test_bank_shape_and_repeat_startup(self):
        engine.init(self.db)
        rows=list(engine.seed_rows())
        self.assertEqual(len(rows),356)
        self.assertEqual(len({q['stem'] for q in rows}),356)
        self.assertEqual(self.db.execute('SELECT count(*) FROM questions').fetchone()[0],356)
        for row in rows:
            engine.validate(row)
        self.assertEqual(sum(self.home['catalog']['English'].values()),60)

    def test_all_35_legal_combinations(self):
        for others in itertools.combinations(engine.SUBJECTS[1:],3):
            a=self.call('start',title='UTME mock',subjects=['English',*others],minutes=1)
            self.assertEqual(a['deadline'],self.t+7200)
            self.assertEqual(len({x['id'] for x in a['paper']}),180)
            self.assertEqual(Counter(x['subject'] for x in a['paper']),dict(English=60,**{x:40 for x in others}))
            self.assertFalse(any('correct' in q or 'explanation' in q for q in a['paper']))
            k=payload(a)
            k['answers']=[0,1,2,3]*45
            r=self.call('finish',**k)
            self.assertEqual(sum(x['total'] for x in r['breakdown'].values()),180)
            self.assertEqual(r['score'],sum(q['correct']==ans for q,ans in zip(r['paper'],k['answers'])))

    def test_reject_invalid_mock_and_short_pool(self):
        for body in [dict(title='UTME mock',subjects=['English']*4),
                     dict(title='UTME mock',subjects=engine.SUBJECTS[1:5]),
                     dict(QUIZ,count=self.home['catalog']['English']['Reading']+1,topic='Reading'),dict(QUIZ,minutes=-1),
                     dict(QUIZ,count=4,subjects=['Biology'],topic='Unknown')]:
            with self.assertRaises(engine.Problem):self.call('start',**body)
        self.assertFalse(self.call('home')['active'])

    def test_one_active_and_library_hidden(self):
        a=self.call('start',**QUIZ)
        for action in ['start','library']:
            with self.assertRaises(engine.Problem) as exc:self.call(action,**QUIZ)
            self.assertEqual(exc.exception.status,409)
        self.assertEqual(self.call('home')['active']['id'],a['id'])

    def test_exact_deadline_freezes_last_save(self):
        a=self.call('start',**QUIZ)
        p=payload(a)
        p.update(position=3,flags=[2,4],answers=[1,2,None,3,None])
        self.t+=59
        p['revision']=self.call('save',**p)['revision']
        self.t+=1
        p['answers']=[3]*5
        result=self.call('finish',**p)
        self.assertEqual(result['ended'],a['deadline'])
        self.assertEqual(result['answers'],[1,2,None,3,None])
        self.assertEqual(result['reason'],'Time up')
        self.assertEqual(result['flags'],[2,4])
        self.assertEqual(self.call('save',**p),result)
        self.assertEqual(len(self.call('home')['history']),1)

    def test_expire_while_away(self):
        self.call('start',**QUIZ)
        self.t+=7200
        home=self.call('home')
        self.assertIsNone(home['active'])
        self.assertEqual(home['history'][0]['score'],0)
        self.assertEqual(home['history'][0]['ended'],10060)

    def test_untimed_resume_and_stale_writer(self):
        a=self.call('start',**dict(QUIZ,minutes=0))
        self.t+=3600*24
        p=payload(a)
        p.update(position=3,flags=[3])
        p['answers'][0]=0
        self.assertEqual(self.call('save',**p)['revision'],1)
        with self.assertRaises(engine.Problem) as exc:self.call('save',**payload(a))
        self.assertEqual(exc.exception.status,409)
        out=self.call('attempt',id=a['id'])
        self.assertEqual(out['paper'],a['paper'])
        self.assertEqual(out['position'],3)
        self.assertEqual(out['flags'],[3])
        self.assertEqual(out['answers'][0],0)

    def test_bad_inputs_do_not_change_revision(self):
        a=self.call('start',**QUIZ)
        for field,value in [('position',-1),('flags',[1,1]),('flags',[5]),('answers',[True]*5),('answers',[]),('answers',[4]*5)]:
            with self.assertRaises(engine.Problem):self.call('save',**dict(payload(a),**{field:value}))
        self.assertEqual(self.call('attempt',id=a['id'])['revision'],0)

    def test_correct_key_tracks_choices_and_score_is_authoritative(self):
        a=self.call('start',**QUIZ)
        p=payload(a)
        for i,q in enumerate(a['paper']):
            r=self.db.execute('SELECT choices,correct FROM questions WHERE id=?',(q['id'],)).fetchone()
            right=json.loads(r['choices'])[r['correct']]
            p['answers'][i]=q['choices'].index(right)
        p['answers'][1]=(p['answers'][1]+1)%4
        p['answers'][3]=None
        result=self.call('finish',**p,score=5)
        self.assertEqual(result['score'],3)
        self.assertEqual(result['breakdown']['English'],dict(total=5,right=3,skipped=1))
        self.assertEqual(self.call('finish',**payload(a)),result)
        retry=self.call('start',**{'title':'Retry mistakes','from':a['id']})
        self.assertEqual([q['id'] for q in retry['paper']],[a['paper'][i]['id'] for i in (1,3)])
        self.assertIsNone(retry['deadline'])

    def test_ownership_and_session_rotation(self):
        guest=self.cookie
        a=self.call('start',**QUIZ)
        login=dict(username='reader1',password='example-TEST-234')
        self.call('register',**login)
        self.assertNotEqual(guest,self.cookie)
        self.assertEqual(self.call('home')['active']['id'],a['id'])
        self.call('logout')
        self.call('home')
        for action in ['attempt','save','finish']:
            with self.assertRaises(engine.Problem) as exc:self.call(action,**payload(a))
            self.assertEqual(exc.exception.status,404)
        with self.assertRaises(engine.Problem):self.call('login',**dict(login,password='incorrect-pass'))
        self.call('login',**login)
        self.assertEqual(self.call('attempt',id=a['id'])['paper'],a['paper'])

    def test_bookmarks_filter_and_search(self):
        row=self.call('library',page=0,search='unwilling')['items']
        self.assertEqual(row,[])  # The library indexes stems and topics, never choices.
        q=self.call('library',page=0,search='RELUCTANT')['items'][0]
        for _ in range(2):self.call('bookmark',value=True,qid=q['id'])
        self.assertEqual(self.call('home')['saved'],[q['id']])
        a=self.call('start',**dict(QUIZ,count=1,saved=True))
        self.assertEqual(a['paper'][0]['id'],q['id'])
        self.call('bookmark',value=False,qid=q['id'])
        self.assertFalse(self.call('home')['saved'])

    def test_admin_batch_atomicity(self):
        with self.assertRaises(engine.Problem) as exc:self.call('import',items=[SAMPLE])
        self.assertEqual(exc.exception.status,403)
        self.admin()
        for row in [SAMPLE,dict(SAMPLE,correct=True),dict(SAMPLE,choices=['A','B','C','a'])]:
            with self.assertRaises(engine.Problem):self.call('import',items=[SAMPLE,row])
            self.assertEqual(self.call('manage',page=0,topic='Review')['count'],0)
        self.assertEqual(self.call('import',items=[SAMPLE])['added'],1)

    def test_retirement_does_not_change_paper(self):
        self.admin()
        self.call('import',items=[SAMPLE])
        a=self.call('start',**dict(QUIZ,count=1,topic='Review'))
        q=a['paper'][0]
        self.call('toggle',qid=q['id'],active=False)
        result=self.call('finish',**dict(payload(a),answers=[q['choices'].index('Purple')]))
        self.assertEqual(result['score'],1)
        self.assertEqual(result['paper'][0]['explanation'],SAMPLE['explanation'])
        self.assertEqual(self.call('library',page=0,topic='Review')['count'],0)
        self.call('toggle',qid=q['id'],active=True)
        self.assertEqual(self.call('library',page=0,topic='Review')['count'],1)


class Wire(unittest.TestCase):
    def test_http_roundtrip(self):
        class Quiet(app.Handler):
            def log_message(self,*args):pass
        with tempfile.TemporaryDirectory() as tmp, app.ThreadingHTTPServer(('127.0.0.1',0),Quiet) as srv:
            srv.path=Path(tmp)/'test.sqlite'
            with closing(app.connect(srv.path)) as db:engine.init(db)
            thread=threading.Thread(target=srv.serve_forever,daemon=True)
            thread.start()
            try:
                headers={'X-Prep':'1','Content-Type':'application/json'}
                def call(path,data=None,status=200,extra=None):
                    conn=HTTPConnection('127.0.0.1',srv.server_port,timeout=4)
                    conn.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),
                                 {**headers,**(extra or {})})
                    r=conn.getresponse()
                    content=r.read()
                    self.assertEqual(r.status,status)
                    if r.getheader('Set-Cookie'):
                        self.assertIn('HttpOnly',r.getheader('Set-Cookie'))
                        headers['Cookie']=r.getheader('Set-Cookie').split(';')[0]
                    conn.close()
                    return json.loads(content) if data is not None else content
                for asset in app.ASSETS:self.assertTrue(call(asset))
                call('/data/practice.sqlite3',status=404)
                call('/api/home',{},403,{'Origin':'https://example.org'})
                call('/api/home',{},403,{'X-Prep':'0'})
                call('/api/home',{})
                paper=call('/api/start',dict(title='UTME mock',subjects=engine.SUBJECTS[:4]))
                self.assertEqual(180,len(paper['paper']))
                p=payload(paper)
                p['answers'][0]=2
                p['revision']=call('/api/save',p)['revision']
                self.assertEqual(2,call('/api/attempt',dict(id=paper['id']))['answers'][0])
                result=call('/api/finish',p)
                self.assertIsNotNone(result['ended'])
                self.assertIn('explanation',result['paper'][0])
                self.assertEqual(call('/api/home',{})['history'][0]['total'],180)
            finally:
                srv.shutdown()
                thread.join()


if __name__=='__main__':
    unittest.main()
