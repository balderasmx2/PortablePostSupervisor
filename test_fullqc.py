import tempfile, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
import fullqc,supervisor as ps

class FullVideoTest(unittest.TestCase):
    def test_full_scan_offline(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(ps,'RUN',Path(tmp)/'runs'),patch('local_ai.ask',side_effect=ValueError('Test vision unavailable')):
            p=Path(tmp)/'source.mp4'
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=size=320x180:rate=24:duration=2','-f','lavfi','-i','sine=duration=2','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',str(p)],check=True)
            progress=[]
            k=fullqc.scan(p,progress.append)
            self.assertEqual(len(progress),6)
            p.rename(p.with_suffix('.offline'))
            brief=ps.act(k,['fullqc','brief'])
            self.assertEqual(brief['snapshot']['frames'],48)
            self.assertEqual(brief['groups']['ai']['hallucination'],'failed')
            args=['fullqc','review','needs_review','V01 fixture. Vision failed. Review original picture manually.']
            with self.assertRaises(ValueError):ps.act(k,args)
            result=ps.act(k,['fullqc','inspect','picture','audio','graphics','ai'])
            self.assertEqual(result['checks']['sync']['status'],'unavailable')
            answer=ps.act(k,args)
            self.assertFalse(answer['clearance'])
            self.assertFalse(answer['unread'])
            with self.assertRaises(ValueError):ps.act(k,args)
            with self.assertRaises(ValueError):ps.act(k,['patch','V01','motion'])
