"""Original procedural fixture. No stock media."""
import cv2 as cv,numpy as np, subprocess as sp
from pathlib import Path
W,H=960,540
def color(h):return tuple(bytes.fromhex(h)[::-1])
def landscape():
    rng=np.random.default_rng(401)
    y,x=np.mgrid[:H,:W]
    sky=np.interp(y,[0,110,250,350,540],[0,1,2,3,4])
    img=np.stack([np.interp(sky,range(5),v) for v in zip(*map(color,['426788','d39089','ffbe80','ffe69c','ff9554']))],2)
    r=np.hypot(x-576,y-164)
    img+=np.exp(-r[:,:,None]/110)*[21,59,79]
    img[r<83]=[177,246,255]
    for _ in range(70):
        u,v=rng.integers([0,5],[960,260])
        cv.ellipse(img,(int(u),int(v)),(int(rng.integers(15,140)),int(rng.integers(1,4))),0,0,360,(153,185,249))
    img=cv.addWeighted(img,.63,cv.GaussianBlur(img,(25,9),4),.37,0)
    img[r<82]=[177,246,255]
    for j,c in enumerate(['d77962','b35b56','79445a','443852','1b3245','0a1d2c']):
        u=np.arange(W)
        h=np.interp(u,[0,180,335,495,630,780,960],[156,112,255,177,285,138,80])+j*50
        if j%2:h=h[::-1].copy()+20
        for k,z in [(13,32),(53,11),(255,4),(960,1.7)]:
            h+=np.interp(u,np.linspace(0,W,k),rng.normal(0,z,k))
        h=h.astype(int)
        cv.fillPoly(img,[np.int32([[0,H],*zip(u,h),[W,H]])],color(c))
        if j>=3:
            for i in range(0,W,2):
                a=h[i]+6;b=int(rng.uniform(6,15)*(j-2)*(1+1.3*abs(i-580)/500))
                for d in [0,.2,.45]:
                    t=int(a-b*(1-d));w=int(b*(.058+.1*d))
                    cv.fillPoly(img,[np.int32([[i,t],[i-w,t+b*.57],[i+w,t+b*.57]])],color(c))
    img+=rng.normal(0,2.5,(H,W,1))
    return np.clip(img,0,255).astype('uint8')
def draw(bg,i):
    im=bg.copy()
    for n in range(5):
        x=247+i+n*24;y=int(97+18*np.sin(n*5+i*.035))
        d=int(5*np.cos(i*.35+n))
        cv.polylines(im,[np.int32([[x-6,y-d],[x,y],[x+6,y-d]])],False,color('412d40'),2,cv.LINE_AA)
    for a in [0,5]:cv.line(im,(0,110+a),(W,255+a),color('251d2e'),2,cv.LINE_AA)
    x=279+i*3;y=int(110+x*145/W)
    cv.line(im,(x,y),(x-8,y+39),color('131525'),6)
    cv.line(im,(x-14,y+2),(x+14,y+6),color('101523'),8)
    def poly(pts,c):cv.fillPoly(im,[np.int32(pts)+np.int32([x,y])],color(c),lineType=cv.LINE_AA)
    poly([(-61,35),(30,35),(52,45),(56,100),(43,116),(-52,111),(-63,97)],'261a28')
    poly([(-58,40),(31,40),(30,111),(-52,106),(-59,98)],'fc512b')
    poly([(31,40),(49,47),(52,97),(42,111),(31,111)],'ac2826')
    for k in [-54,-27,1]:poly([(k,47),(k+23,47),(k+23,81),(k,80)],'202234')
    poly([(35,49),(47,53),(48,82),(35,81)],'14162a')
    poly([(-55,50),(-33,50),(-55,65)],'815051')
    cv.putText(im,'07',(x+6,y+102),cv.FONT_HERSHEY_DUPLEX,.42,(211,230,255),1,cv.LINE_AA)
    return im
def make(p):
    p.mkdir()
    for sidecar in Path(__file__).with_name("training").iterdir():
        if sidecar.name in ("Summit_Master.srt","edit.edl","qc.json"):(p/sidecar.name).write_bytes(sidecar.read_bytes())
    from sheet import demo_bytes
    (p/'delivery.pdf').write_bytes(demo_bytes(['SUMMIT    /    DELIVERY SHEET','Fictional training specification only.','']+Path(__file__).with_name('delivery.txt').read_text().splitlines()[1:]+['','Review motion, wording and audio sync before delivery.']))
    bg=landscape()
    for name in ['Summit_Master.mp4','Summit_Plate.mp4']:
        args=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','960x540','-r','24','-i','-']
        if 'Master' in name:args+=['-f','lavfi','-i',"flite=text='Welcome to the mountains. Your journey begins here.':voice=slt,volume=2,apad=whole_dur=6,atrim=duration=6",'-ar','44100','-ac','2','-c:a','aac']
        proc=sp.Popen(args+['-c:v','libx264','-threads','4','-crf','14','-pix_fmt','yuv420p','-preset','veryfast',str(p/name)],stdin=sp.PIPE)
        for i in range(144):
            bad='Master' in name
            f=draw(bg,i-1 if bad and i in range(12,133,12) else i)
            if bad and 89<=i<=97:
                x=279+i*3;y=int(110+x*145/W)
                patch=f[y+35:y+116,x-62:x+56]
                patch[:]=patch[:,:,[2,1,0]]
            proc.stdin.write(f.tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Fixture failed')
    (p/'script.txt').write_text('Welcome to the mountains.\nBook your tickets today.\nYour journey begins here.\n')
if __name__=='__main__': make(Path('example'))
