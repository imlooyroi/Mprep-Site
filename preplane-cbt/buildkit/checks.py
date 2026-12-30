"""Behaviour checks for generated features. All database cases run in memory."""
import copy
import itertools
import sqlite3
import unittest
import io

# The first input also powers the interactive tools in the app.
SAMPLE = {
    1: [[(1,'English','Grammar',True),(2,'English','Grammar',None),(3,'English','Grammar',False)]],
    2: [[dict(id=1,ended=90,paper=[dict(id=7,subject='English',topic='Reading',correct=0)],answers=[0])]],
    3: [[(1,6,12),(2,5,9),(3,5,9)],10],
    4: [None,dict(id='r1',day='2028-02-28',grade='blank')],
    5: [[('A',[1,2]),('B',[3,4,5]),('C',[6,7,8,9,10])],5],
    6: [10,dict(easy=30,medium=50,hard=20),dict(easy=1,medium=8,hard=7)],
    7: [['A','B'],['A','C']],
    8: [dict(id=3,stem='Odd number?',choices=['3','4','6','8'],correct=0,explanation='Three is odd.'),[2,0,3,1]],
    9: [[0,None,1],[None,1,3],[0,2,3]],
    10: [100,60,160,None,[0],[1]],
    13: ['subject,topic,stem,A,B,C,D,correct,explanation\nEnglish,Words,"Small, tiny",big,minute,wide,far,B,Similar size'],
    14: [dict(stem='Q',topic='Math',explanation='Because',choices=list('ABCD'),correct=0),
         dict(stem='Q',topic='Math',explanation='Because',choices=list('BACD'),correct=1)],
    15: [dict(state='submitted',author_id=2,version=4),dict(id=7,role='reviewer'),'approve','Checked'],
    16: [[(list('DCBA'),0),(list('ADCB'),1),(list('ABCD'),None)]],
    17: [[3,2,1],[(3,1,1,3,0,5),(2,2,3,None,None,5)],9],
    19: [7,'ArrowDown',10,4],
    22: [[dict(id='p',order='A',seq=1,kind='paid',verified=True,amount_kobo=200,expected_kobo=200)]],
    23: [[(1,1,1,4),(1,2,2,4),(2,1,0,4),(2,2,2,4)],2],
}


def eq(actual, expected):
    if actual != expected:
        raise ValueError('Expected '+repr(expected)[:135]+', got '+repr(actual)[:125])


def rejects(fn, *args, error=ValueError):
    try:
        fn(*args)
    except error:
        return
    raise ValueError('Expected '+error.__name__+' for '+repr(args)[:125])


def call(n,fn,args):
    args=list(copy.deepcopy(args))
    if n==7:
        args[0]=set(args[0])
    if n in (1,3,5,16,17,23):
        i=1 if n==17 else 0
        args[i]=[tuple(x) for x in args[i]]
    before=copy.deepcopy(args)
    result=fn(*args)
    if args!=before:
        raise ValueError('Do not modify the input arguments.')
    return result


def check(n,fn,namespace):
    if n in (11,12,18):
        return database(n,fn)
    if n==24:
        return capstone(fn,namespace)
    sample=call(n,fn,SAMPLE[n])
    def trial(expected,*args):
        eq(call(n,fn,args),expected)
    def bad(*args):
        rejects(call,n,fn,args)
    if n==1:
        eq(sample,[('English','Grammar',1,3)])
        trial([],[])
        trial([('Biology','A',1,3)],[(1,'Biology','A',False),(2,'Biology','A',False),
                                      (3,'Biology','A',False),(2,'Biology','A',True)])
        trial([('B','C',0,5)],[(i,'A' if i<3 else 'B','C',False) for i in range(8)],1)
        trial([('C','Z',1,102)],[(i,'A' if i<101 else 'C','Z',i in (0,101)) for i in range(203)],1)
        events=SAMPLE[n][0]+[(i,'Biology','Cells',False) for i in range(4,9)]
        trial([('Biology','Cells',0,5)],events,1)
        trial([],events,0)
        trial([],events,-1)
        trial([],[(1,'X','A',True)]*10)
        trial([('Biology','Cells',0,5)],events+[(1,'Y','Moved',False)])
        trial([('A','C',1,3),('B','C',1,3)],[(k,'B' if k<3 else 'A','C',k%3==0) for k in range(6)])
    elif n==2:
        eq(sample,[(7,'English','Reading',True)])
        a=SAMPLE[n][0][0]
        trial([(7,'English','Reading',None),(7,'English','Reading',True),(7,'English','Reading',False)],
              [dict(a,id=2,answers=[2]),a,dict(a,ended=88,answers=[None]),dict(a,ended=None)])
        bad([dict(a,answers=[])])
        bad([dict(a,answers=[True])])
    elif n==3:
        eq(sample,[2,3])
        trial([],[],30)
        trial([],[(1,2,3)],0)
        trial([1],[(3,4,4),(2,3,4),(1,3,4)],5)
        trial([1,2],[(2,2,5),(1,3,2),(8,5,7)],5)
        trial(list(range(1,21)),[(k,9,1) for k in range(40,0,-1)],180)
    elif n==4:
        first=dict(streak=0,due='2028-02-29',processed=['r1'])
        eq(sample,first)
        event=dict(id='r2',day='2028-02-29',grade='correct')
        second=dict(streak=1,due='2028-03-02',processed=['r1','r2'])
        trial(second,first,event)
        trial(second,second,SAMPLE[n][1])
        bad(None,dict(event,grade='lucky'))
        bad(None,dict(event,day='2027-02-29'))
    elif n==5:
        eq(sample,[6,7,8,9,10])
        trial(None,[('A',[1,2]),('B',[3,4,5,6])],3)
        trial([9,4],[('A',[9]),('B',[4]),('C',[2])],2)
        trial([],[],0)
        bad([('A',[1]),('B',[1,2])],2)
    elif n==6:
        eq(sample,dict(easy=1,medium=6,hard=3))
        _,w,a=SAMPLE[n]
        trial(dict(easy=0,medium=0,hard=0),0,w,a)
        trial(dict(easy=1,medium=0,hard=0),1,dict(easy=50,medium=50,hard=0),a)
        bad(17,w,a)
    elif n==7:
        eq(sample,(1,6))
        trial((0,1),['A'],[])
        trial((0,1),['A'],['B'])
        trial((2,5),list('ABCDE'),['A','B'])
        bad(['A'],['A','A'])
        bad([],['A'])
    elif n==8:
        item=SAMPLE[n][0]
        for p in itertools.permutations(range(4)):
            trial((dict(id=3,stem=item['stem'],choices=[item['choices'][i] for i in p]),p.index(0)),item,list(p))
        bad(item,[False,1,2,3])
        bad(item,[1,1,2,3])
        bad(dict(item,correct=4),[0,1,2,3])
    elif n==9:
        eq(sample,([None,2,3],[1]))
        trial(([1,2],[]),[None,1],[1,1],[1,2])
        bad([0],[],[1])
        bad([True],[1],[1])
        bad([0],[4],[1])
    elif n==10:
        eq(sample,('expired',160,[0]))
        trial(('accept',None,[1]),100,60,159,None,[0],[1])
        trial(('closed',135,[0]),100,60,700,135,[0],[1])
        trial(('accept',None,[1]),100,None,999,None,[0],[1])
        bad(100,60,90,None,[],[])
    elif n==13:
        eq(sample,[dict(subject='English',topic='Words',stem='Small, tiny',choices=['big','minute','wide','far'],
                        correct=1,explanation='Similar size')])
        text=SAMPLE[n][0]
        trial(sample,'\ufeff'+text)
        bad(text.replace(',minute,',',BIG,'))
        bad(text+'\n'+text.split('\n')[1])
        bad(text.replace(',B,Similar',',E,Similar'))
    elif n==14:
        eq(sample,['reorder_only'])
        a,b=SAMPLE[n]
        trial(['reorder_only','answer_changed'],a,dict(b,correct=0))
        trial(['stem_changed','topic_changed','rationale_changed'],a,dict(a,stem='Z',topic='Y',explanation='X'))
        bad(a,dict(b,correct=9))
        bad(a,dict(b,choices=list('AABB')))
    elif n==15:
        a,b,act,r=SAMPLE[n]
        eq(sample,(dict(a,state='approved'),dict(actor_id=7,version=4,before='submitted',after='approved',action=act,reason=r)))
        bad(a,dict(b,id=2),act,r)
        bad(a,b,'return','')
        bad(dict(a,state='published'),b,act,r)
        eq(call(n,fn,[dict(a,state='approved'),dict(b,role='operator'),'publish',r])[0]['state'],'published')
    elif n==16:
        eq(sample,dict(A=0,B=0,C=0,D=2,blank=1))
        trial(dict(A=0,B=1,C=0,D=0,blank=0),[(list('ABCD'),1)])
        bad([(list('AABC'),0)])
        bad([(list('ABCD'),4)])
    elif n==17:
        eq(sample,[(3,'submitted',0,5),(2,'in_progress',None,None),(1,'absent',None,None)])
        trial([(1,'submitted',4,6)],[1],[(1,3,1,5,4,6),(1,2,1,5,1,6),(7,2,1,3,1,2),(1,4,3,10,6,6)],8)
    elif n==22:
        eq(sample,['A'])
        p=SAMPLE[n][0][0]
        refund=dict(p,id='r',seq=2,kind='refunded')
        trial([], [refund,p,p,dict(p,id='x',order='B',verified=False),dict(p,id='y',order='C',amount_kobo=201)])
        trial([], [dict(refund,seq=1),p])
        trial(['A','B'],[dict(p,order='B',id='z'),p,p])
    elif n==23:
        eq(sample,(2,37.5))
        trial(None,SAMPLE[n][0])
        trial((1,-50.0),[(5,2,1,4),(5,1,3,4),(9,1,2,4)],1)
    else:
        raise ValueError('No test for this module')
    return sample


def database(n,fn):
    db=sqlite3.connect(':memory:')
    try:
        if n==11:
            created=[]
            def create():
                created.append(1)
                return len(created)+31
            db.execute('BEGIN IMMEDIATE')
            eq(fn(db,1,'abc','a',create),32)
            eq(fn(db,1,'abc','a',create),32)
            rejects(fn,db,1,'abc','b',create)
            eq(fn(db,2,'abc','a',create),33)
            eq(len(created),2)
            eq(db.in_transaction,True)
            def fail():
                raise RuntimeError('start failed')
            rejects(fn,db,2,'x','c',fail,error=RuntimeError)
            eq(fn(db,2,'x','c',create),34)
            return dict(first=32,replayed=32,other_owner=33,after_failure=34)
        if n==12:
            db.execute('CREATE TABLE attempts(id PRIMARY KEY,uid,ended,score,total)')
            db.execute('INSERT INTO attempts VALUES(1,7,NULL,NULL,5)')
            rejects(fn,db,7,1,50,6)
            rejects(fn,db,7,1,50,True)
            rejects(fn,db,8,1,50,2,error=LookupError)
            rejects(fn,db,7,9,50,2,error=LookupError)
            eq(fn(db,7,1,50,3),(50,3))
            eq(fn(db,7,1,60,1),(50,3))
            eq(db.execute('SELECT ended,score FROM attempts').fetchone(),(50,3))
            eq(db.in_transaction,True)
            return dict(first=[50,3],replayed=[50,3])
        db.executescript("""
        CREATE TABLE members(school_id,user_id,role);
        CREATE TABLE classes(id,school_id,teacher_id);
        CREATE TABLE roster(class_id,student_id);
        CREATE TABLE scores(class_id,student_id,correct,total,ended);
        INSERT INTO members VALUES(1,9,'teacher'),(2,7,'teacher'),(1,6,'student');
        INSERT INTO classes VALUES(3,1,9),(4,2,7),(5,1,6);
        INSERT INTO roster VALUES(3,8),(3,10),(4,8),(5,11);
        INSERT INTO scores VALUES(3,8,1,2,5),(3,8,2,8,6),(3,8,5,5,NULL),(4,8,9,9,2);
        """)
        def report(school,teacher,group):
            return db.execute(fn,{'teacher':teacher,'school':school,'class':group}).fetchall()
        rows=report(1,9,3)
        eq(rows,[(8,0.3),(10,None)])
        eq(report(2,9,3),[])
        eq(report(1,7,3),[])
        eq(report(1,6,5),[])
        eq(report(2,7,4),[(8,1.0)])
        return rows
    finally:
        db.close()


def capstone(step,namespace):
    state=dict(owner=9,revision=0,answers=[None,0],key=[1,0],deadline=60,ended=None,score=None)
    read=dict(type='read',actor=9,now=60)
    rejects(step,copy.deepcopy(state),dict(read,actor=7),error=PermissionError)
    saves=[dict(type='save',actor=9,now=59,answers=[v,0],revision=0) for v in (1,2)]
    orders=0
    for order in itertools.permutations(saves+[dict(saves[0],type='finish')]):
        s=copy.deepcopy(state)
        for event in order:
            before=copy.deepcopy(s)
            try:
                out=step(s,copy.deepcopy(event))
            except ValueError:
                if s['revision']==0 or s['ended'] is not None:
                    raise
                continue
            eq(s,before)
            s=out
        s=step(s,dict(read))
        eq(s['ended'],59 if order[0]['type']=='finish' else 60)
        eq(s['answers'],order[0]['answers'])
        eq(s['score'],1+int(s['answers'][0]==1))
        eq(step(copy.deepcopy(s),dict(saves[1],type='finish',now=61)),s)
        rejects(step,copy.deepcopy(s),dict(read,actor=10),error=PermissionError)
        orders+=1
    suite=unittest.TestSuite()
    for cls in namespace.values():
        if isinstance(cls,type) and cls is not unittest.TestCase and issubclass(cls,unittest.TestCase):
            suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    if not suite.countTestCases():
        raise ValueError('Include a unittest.TestCase with at least one test_ method.')
    log=io.StringIO()
    result=unittest.TextTestRunner(stream=log).run(suite)
    if not result.wasSuccessful():
        raise ValueError(log.getvalue()[-400:])
    return dict(orders=orders,model_tests=result.testsRun)
