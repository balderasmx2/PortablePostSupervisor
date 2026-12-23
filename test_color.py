import json, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import colorlab as c
from supervisor import verified
import color_fixture

class ColorTest(unittest.TestCase):
    def test_guard(self):
        a=np.full((8,8,3),.7,np.float32)
        change=dict(target='inside',control='exposure',value=1,reason='test')
        self.assertIn('range',c.trial(a,a*2,[change])[1])
        for bad in [dict(value=2),dict(value=float('nan')),dict(target='outside')]:
            with self.assertRaises(ValueError):c.trial(a,a,[change|bad])
        with self.assertRaises(ValueError):c.trial(a,a,[change]*4)
        with self.assertRaises(ValueError):c.write(None,a,a,a*2,np.zeros(a.shape[:2],bool))
    def test_agent_trial(self):
        rgb=np.full((8,8,3),.18,np.float32)
        change=dict(target='inside',control='exposure',value=.89)
        proposal,why=c.trial(rgb,rgb*2,[change])
        self.assertFalse(why)
        np.testing.assert_allclose(proposal,rgb*2**.89)
        for target in ('selected','region','rect','current','outside'):
            with self.assertRaisesRegex(ValueError,'inside'):
                c.adjust(rgb,[dict(change,target=target)])
        for bad in [dict(reason=42),dict(reason=''),dict(value='0.89'),dict(mask=True)]:
            with self.assertRaises(ValueError):c.adjust(rgb,[change|bad])
    def test_match(self):
        folder=color_fixture.make()
        s=dict(assets={f'V{i:02}':dict(path=str(p),sha=c.sha(p)) for i,p in enumerate(sorted(folder.glob('*.mkv')),1)})
        with TemporaryDirectory() as d:
            def run(i,args):
                path=Path(d)/str(i); path.mkdir()
                return c.run(s,args,path,verified,i==0)
            g=run(0,'start V01 V02 srgb srgb 0 0 0 960 200'.split())
            def change(v):return json.dumps([dict(target='inside',control='exposure',value=v,reason='match')])
            b=run(1,['try','0',change(-.4)])
            self.assertEqual(b['run'],'0')
            a=run(2,['try','0',change(.35)])
            self.assertLess(a['score'],g['score'])
            self.assertEqual(a['protected'],326400)
            self.assertFalse(a['clearance'])
            with self.assertRaises(ValueError):run(3,['try','0',change(.1)])
            run(4,['review','2','Needs visual review of the sky.'])
            with self.assertRaises(ValueError):run(5,['try','2',change(.1)])
