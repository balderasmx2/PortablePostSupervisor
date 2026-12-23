import tempfile,subprocess as sp,cv2 as cv,numpy as np
from pathlib import Path
def fixture():
    dest=Path(tempfile.mkdtemp(prefix='Greybox-',dir=Path(__file__).resolve().parent))
    base=np.full((360,640,3),126,np.uint8)
    base[245:]=99
    for x,y in [(51,23),(510,75),(315,109),(134,179),(560,211)]:
        cv.drawMarker(base,(x,y),(151,151,151),cv.MARKER_TILTED_CROSS,12,2)
    bg=np.full_like(base,(114,149,174));bg[248:]=(55,68,89)
    for x in [28,220,412]:
        cv.ellipse(bg,(x+84,124),(82,82),0,180,360,(83,50,24),-1)
        cv.rectangle(bg,(x+2,124),(x+166,247),(83,50,24),-1)
        for j in range(4):cv.line(bg,(x+2,139+j*27),(x+166,139+j*27),(127,91,48),2)
    cv.circle(bg,(490,103),43,(114,197,255),-1)
    for j,name in enumerate(['01_Performance','02_Clean','03_Atrium','04_Matte']):
        with sp.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','640x360','-r','24','-i','pipe:0','-c:v','libx264','-threads','2','-crf','10','-pix_fmt','yuv420p',str(dest/(name+'.mp4'))],stdin=sp.PIPE) as p:
            for i in range(72):
                src=base.copy();mask=np.zeros_like(src)
                for x,col in zip([100,180,260,300],[(15,35,244),(15,219,255),(58,203,12),(232,122,34)]):
                    for side in [-1,1]:cv.drawMarker(src,(320+side*x,235+x//3),col,cv.MARKER_CROSS,13,4)
                x=213+3*i;phase=np.sin(i*.24)
                for img in [src,mask]:
                    def color(c):return (255,255,255) if img is mask else c
                    dark=color((51,38,31));gold=color((43,158,252));skin=color((171,201,232))
                    for sign in [-1,1]:
                        cv.line(img,(x+sign*10,185),(x+sign*int(26*phase),289),dark,19)
                        cv.line(img,(x+sign*22,129),(x+sign*int(48-14*phase),196 if sign<0 else int(145+42*phase)),skin,14)
                    cv.rectangle(img,(x-24,117),(x+24,192),gold,-1)
                    cv.circle(img,(x,92),24,skin,-1);cv.circle(img,(x+13,90),3,dark,-1)
                p.stdin.write([src,base,bg,mask][j].tobytes())
        if p.returncode:raise RuntimeError(name)
    (dest/'Assembly.edl').write_text('TITLE: Preview\nFCM: NON-DROP FRAME\n001 AX V C 01:00:00:00 01:00:01:00 01:00:00:00 01:00:01:00\n* FROM CLIP NAME: 01_Performance.mp4\n002 AX V C 01:00:01:12 01:00:03:00 01:00:01:00 01:00:02:12\n* FROM CLIP NAME: 01_Performance.mp4\n')
    return dest
if __name__=='__main__':print(fixture())
