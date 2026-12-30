import json
import unittest
from unittest.mock import patch
import qwen


class LocalRunner(unittest.TestCase):
    def test_short_numbered_assignments(self):
        tasks=qwen.tasks()
        self.assertEqual(len(tasks),24)
        for i,t in enumerate(tasks,1):
            self.assertTrue(t.startswith(f'{i:02d}. '))
            self.assertLess(len(t),1600)

    @patch('qwen.http.client.HTTPConnection')
    def test_only_chosen_task_and_speed(self,connection):
        fake=connection.return_value
        r=fake.getresponse.return_value
        r.status=200
        r.read.return_value=json.dumps({'message':{'content':'draft text'},'eval_duration':2_000_000_000,
                                        'eval_count':24,'done_reason':'stop'}).encode()
        text,metrics=qwen.ask(qwen.tasks()[0],qwen.MODEL,2048)
        connection.assert_called_once_with('127.0.0.1',11434,timeout=900)
        args=fake.request.call_args.args
        self.assertEqual(args[:2],('POST','/api/chat'))
        data=json.loads(args[2])
        self.assertEqual(data['messages'][1]['content'],qwen.tasks()[0].strip())
        self.assertEqual(len(data['messages']),2)
        self.assertEqual(data['options']['num_ctx'],2048)
        self.assertEqual(data['model'],'qwen3.5:2b-q4_K_M')
        self.assertIs(data['think'],False)
        self.assertEqual(text,'draft text')
        self.assertEqual(metrics['tokens_per_second'],12)
        fake.close.assert_called_once()

    @patch('qwen.http.client.HTTPConnection')
    def test_unavailable_model(self,connection):
        r=connection.return_value.getresponse.return_value
        r.status=404
        r.read.return_value=b'{"error":"model unavailable"}'
        with self.assertRaisesRegex(ValueError,'model unavailable'):
            qwen.ask('x',qwen.MODEL,2048)

    def test_installed_quantized_model_takes_priority(self):
        names=['qwen2.5-coder:3b', 'qwen3.5:2b-q4_K_M']
        self.assertEqual(qwen.select_model(names),'qwen3.5:2b-q4_K_M')
        self.assertEqual(qwen.select_model(names,'QWEN3.5:2B-Q4_K_M'),names[1])
        self.assertEqual(qwen.select_model(names,'qwen2.5-coder:3b'),names[0])
        self.assertEqual(qwen.select_model(['qwen2.5-coder:1.5b']),'qwen2.5-coder:1.5b')

    def test_selection_never_silently_replaces_explicit_model(self):
        with self.assertRaisesRegex(ValueError,'unavailable locally'):
            qwen.select_model([qwen.MODEL],'qwen2.5-coder:3b')
        with self.assertRaisesRegex(ValueError,'No local models'):
            qwen.select_model([])
        with self.assertRaisesRegex(ValueError,'--model'):
            qwen.select_model(['qwen3:0.6b','qwen3:4b'])

    @patch('qwen.http.client.HTTPConnection')
    def test_tags_ignore_hosted_models(self,connection):
        r=connection.return_value.getresponse.return_value
        r.status=200
        r.read.return_value=json.dumps({'models':[
            {'name':'qwen3.5:2b-q4_K_M'}, {'name':'qwen3:cloud'},
            {'name':'qwen3:4b-cloud'}, {'name':'another','remote_host':'example.org'}
        ]}).encode()
        self.assertEqual(qwen.installed_models(),['qwen3.5:2b-q4_K_M'])
        connection.return_value.request.assert_called_once_with('GET','/api/tags')

    @patch('qwen.http.client.HTTPConnection')
    def test_legacy_model_omits_think_option(self,connection):
        r=connection.return_value.getresponse.return_value
        r.status=200
        r.read.return_value=b'{"message":{"content":"ok"}}'
        qwen.ask('x','qwen2.5-coder:3b',2048)
        self.assertNotIn('think',json.loads(connection.return_value.request.call_args.args[2]))
