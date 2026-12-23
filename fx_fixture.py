"""Procedural SDR demo with an overhead wire, a speck, a reflection and an insert."""
from pathlib import Path
import tempfile,subprocess as sp
import cv2 as cv,numpy as np
from demo import landscape,draw

def make(folder):
    bg=landscape()
    for index,name in enumerate(['01_Set','02_Clean','03_Screen','04_Grain']):
        cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','960x540','-r','24','-i','pipe:0','-f','lavfi','-i','sine=frequency=220:duration=2:sample_rate=48000','-c:a','pcm_s16le','-c:v','libx264','-crf','10','-threads','3','-pix_fmt','yuv420p',str(folder/(name+'.mov'))]
        with sp.Popen(cmd,stdin=sp.PIPE) as p:
            for i in range(48):
                a=draw(bg,i)
                polygon=np.int32([[644,260],[870,238],[870,410],[644,387]])
                cv.fillConvexPoly(a,polygon,(44,30,19))
                cv.polylines(a,[polygon],True,(240,219,189),5)
                if index==0:
                    cv.line(a,(65,28),(216,95),(12,15,10),3)
                    cv.circle(a,(790,88),6,(4,4,4),-1)
                    cv.ellipse(a,(740,320),(36,14),0,0,360,(191,211,216),-1)
                if index==2:
                    a[:]=(39,27,20)
                    cv.circle(a,(470,260),192+i,(120,231,196),-1)
                    cv.putText(a,'NORTH',(328,285),cv.FONT_HERSHEY_DUPLEX,2.5,(41,30,20),5)
                if index==3:a=np.clip(a.astype(float)+np.random.default_rng(i).normal(0,15,(540,960,1)),0,255).astype('uint8')
                p.stdin.write(a.tobytes())
        if p.returncode:raise RuntimeError(name)
    (folder/'shots.edl').write_text('TITLE: Set\nFCM: NON-DROP FRAME\n001 AX V C 01:00:00:02 01:00:00:20 01:00:00:00 01:00:00:18\n* FROM CLIP NAME: 01_Set.mov\n002 AX V C 01:00:01:00 01:00:01:21 01:00:00:18 01:00:01:15\n* FROM CLIP NAME: 01_Set.mov\n')
if __name__=='__main__':
    path=Path(tempfile.mkdtemp(prefix='fixture-fx-',dir=Path(__file__).resolve().parent))
    make(path);print(path)
