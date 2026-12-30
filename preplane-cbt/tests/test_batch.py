"""Exercise build ordering and activation without requiring an Ollama download."""
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
import io
import sys
import unittest

import qwen
from buildkit import batch, integration, runtime as rt
from buildkit.contracts import filename, MODULES

CLOCK = '''def decide(start, duration, now, closed_at, last_saved, incoming):
    if start < 0 or now < start:
        raise ValueError("Bad time")
    if closed_at is not None:
        return ("closed",closed_at,last_saved[:])
    if duration is not None and now >= start+duration:
        return ("expired",start+duration,last_saved[:])
    return ("accept",None,incoming[:])
'''


class Batch(unittest.TestCase):
    def setUp(self):
        directory=TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root=Path(directory.name)
        self.bank=qwen.tasks()

    def build(self,numbers,ask,**kwargs):
        with redirect_stdout(io.StringIO()):
            return batch.build(self.bank,numbers,qwen.MODEL,ask,root=self.root,**kwargs)

    def test_known_paths_and_extract(self):
        self.assertEqual(len(set(map(filename,range(1,25)))),24)
        self.assertEqual(filename(18),'class_report.sql')
        self.assertEqual(filename(21),'installPack.js')
        self.assertEqual(batch.extract(10,'Here it is\n```python\n'+CLOCK+'```\n'),CLOCK)
        self.assertEqual(batch.extract(10,CLOCK+'if __name__ == "__main__":\n    print(5)'),CLOCK)
        with self.assertRaises(rt.Rejected):
            batch.extract(3,'```python\ntruncated')
        with self.assertRaises(ValueError):
            filename(0)

    @patch('buildkit.batch.rt.run')
    def test_all_in_order_with_failure_resume_and_no_drafts(self,worker):
        # The worker is mocked only for orchestrator tests. Real isolated checks follow.
        calls=[]
        def answer(prompt,model,context,**kwargs):
            n=int(prompt[:2])
            calls.append(n)
            self.assertEqual(model,'qwen3.5:2b-q4_K_M')
            self.assertIn(filename(n),prompt)
            if n==3:
                return 'truncated',dict(reason='length')
            return 'module '+str(n),{}
        seq=list(range(1,25))
        results=self.build(seq,answer,attempts=2)
        self.assertEqual(calls,[1,2,3,3]+seq[3:])
        self.assertEqual(results[3],'failed')
        self.assertEqual(results[24],'installed')
        self.assertFalse((self.root/'drafts').exists())
        self.assertIsNone(rt.load(3,self.root))
        self.assertEqual(len(rt.installed(self.root)),23)
        ask=Mock(return_value=('replacement',{}))
        self.assertEqual(self.build(seq,ask)[3],'installed')
        self.assertEqual(ask.call_count,1)
        self.assertEqual(len(rt.installed(self.root)),len(MODULES))

    @patch('buildkit.batch.rt.run')
    def test_protect_unowned_and_modified_files(self,worker):
        path=rt.path_for(1,self.root)
        path.parent.mkdir()
        path.write_text('user work')
        ask=Mock()
        self.assertEqual(self.build([1],ask)[1],'protected')
        self.assertEqual(path.read_text(),'user work')
        rt.install(2,CLOCK,'test',None,self.root)
        second=rt.path_for(2,self.root)
        second.write_text(second.read_text()+'# manual edit\n')
        self.assertEqual(self.build([2],ask,replace=True)[2],'protected')
        with self.assertRaises(rt.Rejected):rt.undo(2,self.root)
        ask.assert_not_called()

    def test_previous_version_and_concurrent_edit(self):
        rt.install(10,CLOCK,'test',None,self.root)
        original=rt.load(10,self.root)
        rt.install(10,CLOCK+'# other\n','test',original,self.root)
        with self.assertRaises(rt.Rejected):
            rt.install(10,CLOCK,'test',original,self.root)
        rt.undo(10,self.root)
        self.assertEqual(rt.load(10,self.root),original)
        rt.undo(10,self.root)
        self.assertIsNone(rt.load(10,self.root))

    @unittest.skipUnless(sys.platform=='linux','Linux worker')
    def test_retry_diagnostics_and_real_worker(self):
        calls=[]
        def answer(prompt,model,context,**kwargs):
            calls.append(prompt)
            if len(calls)==1:return 'def decide(*a): return None',{}
            return CLOCK,{}
        self.assertEqual(self.build([10],answer)[10],'installed')
        self.assertIn('Previous failure',calls[1])
        self.assertEqual(rt.invoke(10,[10,2,12,None,[2],[1]],self.root),['expired',12,[2]])
        original=rt.load(10,self.root)
        res=self.build([10],Mock(return_value=('def decide(): pass',{})),replace=True,attempts=1)
        self.assertEqual(res[10],'failed')
        self.assertEqual(rt.load(10,self.root),original)

    @unittest.skipUnless(sys.platform=='linux','Linux worker')
    def test_no_import_side_effects_and_sql_write(self):
        for source in ('import os\ndef weak_topics(x): return []','print(4)','no source at all!'):
            with self.assertRaises(rt.Rejected):rt.run(1,source)
        with self.assertRaises(rt.Rejected):rt.run(18,'DELETE FROM scores')

    @patch('buildkit.integration.runtime.installed',return_value=[1,2,3])
    @patch('buildkit.integration.runtime.invoke')
    def test_study_plan_receives_only_history_and_respects_budget(self,invoke,active):
        history=[dict(paper=[dict(id=i,subject='English',topic='Grammar',correct=0)
                             for i in range(4)],answers=[1]*4,id=1,ended=20)]
        invoke.side_effect=[[],[['English','Grammar',0,4]],[1]]
        self.assertEqual(integration.coach(history,3)[0]['count'],3)
        self.assertEqual(invoke.call_args_list[-1].args,(3,[[[1,180,100]],180]))
        invoke.side_effect=[[],[['English','Grammar',0,4]],[1,1]]
        with self.assertRaises(integration.Problem):integration.coach(history,3)

    @patch('buildkit.integration.runtime.invoke')
    def test_revalidate_csv_output(self,invoke):
        invoke.return_value=[{'subject':'Invalid'}]
        with self.assertRaises(integration.Problem):integration.parse_csv('a row')
        with self.assertRaises(integration.Problem):integration.tool(25,[])
