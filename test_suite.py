"""Synthetic, local regression coverage. No private media or network."""
import unittest,tempfile,shutil
from pathlib import Path
import screens as sc, editorial as ed, local_ai, outputs
from unittest.mock import patch
import numpy as np,cv2 as cv,subprocess as sp
class Suite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.base=Path(cls.tmp.name);cls.p=cls.base/'qc.mkv'
        rng=np.random.default_rng(7)
        ground=cv.cvtColor(rng.integers(60,181,(180,320),np.uint8),cv.COLOR_GRAY2BGR)
        seq=[]
        for i in range(96):
            f=ground.copy()
            if 10<=i<=12:f[:]=0
            if i==20:f[:]=255
            if 25<=i<=35:f+=np.uint8(i%2*19)
            if 40<=i<=45:f=cv.GaussianBlur(f,(17,17),3)
            if i>=70:f[:,:,0]=0;f[:,:,2]=235
            f[6,7]=255
            seq.append(f)
        sp.run(['ffmpeg','-v','error','-f','rawvideo','-s','320x180','-r','24','-pix_fmt','bgr24','-i','-','-f','lavfi','-i','sine=frequency=60:duration=4:sample_rate=16000','-c:v','ffv1','-pix_fmt','yuv444p','-c:a','pcm_s16le',cls.p],input=np.stack(seq).tobytes(),check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_image_and_hum(self):
        r,mouth=sc.picture(self.p,{'mouth':[.4,.5,.2,.25]})
        for key in ('black','flash','flicker','focus','color','pixels'):
            self.assertGreater(r[key]['count'],0,key)
        self.assertEqual(r['black']['items'][0]['start'],10)
        self.assertIn(20,[x['start'] for x in r['flash']['items']])
        q=sc.audio(self.p,24,mouth)
        self.assertIn('60',q['sound']['filters'])
        self.assertEqual(q['sync']['status'],'review')
        self.assertEqual(sc.legal(self.p)['status'],'measured')
    def test_legal(self):
        f=self.base/'illegal.mkv'
        sp.run(['ffmpeg','-v','error','-f','lavfi','-i','nullsrc=s=160x90:d=1,geq=lum=250:cb=128:cr=128','-c:v','ffv1',f],check=True)
        self.assertGreater(sc.legal(f)['count'],0)
    def test_text(self):
        f=self.base/'title.mkv'
        im=np.full((360,640,3),255,np.uint8)
        cv.putText(im,'SUMMIT 249',(12,160),cv.FONT_HERSHEY_DUPLEX,2,(0,0,0),4)
        sp.run(['ffmpeg','-v','error','-f','rawvideo','-s','640x360','-r','1','-pix_fmt','bgr24','-i','-','-c:v','ffv1',f],input=im.tobytes(),check=True)
        logo=self.base/'logo.png';cv.imwrite(str(logo),im[95:180,10:240])
        data=ed.graphics(f,{'graphics':[{'text':'SUMMIT'},{'text':'250'}],'brand':{'required':['SUMMIT'],'region':[.5,.8,.3,.1],'rgb':[255]*3}},logo,1)
        self.assertEqual(data['graphics']['count'],1,data)
        self.assertEqual(data['brand']['count'],0)
        self.assertGreater(data['safe']['count'],0)
        note=ed.notes([{'note':'check price','test':'text','value':'249'}],data,[])
        self.assertEqual(note['items'][0]['outcome'],'candidate')
    def test_captions(self):
        q=ed.captions(Path('training/Summit_Master.srt'),24,6,[],'en')
        found=str(q['items'])
        self.assertIn('overlap',found);self.assertIn('mountaains',found)
    def test_price_boundary(self):
        self.assertFalse(ed.contains('Price 1249','249'))
        self.assertTrue(ed.contains('Price $249 today','$249'))
    def test_lag(self):
        sr=16000;fps=25
        weights=np.random.default_rng(38).uniform(.05,.7,100)
        track=np.repeat(np.roll(weights,3),sr//fps)*np.sin(2*np.pi*400*np.arange(4*sr)/sr)
        f=self.base/'offset.mov'
        sp.run(['ffmpeg','-v','error','-f','f32le','-ar','16000','-ac','1','-i','-','-f','lavfi','-i','color=s=160x90:r=25:d=4','-c:v','libx264','-c:a','pcm_s16le',f],input=track.astype('<f4').tobytes(),check=True)
        m=np.abs(np.diff(weights,prepend=0)).tolist()
        sync=sc.audio(f,fps,m)['sync']
        self.assertIn('+120 ms',sync['items'][0]['note'])
    def test_timeline(self):
        xml=self.base/'cut.xml';xml.write_text('<xmeml><clipitem><file><pathurl>file:///archive/B.mov</pathurl></file></clipitem></xmeml>')
        ot=self.base/'cut.otio';ot.write_text('{"OTIO_SCHEMA":"Clip.2","media_reference":{"target_url":"file:///X.mov"}}')
        r=ed.timeline([xml,ot,Path('training/edit.edl')],{'V01':{'name':'Summit_Master.mp4'},'V02':{'name':'Summit_Plate.mp4'}})
        self.assertEqual(r['offline']['count'],3)
        self.assertIn('possible match V02',str(r))
        self.assertIn('Gap',str(r))
    def test_quote_rejection(self):
        with patch.object(local_ai,'ask',return_value=('mock',{'answers':[dict(segment=0,quote='invented content')]})):
            r=local_ai.interview(['Where?'],[dict(text='My neighborhood')],24)
            self.assertIn('No supported answer',str(r))
    def test_vision_guard(self):
        data={k:dict(frame=0,observation='The cable car turned blue') for k in ['anatomy','wardrobe','props','geometry']}
        with patch.object(local_ai,'ask',return_value=('mock',data)):
            r=local_ai.hallucination(self.p,dict(vision_frames=[0,5]))
            self.assertIn('unrelated subject',r['items'][1]['note'])
            self.assertIn('Repeated response',r['items'][2]['note'])
    def test_audio_gap(self):
        f=self.base/'gap.mov';out=self.base/'clean.wav'
        sp.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=160x90:r=24:d=4','-f','lavfi','-i',r'sine=frequency=60:duration=4:sample_rate=48000,volume=0.2,volume=0:enable=between(t\,1\,2)','-c:v','libx264','-c:a','pcm_s24le',f],check=True)
        self.assertIn('Quiet interval',str(sc.audio(f,24,[])['sound']))
        r=outputs.clean(f,out,dict(cleanup=['60'],room_tone=[dict(start=1.1,end=1.9,copy_from=.1)]))
        self.assertEqual(r['samples'],192000)
        self.assertLess(r['after']['input_i'],r['before']['input_i'])
    def test_version(self):
        r=sc.version(self.p,self.p)
        self.assertEqual(r['count'],0)
        self.assertEqual(len(r['frame_metrics']),96)
    def test_guard(self):
        with self.assertRaises(ValueError):outputs.pack(self.p,self.base/'bad.zip','case','V01',{})
if __name__=='__main__':unittest.main()
