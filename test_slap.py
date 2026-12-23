import unittest,tempfile,subprocess,json,zipfile
from pathlib import Path
from unittest.mock import patch
import cv2 as cv,numpy as np
import grey_fixture,supervisor as ps

class Slap(unittest.TestCase):
    def test_offline(self):
        with tempfile.TemporaryDirectory() as t,patch.object(ps,'RUN',Path(t)/'runs'),patch.object(grey_fixture,'__file__',str(Path(t)/'grey_fixture.py')):
            folder=grey_fixture.fixture()
            q=folder/'05_Late.mp4'
            subprocess.run(['ffmpeg','-v','error','-i',folder/'04_Matte.mp4','-c','copy','-output_ts_offset','1',q],check=True)
            k=ps.new(folder)
            def run(cmd):return ps.act(k,cmd.split())
            run('conform plan T01')
            self.assertEqual(run('slap pass edit')['frames'],60)
            with self.assertRaisesRegex(ValueError,'Timing mismatch'):
                run('slap prep V01 V02 V03 V05 36')
            self.assertFalse(ps.read(k)['clearance'])
            self.assertNotIn('prep',ps.read(k)['slap'])
            self.assertEqual(run('slap prep V01 V02 V03 - 36')['mask'],'estimated')
            m=run('slap prep V01 V02 V03 V04 36')
            self.assertEqual(m['check_mask_frames'],[])
            d=ps.case(k)/ps.read(k)['slap']['prep']['run']
            cap=cv.VideoCapture(str(folder/'01_Performance.mp4'))
            with zipfile.ZipFile(d/'bundle.zip') as z:
                self.assertIsNone(z.testzip())
                def png(name):return cv.imdecode(np.frombuffer(z.read(name),np.uint8),-1)
                for i in range(72):
                    ok,original=cap.read()
                    rgba=png(f'actor/{i:05}.png')
                    self.assertTrue(ok and np.array_equal(original,rgba[:,:,:3]))
                    self.assertTrue(np.array_equal(255-rgba[:,:,3],png(f'inverse/{i:05}.png')))
                self.assertFalse(json.loads(z.read('manifest.json'))['clearance'])
            cap.release()
            for x in ps.read(k)['assets'].values():ps.verified(x)
if __name__=='__main__':unittest.main()
