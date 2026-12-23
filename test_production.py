import tempfile,unittest,zipfile,json,wave
from pathlib import Path
from unittest.mock import patch
import production as prod, supervisor as ps

class ProductionTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        p=patch.object(ps,'RUN',self.root/'runs')
        p.start()
        self.addCleanup(p.stop)
    def plan(self):
        return prod.plan([self.root],ps.RUN)
    def create(self):
        rows=self.plan()
        return prod.create(rows,[r['role'] for r in rows])
    def test_audio_case(self):
        path=self.root/'Mix.wav'
        with wave.open(str(path),'wb') as f:
            f.setparams((1,2,48000,0,'NONE','unused'))
            f.writeframes(bytes(96000))
        k=self.create()
        self.assertEqual(ps.act(k,['production','brief'])['files']['P001']['role'],'mix')
        data=ps.act(k,['production','inspect','P001'])['items']['P001']
        self.assertEqual(data['duration_s'],1)
        self.assertIn('meter_unavailable',data)
        args=['production','advise','P001 silence needs a human playback check before use.']
        self.assertFalse(ps.act(k,args)['clearance'])
        with self.assertRaises(ValueError):ps.act(k,args)
        self.assertNotIn(str(self.root),json.dumps(ps.public(ps.read(k))))
    def test_skip_and_gaps(self):
        for name in ['1001.exr','1003.exr','unknown.bin']:(self.root/name).write_bytes(b'placeholder')
        k=self.create()
        self.assertEqual(len(ps.read(k)['production']),1)
        self.assertEqual(ps.act(k,['production','inspect','P001'])['items']['P001']['missing_ranges'],[[1002,1002]])
        (self.root/'1003.exr').write_bytes(b'changed')
        self.assertEqual(ps.act(k,['production','inspect','P001'])['items']['P001']['status'],'failed')
    def test_ambiguous(self):
        for name in ['a.mov','b.mov']:(self.root/name).touch()
        with self.assertRaises(ValueError):self.create()
        with self.assertRaises(ValueError):prod.create(self.plan(),['master','script'])
    def test_text(self):
        p=self.root/'Script.docx'
        with zipfile.ZipFile(p,'w') as z:z.writestr('word/document.xml','<doc xmlns="urn:test"><p><r><t>Dialogue</t></r></p></doc>')
        self.assertEqual(prod.extract(p),'Dialogue')
        k=self.create()
        self.assertEqual(ps.verified(ps.read(k)['docs']['script']).read_text(),'Dialogue')
        p.write_text('changed')
        self.assertEqual(ps.act(k,['production','inspect','P001'])['items']['P001']['status'],'failed')
    def test_sheets(self):
        p=self.root/'a.xlsx'
        with zipfile.ZipFile(p,'w') as z:
            z.writestr('xl/worksheets/sheet1.xml','<sheet xmlns="urn:test"><row><c t="s"><v>0</v></c><c><v>9</v></c></row></sheet>')
            z.writestr('xl/sharedStrings.xml','<sst><si><t>Reel</t></si></sst>')
        self.assertEqual(prod.extract(p),'Reel\t9')
    def test_independent_clips_recorded_without_mount(self):
        import subprocess
        clip=self.root/'Final.mp4'
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=size=128x72:duration=1:rate=24',str(clip)],check=True)
        rows=self.plan()
        k=prod.create(rows,['video'],'inventory')
        clip.rename(self.root/'offline.mp4')
        with patch.object(ps,'verified',side_effect=AssertionError('Unexpected source access')):
            data=ps.act(k,['production','inspect','P001'])['items']['P001']
            self.assertTrue(data['recorded'])
            self.assertEqual(data['duration_s'],1)
            self.assertEqual(ps.read(k)['assets'],{})
            r=ps.act(k,['production','advise','P001 inventory from the saved measurements. No picture QC.'])
            self.assertFalse(r['clearance'])
            self.assertIn('snapshot',r)
    def test_goal_constraints(self):
        (self.root/'one.mp4').touch()
        rows=self.plan()
        for goal,role in [('audio','video'),('delivery','video'),('compare','master'),('inventory','master')]:
            with self.assertRaises(ValueError):prod.create(rows,[role],goal)
