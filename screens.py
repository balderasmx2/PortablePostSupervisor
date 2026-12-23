"""Local picture, sound and text screens. Every detection is a lead."""
from pathlib import Path
import ctypes as ct,ctypes.util, csv, io, re, json, math, subprocess as sp
from contextlib import contextmanager
import cv2 as cv, numpy as np
import checks as qc

def row(note,start=None,end=None,**data):
    return dict(note=note,start=start,end=start if end is None else end,**data)
def report(scope,items=(),status=None,**data):
    return dict(scope=scope,status=status or ('review' if items else 'measured'),count=len(items),items=list(items)[:100],**data)
def missing(why):
    return report(why,status='unavailable')
def spans(numbers):
    out=[]
    for n in sorted(set(int(x) for x in numbers)):
        if out and out[-1][1]+1==n:out[-1][1]=n
        else:out.append([n,n])
    return out
def ranges(ids,label):
    return [row(label,i,j) for i,j in spans(ids)]
@contextmanager
def video(p):
    v=cv.VideoCapture(str(p))
    try:
        if not v.isOpened():raise ValueError('Cannot decode video')
        yield v
    finally:v.release()
def frames(cap):
    i=0
    while True:
        ok,im=cap.read()
        if not ok:break
        yield i,im
        i+=1
    if not i or i!=int(cap.get(cv.CAP_PROP_FRAME_COUNT)):raise ValueError(f'Incomplete or unknown frame count ({i})')
def roi(cfg,key):
    coords=cfg.get(key)
    if coords is None:return None
    x,y,w,h=map(float,coords)
    if not (0<=x<x+w<=1 and 0<=y<y+h<=1):raise ValueError('Expected normalized x,y,width,height')
    return x,y,w,h
def crop(im,r):
    x,y,w,h=r;H,W=im.shape[:2]
    return im[int(y*H):round((y+h)*H),int(x*W):round((x+w)*W)]
def picture(p,cfg):
    y=[];focus=[];diff=[];flashes=[];black=[];colors=[];dead=[];mouth=[];prev=prior=None
    region=roi(cfg,'mouth')
    with video(p) as v:
        stride=max(1,math.ceil(v.get(cv.CAP_PROP_FRAME_COUNT)/64))
        for i,f in frames(v):
            if i%stride==0:
                g=cv.cvtColor(f,cv.COLOR_BGR2GRAY)
                if not dead:dead=[np.zeros_like(g),np.zeros_like(g),0]
                m=cv.medianBlur(g,3)
                dead[0]+=((g<12)&(m>70));dead[1]+=((g>243)&(m<180));dead[2]+=1
            if region:
                patch=cv.cvtColor(cv.resize(crop(f,region),(64,32)),cv.COLOR_BGR2GRAY)
                mouth.append(float(cv.absdiff(patch,last).mean()) if i else 0.);last=patch
            thumb=cv.resize(f,(320,180),interpolation=cv.INTER_AREA)
            g=cv.cvtColor(thumb,cv.COLOR_BGR2GRAY)
            y.append(float(g.mean()))
            if np.mean(g<15)>.985:black.append(i)
            colors.append(thumb.mean((0,1))[::-1])
            focus.append(cv.Laplacian(g,cv.CV_32F).std())
            diff.append(float(cv.absdiff(g,prev).mean()) if i else 0.)
            if i>1 and min(diff[-2:])>35 and cv.absdiff(g,prior).mean()<14:flashes.append(i-1)
            prior,prev=prev,g
    n=len(y);y=np.array(y);focus=np.array(focus)
    cuts=[i for i,x in enumerate(diff) if x>32 and i not in flashes and i-1 not in flashes]
    soft=[];fl=[];color=[]
    for i in range(n):
        if i and i<n-1 and (y[i]-y[i-1])*(y[i+1]-y[i]) < -36 and abs(y[i-1]-y[i+1])<6 and max(diff[i:i+2])<35:fl.append(i)
        local=np.median(focus[max(0,i-12):i+13])
        if focus[i]<.5*local and local>3 and y[i]>15:soft.append(i)
    fl=[k for i,j in spans(fl) if j-i>=2 for k in range(i,j+1)]
    for i in cuts:
        a,b=[np.median(block,axis=0) for block in [colors[max(0,i-5):i],colors[i:i+5]]]
        luma=float(np.dot(b-a,[.299,.587,.114]));warm=float(b[0]-b[2]-a[0]+a[2])
        if abs(luma)>12 or abs(warm)>20:color.append(row(f'Cut · luma {luma:+.1f} · red minus blue {warm:+.1f}',i-1,i))
    pixels=[]
    for m,label in zip(dead[:2],('dark','hot')):
        pts=np.argwhere(m>=max(3,.9*dead[2]))
        for yy,xx in pts[:25]:pixels.append(row(f'{label} pixel ({xx}, {yy}) · {m[yy,xx]}/{dead[2]} samples',0,n-1))
    return dict(black=report('Over 98.5% dark at 320×180',ranges(black,'Near-black picture')),
        flash=report('One-frame excursion with similar neighbors',ranges(flashes,'Possible flash frame')),
        pixels=report(f'Native pixels · {dead[2]} samples · static detail can trigger',pixels,status='unavailable' if dead[2]<3 else None),
        flicker=report('Alternating global luma · at least three reversals',ranges(fl,'Brightness oscillation')),
        focus=report('Local Laplacian contrast · subject and motion can confound',ranges(soft,'Relative detail drop')),
        color=report('Cut differences · red/blue balance is a warmth proxy, not Kelvin',color,cuts=cuts[:100])),mouth

def legal(p):
    v=next(s for s in qc.probe(p)['streams'] if s['codec_type']=='video')
    if v.get('color_range')=='pc' or not v['pix_fmt'].startswith('yuv') or v['pix_fmt'].startswith('yuvj'):return missing('Limited-range YUV required. Confirm source range.')
    bits=int(re.search(r'p(10|12|16)',v['pix_fmt'])[1]) if re.search(r'p(10|12|16)',v['pix_fmt']) else 8
    raw=qc.run(qc.FF+['-v','error','-i',p,'-map','0:v:0','-vf','signalstats,metadata=print:file=-','-f','null','-']).stdout.decode()
    bad=[];n=0
    for block in raw.split('frame:')[1:]:
        vals={k:float(t)/(1<<(bits-8)) for k,t in re.findall(r'signalstats\.([YUV]M(?:IN|AX))=([\d.]+)',block)}
        if len(vals)!=6:raise ValueError('Missing native extrema')
        if any(z<16 or z>(235 if k.startswith('Y') else 240) for k,z in vals.items()):bad.append(n)
        n+=1
    if not n:raise ValueError('No range samples')
    return report(f'{n} frames · Y 16–235, C 16–240 scaled to {bits} bits · range {v.get("color_range","assumed limited")} · review excursions',ranges(bad,'Sample outside nominal video range'))

def version(p,ref):
    av,bv=qc.pts(p),qc.pts(ref)
    if not av or not bv:raise ValueError('Missing timestamps')
    changed=[];timing=[];series=[]
    with video(p) as a,video(ref) as b:
        for i in range(min(len(av),len(bv))):
            x=a.read()[1];y=b.read()[1]
            if x is None or y is None:raise ValueError('Partial version decode')
            if x.shape!=y.shape:x,y=[cv.resize(f,(640,360)) for f in (x,y)]
            d=cv.absdiff(x,y);mask=d.max(2)>28
            pct=100*float(mask.mean())
            if pct>.03:changed.append(i)
            if abs(av[i]-bv[i])>.0001:timing.append(i)
            series.append([round(pct,5),round(float(d.mean()),4)])
    items=ranges(changed,'Picture change')+ranges(timing,'PTS mismatch')
    if len(av)!=len(bv):items.append(row('Unpaired tail',min(len(av),len(bv)),max(len(av),len(bv))-1))
    def digest(path):
        if not any(s['codec_type']=='audio' for s in qc.probe(path)['streams']):return None
        return qc.run(qc.FF+['-v','error','-i',path,'-map','0:a:0','-ar','48000','-ac','2','-c:a','pcm_s24le','-f','hash','-']).stdout.decode().strip()
    x,y=digest(p),digest(ref)
    if x!=y:items.append(row('First audio stream differs or is absent in one version'))
    return report('Same-index comparison · >0.03% pixels change by >28 codes · encoding can trigger',items,frame_metrics=series,audio=[x,y],lengths=[len(av),len(bv)])

def audio(p,fps,mouth):
    streams=qc.probe(p)['streams']
    a=next((s for s in streams if s['codec_type']=='audio'),None)
    if not a:return {'sound':missing('No audio track'),'sync':missing('No audio track')}
    sample=16000
    pcm=np.frombuffer(qc.run(qc.FF+['-v','error','-i',p,'-map','0:a:0','-ar',str(sample),'-ac','1','-f','f32le','-']).stdout,'<f4')
    if len(pcm)<8000:raise ValueError('Audio shorter than 500 ms')
    start=float(a.get('start_time',0))-float(next((s for s in streams if s['codec_type']=='video'),a).get('start_time',0))
    def frame(t):return max(0,int((t+start)*fps))
    items=[];modes=[]
    blocks=pcm[:len(pcm)//320*320].reshape(-1,320)
    rms=np.sqrt(np.mean(blocks**2,axis=1))
    for i,j in spans(np.where(rms<.002)[0]):
        if j-i>=24:items.append(row(f'Quiet interval · {i*.02:.2f}–{(j+1)*.02:.2f}s',frame(i*.02),frame((j+1)*.02),kind='quiet'))
    peak=np.where((np.abs(pcm[1:-1])>.55)&(np.abs(pcm[:-2])<.08)&(np.abs(pcm[2:])<.08))[0]+1
    if len(peak):modes.append('clicks')
    items+=ranges([frame(i/sample) for i in peak[:100]],'Possible impulse')
    for hz in (50,60):
        hits=[]
        for i in range(len(pcm)//8000):
            w=pcm[i*8000:(i+1)*8000]
            spec=np.abs(np.fft.rfft(w*np.hanning(8000)))/2000;k=hz//2
            if spec[k]>.003 and spec[k]>8*np.median(spec[k-5:k+6]):hits.append(i)
        if len(hits)>=max(1,len(pcm)//16000):
            modes.append(str(hz))
            items.extend(row(f'{hz} Hz tonal hum candidate',frame(i/2),frame((j+1)/2)) for i,j in spans(hits))
    if np.percentile(rms,10)>.006:
        modes.append('noise');items.append(row('Elevated noise floor or continuous program material',0,frame(len(pcm)/sample)))
    result={'sound':report('First track · 16 kHz mono screen · quiet may be intentional',items,filters=modes)}
    if not mouth or len(mouth)<fps*2:
        result['sync']=missing(f'Stream offset {start*1000:.1f} ms · set mouth ROI in qc.json for a visible speaker over 2s')
    else:
        # Compare mouth motion to changes in the audio envelope, allowing ±300 ms.
        envelope=np.interp(np.arange(len(mouth))/fps-start,np.arange(len(rms))*.02,rms)
        energy=np.abs(np.diff(envelope,prepend=0))
        k=max(1,round(fps*.3))
        scores=[]
        for shift in range(-k,k+1):
            x=np.array(mouth[k:-k]);y=energy[k+shift:len(mouth)-k+shift]
            scores.append(float(np.corrcoef(x,y)[0,1]) if x.std()>.02 and y.std()>.0001 else 0.)
        idx=int(np.argmax(scores));lag=idx-k
        result['sync']=report('Mouth ROI motion vs audio envelope · positive lag means later audio',[
            row(f'Estimated lag {1000*lag/fps:+.0f} ms · r {scores[idx]:.2f}' if scores[idx]>.35 else 'Inconclusive correlation. Listen and inspect lips.',0,len(mouth)-1)],stream_offset_ms=round(1000*start,2),scores=scores)
    return result
