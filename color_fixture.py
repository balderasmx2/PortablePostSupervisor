import subprocess as sp,tempfile
from pathlib import Path
from demo import landscape
import numpy as np

def make():
    folder=Path(tempfile.mkdtemp(prefix='fixture-color-',dir=Path(__file__).resolve().parent))
    ref=(landscape()*.86).astype("uint8")
    src=ref.copy()
    src[:200]=(src[:200]*[.89,.78,.70]).astype('uint8')
    for name,img in [('01_Take',src),('02_Reference',ref)]:
        sp.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','960x540','-r','24','-i','-','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-c:v','ffv1','-pix_fmt','yuv444p10le',str(folder/(name+'.mkv'))],input=img.tobytes(),check=True)
    return folder

def moving():
    import cv2 as cv
    folder=Path(tempfile.mkdtemp(prefix='fixture-color-',dir=Path(__file__).resolve().parent))
    bg=cv.resize(landscape(),(640,360))
    badge=np.full((90,144,3),(48,92,173),np.uint8)
    cv.rectangle(badge,(4,4),(139,85),(144,195,212),2)
    cv.putText(badge,'07',(22,69),cv.FONT_HERSHEY_DUPLEX,2.35,(155,205,218),5,cv.LINE_AA)
    for take,name in enumerate(['01_Take','02_Reference']):
        frames=[]
        for i in range(48):
            img=bg.copy()
            x=60+i*7
            patch=badge if take else badge*[.89,.79,.69]*(.94 if i in (9,18,27,36) else 1.)
            img[146:236,x:x+144]=patch
            frames.append(img)
        sp.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','640x360','-r','24','-i','-','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-c:v','ffv1','-pix_fmt','yuv444p10le',str(folder/(name+'.mkv'))],input=np.stack(frames).tobytes(),check=True)
    return folder
