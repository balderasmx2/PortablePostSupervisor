import tempfile,unittest,zipfile,io,subprocess,json
from pathlib import Path
from unittest.mock import patch
import supervisor as ps
import vendor

class TestVendor(unittest.TestCase):
    def test_scope_and_decisions(self):
        with tempfile.TemporaryDirectory() as t,patch.object(ps,'RUN',Path(t)/'runs'):
            for i in range(4):
                filters='color=black:s=160x90:r=24:d='+('0.25' if i==3 else '0.5')
                if i==1:filters+=",drawbox=x=20:y=20:w=20:h=20:color=red:t=fill:enable='between(n,3,5)'"
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',filters,'-c:v','libx264',Path(t)/f'{i}.mp4'],check=True)
            k=ps.new(t)
            def act(*args,editor=False):return ps.act(k,['vendor',*args],'Editor' if editor else 'CLI')
            with self.assertRaises(ValueError):act('inspect','V01','V04')
            a=act('inspect','V01','V02')
            self.assertEqual(a['ranges'],[[3,5]])
            key=a['id']
            with self.assertRaises(ValueError):act('decision',key,'Creative')
            with self.assertRaises(ValueError):act('decision',key,'Request final',editor=True)
            act('advise',key,'Check F3–5')
            act('note',key,'3','5','Color','High','Check red','[[10,20],[100,70]]',editor=True)
            with self.assertRaises(ValueError):act('decision',key,'Creative',editor=True)
            b=act('inspect','V01','V02','50','100','300','500')
            self.assertEqual(b['ranges'],[])
            self.assertEqual(len(b['notes']),1)
            with self.assertRaises(ValueError):act('decision',key,'Technical',editor=True)
            c=act('inspect','V01','V03')
            self.assertEqual(c['followups'][0]['current_pixels'],0)
            self.assertGreater(c['followups'][0]['prior_pixels'],0)
            key=b['id']
            act('resolve',key,b['notes'][0]['id'],editor=True)
            act('decision',key,'Creative',editor=True)
            out=act('decision',key,'Request final',editor=True)
            self.assertFalse(out['clearance'])
            with zipfile.ZipFile(io.BytesIO(vendor.export(ps.read(k)['vendor'][key],ps.case(k)/key))) as z:
                self.assertIsNone(z.testzip())
                self.assertIn('request-final.txt',z.namelist())
                self.assertIn(out['media'][1]['sha'],z.read('request-final.txt').decode())
            act('decision',key,'Changes requested',editor=True)
            self.assertNotIn('draft',ps.read(k)['vendor'][key])
            self.assertFalse(ps.read(k)['clearance'])
if __name__=='__main__':unittest.main()
