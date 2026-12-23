import shutil
from screens import *
import zipfile,hashlib
from align import sha
def clean(p,out,cfg):
    streams=qc.probe(p)['streams'];tr=next(s for s in streams if s['codec_type']=='audio')
    if len(streams)!=2 or tr.get('channels') not in (1,2) or any(abs(float(s['start_time']))>.00001 for s in streams):raise ValueError('Need one zero-based video and mono/stereo track')
    sr=int(tr['sample_rate']);channels=int(tr['channels'])
    if sr>96000 or float(tr['duration'])>300:raise ValueError('Clean one shot up to five minutes and 96 kHz')
    base=qc.FF+['-v','error','-i',p,'-map','0:a:0','-af','atrim=end='+str(float(tr['duration']))]
    buf=qc.run(base+['-f','f32le','-']).stdout
    audio=np.frombuffer(buf,'<f4').reshape(-1,channels).copy()
    for x in cfg.get('room_tone',[]):
        a,b,r=[round(float(x[k])*sr) for k in ('start','end','copy_from')]
        if not (0<=a<b<=len(audio) and 0<=r<=len(audio)-(b-a) and .05*sr<=b-a<=sr*5):raise ValueError('Invalid room tone interval')
        donor=audio[r:r+b-a].copy()
        if np.abs(audio[a:b]).max()>.005 or np.abs(donor).max()>.06:raise ValueError('Only quiet gaps and low-level room tone may be used')
        w=np.minimum(1,np.minimum(np.arange(b-a),np.arange(b-a)[::-1])/(sr*.015))[:,None]
        audio[a:b]=audio[a:b]*(1-w)+donor*w
    raw=out.with_suffix('.raw')
    audio.tofile(raw)
    chain={'50':'bandreject=f=50:t=h:w=4','60':'bandreject=f=60:t=h:w=4','clicks':'adeclick','noise':'afftdn=nr=8:nf=-40'}
    filters=cfg.get('cleanup',['clicks','noise'])
    if type(filters)!=list or len(filters)>4 or any(k not in chain for k in filters):raise ValueError('Invalid filter selection')
    try:
        qc.run(qc.FF+['-v','error','-f','f32le','-ar',str(sr),'-ac',str(channels),'-i',raw,'-af',','.join([chain[k] for k in filters]+['atrim=end_sample='+str(len(audio))]),'-c:a','pcm_s24le',out])
    finally:raw.unlink(missing_ok=True)
    measured=qc.probe(out)['streams'][0]
    if int(measured['duration_ts'])!=len(audio) or int(measured['sample_rate'])!=sr:raise ValueError('Audio sample count changed')
    return dict(filters=filters,room_tone=cfg.get('room_tone',[]),samples=len(audio),rate=sr,sha=sha(out),before=qc.meter(p),after=qc.meter(out),warning='Audition derived WAV for transient damage, speech loss and sync. Not applied to the master.')
def pack(p,out,k,a,x):
    if not x.get('parent') or not x.get('proof'):raise ValueError('Select a verified candidate. No original media packaged.')
    stem='POST_'+k+'_'+a+'_'+out.parent.name[-6:]
    if shutil.disk_usage(out.parent).free<p.stat().st_size*2+100000000:raise ValueError('Insufficient free space')
    proxy=out.with_suffix('.mp4')
    qc.run(qc.FF+['-v','error','-i',p,'-map','0:v:0','-map','0:a:0','-vf',r'scale=w=min(1280\,iw):h=-2','-c:v','libx264','-threads','4','-preset','fast','-crf','18','-c:a','aac','-b:a','192k','-movflags','+faststart',proxy])
    if len(qc.pts(proxy))!=x['frames']:raise ValueError('Review version length mismatch')
    master='Master/'+stem+'_HQ.mov';web='Review/'+stem+'_Web.mp4'
    manifest={'case':k,'id':a,'clearance':False,'files':{master:x['sha'],web:sha(proxy)},'pending':x['flags'],'review':'Private working bundle. Confirm color, script, audio, timeline and sign-off.'}
    with zipfile.ZipFile(out,'w',allowZip64=True) as z:
        z.write(p,master);z.write(proxy,web)
        z.writestr('Manifest.json',json.dumps(manifest,indent=2))
    with zipfile.ZipFile(out) as z:
        for name,digest in manifest['files'].items():
            with z.open(name) as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError('Archive verification failed')
    return manifest
