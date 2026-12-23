import unittest,tempfile
from pathlib import Path
import cutting as c
class Editorial(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);c.fixture(p)
            a=c.aaf(p/'sample.aaf')['rows']
            self.assertEqual([r['offset'] for r in a],[0,20,24])
            self.assertEqual(a[1]['kind'],'Filler')
            b=c.ale(p/'sample.ale')['rows']
            self.assertIn('Duration mismatch',b[1]['flags'])
            self.assertIn('Repeated name',b[0]['flags'])
    def test_ramp(self):
        r=c.ramp(72,100,'0:100,24:25,72:100',8)
        self.assertEqual((r['distinct'],r['repeats'],r['skips'],r['pull']),(45,27,0,[92,153]))
        self.assertEqual(c.ramp(10,9,'0:-100,10:-100',0)['pull'],[0,10])
        self.assertEqual(c.ramp(10,0,'0:0,10:0',0)['repeats'],9)
        with self.assertRaises(ValueError):c.ramp(10,0,'0:-100,10:-100',0)
    def test_head_limit(self):
        r=c.ramp(10,2,'0:100,10:100',8)
        self.assertIn('Planned head 2f, tail 8f',c.findings(r)[0]['finding'])
    def test_combined(self):
        import supervisor as ps,zipfile
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);c.fixture(d)
            s=dict(exchange={k:dict(path=str(f),sha=c.sha(f),name=f.name) for k,f in [('X01',d/'sample.aaf'),('X02',d/'sample.ale')]})
            args='audit 72 100 0:100,24:25,72:100 8'.split()
            run=d/'one';run.mkdir()
            r=c.run(s,args,run,ps.verified)
            self.assertEqual([v['source'] for v in r['rows']],['X01','X02','X02','Ramp'])
            self.assertIn('[20,24)',r['rows'][0]['location'])
            self.assertIn('22 declared vs 24',r['rows'][2]['finding'])
            self.assertIn('27 adjacent holds',r['rows'][3]['finding'])
            self.assertIn('Between SourceClip [0,20) and SourceClip [24,36)',r['rows'][0]['finding'])
            self.assertIn('Tape R02',r['rows'][2]['location'])
            self.assertIn('Repeated clip Name',r['rows'][1]['finding'])
            self.assertIn('Requested 8f handles per side',r['rows'][3]['finding'])
            with zipfile.ZipFile(run/'report.zip') as z:
                self.assertTrue({'X01.json','X02.json','ramp.json'}<=set(z.namelist()))
            (d/'sample.ale').write_text('bad')
            run=d/'two';run.mkdir()
            self.assertEqual(c.run(s,args,run,ps.verified)['unresolved'],['X02'])
    def test_source_categories(self):
        report=dict(mode='audit',sources={'X03':dict(name='log.ALE'),'X07':dict(name='edit.aaf')},
            rows=[dict(source=k) for k in ('X03','X07','Ramp','X04')])
        self.assertEqual([r['category'] for r in c.classify(report)],['ALE','AAF','Speed estimate','Unresolved'])
        self.assertNotIn('category',report['rows'][0])
