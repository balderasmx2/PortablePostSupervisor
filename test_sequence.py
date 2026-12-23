import json,unittest,tempfile,zipfile
from pathlib import Path
import colorlab as c,color_sequence as seq,color_fixture
from supervisor import verified

class SequenceTest(unittest.TestCase):
    def test_ambiguous(self):
        gray=c.np.tile(c.np.arange(20,dtype='uint8'),(100,5))
        with self.assertRaises(ValueError):seq.locate(gray,gray[:20,:20],0,0)
    def test_recover(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'hero').mkdir()
            exr=root/'hero'/'match.exr'
            exr.write_bytes(b'fixture')
            grade=dict(run='hero',exr_sha=c.sha(exr),review='Keep this review',sequence_request='48 track stable')
            event=dict(run='previous',phase='error',operation='color',inputs='sequence hero 48 track stable'.split(),event='[Errno 18]')
            s=dict(grade=grade,assets={},events=[event])
            def retry():return c.run(s,['recover','previous'],root/'new',verified,False)
            with patch.object(seq,'render',return_value=dict(clearance=False)) as render:
                for bad in ('sequence old 48 track stable','sequence hero 12 track stable'):
                    event['inputs']=bad.split()
                    with self.assertRaises(ValueError):retry()
                event['inputs']='sequence hero 48 track stable'.split()
                self.assertEqual(retry()['recovered_from'],'previous')
                with self.assertRaises(ValueError):retry()
                render.assert_called_once()
                self.assertEqual(grade['review'],'Keep this review')
    def test_follow(self):
        fixture=color_fixture.moving()
        s=dict(id='ps-0000000000',assets={f'V{i:02}':dict(path=str(p),sha=c.sha(p)) for i,p in enumerate(sorted(fixture.glob('*.mkv')),1)})
        with tempfile.TemporaryDirectory() as d:
            def run(i,args):
                path=Path(d)/str(i);path.mkdir()
                return c.run(s,args,path,verified,i==0)
            run(0,'start V01 V02 srgb srgb 0 60 146 144 90 48 track stable'.split())
            g=run(1,['try','0',json.dumps([dict(target='inside',control='exposure',value=.7,reason='fixture')])])
            self.assertIn('sequence 1 48 track stable',c.brief(s)['sequence_command'])
            with self.assertRaises(ValueError):run(2,'sequence 1 48 fixed grade'.split())
            r=run(3,'sequence 1 48 track stable'.split())
            with zipfile.ZipFile(Path(d)/'3/sequence.zip') as z:
                self.assertIsNone(z.testzip())
                rows=json.loads(z.read('recipe.json'))['frames']
                self.assertEqual([x['rect'] for x in rows],[[60+7*i,146,144,90] for i in range(48)])
                self.assertEqual([x['frame'] for x in rows if abs(x['trim_ev'])>.05],[9,18,27,36])
            self.assertLess(r['after']['rms_ev'],.01)
            self.assertFalse(r['clearance'])
            print(r)
            with self.assertRaises(ValueError):run(4,'sequence 1 48 track stable'.split())
            run(5,['review','1','Review F0–47 and confirm tracking on the original.'])
