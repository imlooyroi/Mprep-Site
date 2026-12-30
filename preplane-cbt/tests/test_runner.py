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
