"""Exam domain. The server owns clocks, immutable papers and grading."""
import csv
import json
import random
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RNG = random.SystemRandom()
SUBJECTS = ['English', 'Mathematics', 'Biology', 'Chemistry', 'Physics',
            'Economics', 'Government', 'Literature']
TITLES = ['Quick drill', 'UTME mock', 'WAEC practice', 'NECO practice', 'Post-UTME', 'Custom']
FIELDS = 'subject topic stem choices correct explanation'.split()


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require(ok, message, status=400):
    if not ok:
        raise Problem(message, status)


def number(x, low, high):
    return type(x) is int and low <= x <= high


def validate(q):
    require(isinstance(q, dict) and set(q) == set(FIELDS), 'Expected the six question fields.')
    require(q['subject'] in SUBJECTS, 'Unknown subject.')
    for k, size in [('topic', 64), ('stem', 1500), ('explanation', 1800)]:
        require(isinstance(q[k], str) and 0 < len(q[k].strip()) <= size, 'Check '+k+' length.')
    c = q['choices']
    require(isinstance(c, list) and len(c) == 4 and all(isinstance(v,str) and 0 < len(v.strip()) <= 320 for v in c),
            'Provide four nonempty choices.')
    require(len({v.strip().casefold() for v in c}) == 4, 'Choices must differ.')
    require(number(q['correct'], 0, 3), 'Correct must be an integer from 0 to 3.')
    return (q['subject'], q['topic'].strip(), q['stem'].strip(),
            json.dumps([v.strip() for v in c], ensure_ascii=False), q['correct'], q['explanation'].strip())


def insert_questions(db, items, seed=False):
    rows = []
    for i, q in enumerate(items, 1):
        try:
            rows.append(validate(q))
        except Problem as exc:
            raise Problem(f'Row {i}: {exc}') from exc
    verb = 'INSERT OR IGNORE' if seed else 'INSERT'
    try:
        db.executemany(verb+' INTO questions(subject,topic,stem,choices,correct,explanation) VALUES(?,?,?,?,?,?)', rows)
    except sqlite3.IntegrityError as exc:
        raise Problem('Duplicate question. The entire batch was rolled back.') from exc


def seed_rows():
    from bank.calculations import quantitative
    from bank import concepts
    yield from concepts()
    for path in sorted((ROOT/'bank').glob('*.psv')):
        with path.open(encoding='utf8') as f:
            for row in csv.reader(f, delimiter='|', quoting=csv.QUOTE_NONE):
                if not row or row[0].startswith('#'):
                    continue
                topic, stem, right, a, b, c, why = row
                yield dict(subject=path.stem, topic=topic, stem=stem,
                           choices=[right,a,b,c], correct=0, explanation=why)
    yield from quantitative()


def init(db):
    db.executescript((ROOT/'schema.sql').read_text())
    with db:
        insert_questions(db, seed_rows(), True)


def public_question(row, reveal=False):
    q = dict(row)
    q['choices'] = json.loads(q['choices'])
    q.pop('active', None)
    if not reveal:
        q.pop('correct')
        q.pop('explanation')
    return q


def randomized(row):
    q = public_question(row, True)
    indexes = RNG.sample(range(4), 4)
    q['choices'] = [q['choices'][i] for i in indexes]
    q['correct'] = indexes.index(q['correct'])
    return q


def start(db, uid, body, now):
    require(not db.execute('SELECT 1 FROM attempts WHERE uid=? AND ended IS NULL',(uid,)).fetchone(),
            'Resume or submit your current paper first.',409)
    title = body.get('title')
    minutes = body.get('minutes', 0)
    require(number(minutes,0,180), 'Choose 0 to 180 minutes.')
    if title == 'Retry mistakes':
        source = get_attempt(db, uid, body.get('from'))
        require(source['ended'] is not None, 'Submit before retrying.')
        old = [q['id'] for q,a in zip(json.loads(source['paper']),json.loads(source['answers'])) if q['correct']!=a]
        rows = [db.execute('SELECT * FROM questions WHERE id=? AND active=1',(k,)).fetchone() for k in old]
        rows = [r for r in rows if r]
        require(rows, 'No active mistakes to practise.')
        minutes = 0
    else:
        require(title in TITLES, 'Choose a practice mode.')
        subjects, count = body.get('subjects'), body.get('count')
        require(isinstance(subjects,list) and 1<=len(subjects)<=4 and all(x in SUBJECTS for x in subjects)
                and len(subjects)==len(set(subjects)), 'Choose one to four different subjects.')
        topic = body.get('topic','')
        require(isinstance(topic,str) and (not topic or len(subjects)==1), 'Choose one subject to filter by topic.')
        if title == 'UTME mock':
            require(len(subjects)==4 and subjects[0]=='English','Select English and three other subjects.')
            minutes = 120
        else:
            require(number(count,1,60) and count*len(subjects)<=180, 'Choose up to 60 per subject and 180 in total.')
        rows = []
        for sub in subjects:
            size = (60 if sub=='English' else 40) if title=='UTME mock' else count
            sql, params = 'SELECT * FROM questions WHERE active=1 AND subject=?', [sub]
            if topic:
                sql += ' AND topic=?'
                params.append(topic)
            if body.get('saved') is True:
                sql += ' AND id IN (SELECT qid FROM saved WHERE uid=?)'
                params.append(uid)
            pool = db.execute(sql,params).fetchall()
            require(len(pool)>=size, f'Only {len(pool)} {sub} questions match. Reduce the count or change filters.')
            rows.extend(RNG.sample(pool,size))
    paper = [randomized(row) for row in rows]
    cur = db.execute('INSERT INTO attempts(uid,title,started,deadline,paper,answers,total) VALUES(?,?,?,?,?,?,?)',
                     (uid,title,now,now+minutes*60 if minutes else None,json.dumps(paper),json.dumps([None]*len(paper)),len(paper)))
    return get_attempt(db,uid,cur.lastrowid)


def get_attempt(db,uid,aid):
    require(number(aid,1,2**63-1),'Invalid attempt.')
    r = db.execute('SELECT * FROM attempts WHERE uid=? AND id=?',(uid,aid)).fetchone()
    require(r is not None,'Attempt not found.',404)
    return r


def finish(db, row, now, reason):
    if row['ended'] is not None:
        return row
    parts, score = {}, 0
    for q,answer in zip(json.loads(row['paper']),json.loads(row['answers'])):
        stats = parts.setdefault(q['subject'],dict(total=0,right=0,skipped=0))
        stats['total'] += 1
        stats['skipped'] += int(answer is None)
        stats['right'] += int(answer==q['correct'])
        score += int(answer==q['correct'])
    db.execute('UPDATE attempts SET ended=?,reason=?,score=?,breakdown=? WHERE id=? AND ended IS NULL',
               (now,reason,score,json.dumps(parts),row['id']))
    return get_attempt(db,row['uid'],row['id'])


def expire(db, uid, now):
    row = db.execute('SELECT * FROM attempts WHERE uid=? AND ended IS NULL AND deadline<=?',(uid,now)).fetchone()
    if row:
        finish(db,row,row['deadline'],'Time up')


def revise(db,uid,body,now,submit=False):
    row = get_attempt(db,uid,body.get('id'))
    if row['ended'] is not None:
        return row
    require(body.get('revision')==row['revision'] and type(body.get('revision')) is int,
            'Another tab saved a change. Reload the paper to continue.',409)
    n = row['total']
    a,f,p = body.get('answers'),body.get('flags'),body.get('position')
    require(isinstance(a,list) and len(a)==n and all(v is None or number(v,0,3) for v in a),'Invalid answer sheet.')
    require(isinstance(f,list) and all(number(v,0,n-1) for v in f) and len(set(f))==len(f),'Invalid flags.')
    require(number(p,0,n-1),'Invalid position.')
    db.execute('UPDATE attempts SET answers=?,flags=?,position=?,revision=revision+1 WHERE id=?',
               (json.dumps(a), json.dumps(f),p,row['id']))
    updated = get_attempt(db,uid,row['id'])
    return finish(db,updated,now,'Submitted') if submit else updated


def view(row):
    result = dict(row)
    result.pop('uid')
    for k in ('flags','answers','paper','breakdown'):
        if result[k] is not None:
            result[k] = json.loads(result[k])
    if result['ended'] is None:
        for q in result['paper']:
            q.pop('correct')
            q.pop('explanation')
    return result
