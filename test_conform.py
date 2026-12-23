import unittest,tempfile,subprocess as sp
from pathlib import Path
import conform as c
from fractions import Fraction as F
class CutTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name)
        self.x=dict(id='V01',name='Original File.mp4',rate='24',tc='01:00:00:00',reel='R123ABCD',frames=144)
        self.catalog={'V01':self.x}
        self.edl='001  R123ABCD V C 01:00:01:00 01:00:01:12 10:00:00:00 10:00:00:12\n* FROM CLIP NAME: R123ABCD_Proxy.mov\n'
    def edit(self,text,ext='edl'):
        f=self.d/('edit.'+ext);f.write_text(text)
        return c.plan(f,self.catalog)
    def test_edl(self):
        z=self.edit(self.edl)[0]
        self.assertEqual((z['source'],z['src_in'],z['src_out']),('V01',24,36))
    def test_block(self):
        for bad in [self.edl.replace('V C','V D'),self.edl.replace('_Proxy','_Missing'),self.edl.replace('01:00:01:12','01:00:07:12'),self.edl.replace('01:00:01:12','01:00:01:10'),self.edl+self.edl,'FCM: DROP FRAME\n'+self.edl]:
            with self.assertRaises(ValueError):self.edit(bad)
    def test_duplicate(self):
        self.catalog['V02']=dict(self.x,id='V02')
        with self.assertRaises(ValueError):self.edit(self.edl)
    def test_fractional(self):
        for rate in (F(24000,1001),F(30000,1001),F(24)):
            self.assertEqual(c.tc_frames(c.tc(155555,rate),rate),155555)
        with self.assertRaises(ValueError):c.tc_frames('01:02:03;04',F(30000,1001))
    def test_fcpxml(self):
        t='<fcpxml><resources><format id="r" frameDuration="1/24s"/><asset id="orig" start="3600s" src="file:///X/Original%20File.mp4"/></resources><sequence format="r"><spine><asset-clip ref="orig" offset="0s" start="3601s" duration="12/24s"/></spine></sequence></fcpxml>'
        self.assertEqual(self.edit(t,'fcpxml')[0]['src_in'],24)
        with self.assertRaises(ValueError):self.edit(t.replace('/></spine>','><timeMap/></asset-clip></spine>'),'fcpxml')
    def test_roundtrip(self):
        c.interchange(self.d,[dict(self.x,head=7,rec_in=1430,rec_out=1454,width=3840,height=2160)])
        self.assertEqual(c.plan(self.d/'Online.xml',self.catalog),c.plan(self.d/'Online.edl',self.catalog))
    def test_embedded_tc(self):
        p=self.d/'original.mov'
        sp.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=320x180:r=24000/1001:d=1','-timecode','02:00:00:10','-c:v','libx264',p],check=True)
        x=c.describe('V01',dict(name=p.name,sha=c.sha(p)),p)
        y=c.render(p,x,self.d/'out.mov',3,17,True,x['reel'])
        self.assertEqual((y['frames'],y['tc'],y['tc_origin']),(14,'02:00:00:13','embedded'))
if __name__=='__main__':unittest.main()
