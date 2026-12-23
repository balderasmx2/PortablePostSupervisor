import unittest,tempfile,subprocess,json,zipfile
from pathlib import Path
from unittest.mock import patch
import supervisor as ps

class Standard(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as t,patch.object(ps,'RUN',Path(t)/'runs'):
            for name,size,fps in [('a','320x180','24'),('b','240x180','30'),('c','320x180','24')]:
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'testsrc2=s={size}:r={fps}','-f','lavfi','-i','sine=sample_rate=48000','-t','1','-c:v','libx264','-c:a','aac',Path(t)/('SPOT_V01_v001.mp4' if name=='c' else name+'.mp4')],check=True)
            k=ps.new(t)
            def act(a):return ps.act(k,('standard '+a).split())
            with self.assertRaises(ValueError):act('scan ../bad v001 V01 native keep')
            scan=act('scan SPOT v001 V01 native keep')
            self.assertFalse(scan['can_build'])
            with self.assertRaises(ValueError):act('build '+scan['run_id'])
            result=act('scan SPOT v001 320x180 24 convert')
            self.assertTrue(result['can_build'])
            with self.assertRaises(ValueError):act('build '+scan['run_id'])
            built=act('build '+result['run_id'])
            self.assertFalse(built['clearance'])
            with zipfile.ZipFile(ps.case(k)/built['run_id']/'Standard.zip') as z:
                self.assertIsNone(z.testzip())
                for f in json.loads(z.read('relink.json')):
                    o=f['output'];r=f['source']
                    self.assertEqual((o['width'],o['height'],o['rate'],o['frames'],o['audio']),(320,180,'24',24,[1]))
                    if r['rate']=='24':self.assertEqual(o['sha'],r['sha'])
                    else:self.assertEqual(r['flags'],['SIZE','FPS','NAME'])
            frac=act("scan SPOT v002 320x180 24000/1001 convert")
            self.assertTrue(all(f["output"]["rate"]=="24000/1001" for f in act("build "+frac["run_id"])["files"]))
            for x in ps.read(k)['assets'].values():ps.verified(x)
if __name__=='__main__':unittest.main()
