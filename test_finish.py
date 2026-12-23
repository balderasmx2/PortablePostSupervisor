from unittest.mock import patch
from pathlib import Path
import tempfile,json,zipfile,unittest
import cv2 as cv
import numpy as np
import supervisor as ps
from fx_fixture import make

class Finish(unittest.TestCase):
    def test_shot(self):
        with tempfile.TemporaryDirectory() as t,patch.object(ps,'RUN',Path(t)/'runs'):
            d=Path(t);make(d)
            k=ps.new(d);root=ps.case(k)
            def fx(*args):
                return ps.act(k,['finish',*args])
            def render(tool,points,**kw):
                return fx('render','V01',tool,json.dumps(dict(points=points,**kw)))
            def pixel(record,at=0):
                cap=cv.VideoCapture(record['path'])
                cap.set(cv.CAP_PROP_POS_FRAMES,at)
                ok,frame=cap.read();cap.release()
                self.assertTrue(ok)
                return frame
            def media(z):return ps.read(k)['finish_media'][z['output']]
            initial=pixel(ps.read(k)['assets']['V01'])
            wire=render('wire',[[68,52],[225,176]],radius=5,strength=1)
            self.assertGreater(pixel(media(wire))[28,65].mean(),initial[28,65].mean()+20)
            reused=render('wire',[[68,52],[225,176]],radius=5,strength=1)
            self.assertEqual(wire['output'],reused['output'])
            self.assertFalse(reused['rendered_now'])
            dust=render('dust',[[824,163]],radius=9,strength=1)
            self.assertGreater(pixel(media(dust))[88,790].mean(),100)
            beauty=render('beauty',[[20,20],[300,300]])
            self.assertIn('layers_sha',beauty)
            reflection=render('reflection',[[700,510],[855,678]],reference='V02',strength=1)
            self.assertLess(pixel(media(reflection))[320,740].mean(),50)
            screen=render('screen',[[672,482],[907,442],[907,761],[672,718]],reference='V03',strength=1)
            self.assertGreater(pixel(media(screen))[280,750].mean(),120)
            review=ps.act(k,['vendor','inspect','V01',screen['output'],'650','400','300','420'])
            self.assertEqual(review['measurements']['rectangle_thousandths']['bottom'],820)
            self.assertEqual(review['matte_check']['matte_pixels_beyond_rectangle'],0)
            self.assertEqual(review['matte_check']['frames_checked'],48)
            self.assertEqual(ps.act(k,['vendor','mask',review['id']])['matte_check'],review['matte_check'])
            with self.assertRaises(ValueError):render('screen',[[672,482],[907,761],[907,442],[672,718]],reference='V03')
            grain=render('grain',[[692,644],[867,699]],reference='V04',strength=1)
            self.assertGreater(pixel(media(grain))[353:370,675:810].std(),initial[353:370,675:810].std()+1)
            lock=render('lock',[[227,372]])
            with zipfile.ZipFile(root/lock['id']/'layers.zip') as z:
                self.assertIn('import-shot.jsx',z.namelist())
                track=json.loads(z.read('recipe.json'))['track']
                self.assertAlmostEqual(track[-1]['tracked'][0][0]-track[0]['tracked'][0][0],141,delta=5)
            lens=render('lens',[[0,400],[500,400]],sensor=36,width=1,distance=3)
            self.assertAlmostEqual(lens['focal_mm'],54,delta=.2)
            p=fx('pull','T01','8')
            self.assertEqual([(q['head'],q['tail']) for q in p['shots']],[(2,8),(8,3)])
            result=fx('turnover',p['id'])
            self.assertEqual([q['frames'] for q in result['packages']],[28,32])
            for q in result['packages']:
                with zipfile.ZipFile(root/result['id']/(q['shot']+'.zip')) as z:self.assertIsNone(z.testzip())
            v=ps.act(k,['vendor','inspect',wire['output']])
            self.assertEqual(v['plate'],'V01')
            self.assertFalse(v['clearance'])
            for x in ps.read(k)['assets'].values():ps.verified(x)


class MovingInsert(unittest.TestCase):
    def test_motion_and_dropout(self):
        from finish import effect
        ctx={}
        pts=np.int32([[40,35],[160,35],[160,105],[40,105]])
        insert=np.full((40,80,3),185,np.uint8)
        errors=[]
        for i in range(24):
            frame=np.zeros((200,320,3),np.uint8)
            expected=pts+[3*i,i]
            cv.fillConvexPoly(frame,expected.astype('int32'),(255,255,255))
            image,mask,stats=effect(frame,insert,'screen',pts,{'track':True,'strength':1},ctx,i)
            errors.append(float(np.max(np.linalg.norm(np.array(stats['tracked'])-expected,axis=1))))
            self.assertEqual(int(image[65+i,80+i*3,0]),185)
        print('Tracked insert, max px',max(errors))
        self.assertLess(max(errors),1.0)
        with self.assertRaises(ValueError):
            effect(frame*0,insert,'screen',pts,{'track':True},ctx,24)

if __name__=='__main__':unittest.main()
