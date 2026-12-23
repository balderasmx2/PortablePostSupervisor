import json,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
import supervisor as ps

class Resume(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d,patch.object(ps,'RUN',Path(d)):
            k='ps-0123456789'
            root=ps.case(k);root.mkdir()
            f=root/'fixture';f.write_bytes(b'test')
            original=dict(path=str(f),sha=ps.sha(f))
            x=dict(original,parent='V01',frames=144,checks=[],created_run='patch-example')
            ps.dump(root/'state.json',dict(id=k,demo=True,assets=dict(V01=original,V02=original,C01=x),docs={},events=[]))
            def call(*args):return ps.act(k,list(args),'Test')
            reason='Check F89 through F97 against the plate before turnover.'
            for args in [('C01',reason),('C01',),('C01','clear',reason),('C01','hold'),('C01','needs_review',reason,'bad')]:
                with self.assertRaisesRegex(ValueError,'review C01 needs_review'):call('review',*args)
            self.assertEqual(ps.pending_review(ps.read(k)),'C01')
            self.assertNotIn(reason,(root/'events.jsonl').read_text())
            plan=call('review-plan','C01')
            self.assertFalse(plan['recorded'])
            self.assertEqual([v.split()[-2:] for v in plan['missing_comparisons']],[['V01','C01'],['V02','C01']])
            self.assertTrue(call('review','C01','needs_review',reason)['recorded'])
            self.assertIsNone(ps.pending_review(ps.read(k)))
            self.assertTrue(call('review-plan','C01')['recorded'])
            with self.assertRaises(ValueError):call('review','C01','hold',reason)
