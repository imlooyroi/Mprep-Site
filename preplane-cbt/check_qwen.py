"""Grade the installed task 1 or an older, manually reviewed weak_topics.py."""
import copy
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

from buildkit import runtime

if runtime.load(1):
    def weak_topics(events,limit=3):
        return [tuple(row) for row in runtime.invoke(1,[events,limit])]
elif (Path(__file__).resolve().parent/'weak_topics.py').is_file():
    from weak_topics import weak_topics
else:
    sys.exit('Install the first feature with python3 qwen.py 1 --apply first.')


def group(start,subject,topic,answers):
    return [(start+i,subject,topic,a) for i,a in enumerate(answers)]


class WeakTopicChallenge(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(weak_topics([]),[])

    def test_repetition_is_not_coverage(self):
        self.assertEqual(weak_topics([(1,'English','Grammar',False)]*7),[])

    def test_none_is_a_miss(self):
        self.assertEqual(weak_topics(group(0,'Biology','Cells',[None,True,False])),[('Biology','Cells',1,3)])

    def test_last_attempt_wins(self):
        rows=group(1,'Maths','Indices',[False,True,False])+[(1,'Maths','Indices',True)]
        self.assertEqual(weak_topics(rows),[('Maths','Indices',2,3)])

    def test_moved_topic(self):
        rows=group(1,'X','old',[True]*3)+group(4,'X','new',[False]*2)+[(1,'X','new',True)]
        self.assertEqual(weak_topics(rows),[('X','new',1,3)])

    def test_distinct_subjects(self):
        rows=group(1,'B','Reading',[True]*3)+group(4,'A','Reading',[True]*3)
        self.assertEqual(weak_topics(rows),[('A','Reading',3,3),('B','Reading',3,3)])

    def test_exact_ratio_and_ties(self):
        rows=group(0,'E','A',[True,False,False])+group(3,'E','B',[True,True]+[False]*4)
        self.assertEqual(weak_topics(rows),[('E','B',2,6),('E','A',1,3)])

    def test_limit(self):
        rows=sum((group(4*i,'X',str(i),[True]*i+[False]*(4-i)) for i in range(5)),[])
        self.assertEqual(weak_topics(rows,0),[])
        self.assertEqual(weak_topics(rows,-1),[])
        self.assertEqual(weak_topics(rows,1),[('X','0',0,4)])
        self.assertEqual(len(weak_topics(rows)),3)

    def test_no_mutation(self):
        rows=group(2,'A','x',[False,True,False])[::-1]
        before=copy.deepcopy(rows)
        weak_topics(rows)
        self.assertEqual(rows,before)

    def test_tiny_rate_difference(self):
        rows=group(1,'A','a',[True]+[False]*100)+group(102,'B','b',[True]+[False]*101)
        self.assertEqual(weak_topics(rows,1),[('B','b',1,102)])

    def test_generated_fixture(self):
        rng=random.Random(98)
        events=[(rng.randrange(40),rng.choice('AB'),rng.choice('xy'),rng.choice([True,False,None])) for _ in range(120)]
        final=[e for i,e in enumerate(events) if not any(other[0]==e[0] for other in events[i+1:])]
        expected=[]
        for subject in 'AB':
            for topic in 'xy':
                sample=[x[3] for x in final if x[1:3]==(subject,topic)]
                if len(sample)>=3:
                    expected.append((subject,topic,sample.count(True),len(sample)))
        expected.sort(key=lambda x:(Fraction(x[2],x[3]),-x[3],x[0],x[1]))
        self.assertEqual(weak_topics(events,4),expected)


if __name__=='__main__':
    unittest.main(verbosity=2)
