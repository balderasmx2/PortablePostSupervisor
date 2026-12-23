import cv2 as cv, numpy as np, json, subprocess as sp, math,re,shutil
from pathlib import Path
from fractions import Fraction
from collections import deque
import align,conductor,spec
FF=['ffmpeg','-nostdin','-hide_banner','-xerror','-threads','4','-protocol_whitelist','file,pipe']
def run(cmd):
    s=sp.run(cmd,capture_output=True,timeout=900)
    if s.returncode:raise ValueError(s.stderr.decode(errors='replace')[-350:] or 'Tool failed')
    return s
def brief(path):
    p=Path(path)
    if p.suffix.lower()=='.pdf':
        return run(['pdftotext','-layout',p,'-']).stdout.decode().split('\f')
    return [p.read_text()[:30000]]
def rules(p):
    hits=spec.extract(brief(p))
    if not hits:raise ValueError('No supported fields. Check scanned pages manually.')
    return hits
def proxy(p,out,full=False):
    run(FF+['-v','error','-i',p,'-map','0:v:0','-map','0:a:0?','-vf','scale=960:540:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1','-c:v','libvpx','-deadline','realtime','-cpu-used','6','-threads','4','-b:v','1900k','-c:a','libopus','-ac','2',*([] if full else ['-t','90']),'-fps_mode','passthrough',out])
def probe(p):
    return json.loads(run(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-show_format','-show_streams','-of','json',p]).stdout)
def meter(p):
    raw=run(FF+['-i',p,'-map','0:a:0','-af','loudnorm=print_format=json','-f','null','-']).stderr
    d=json.loads(raw[raw.rindex(b'{'):raw.rindex(b'}')+1])
    m={k:float(d[k]) for k in ('input_i','input_tp')}
    if not all(map(math.isfinite,m.values())): raise ValueError('Non-finite loudness. Check silence or short clip.')
    return m
def cadence(p):
    last=None;changes=[]
    for f in align.decode(p,320,180,True):
        changes.append(round(float(cv.absdiff(f,last).mean()),4) if last is not None else 0)
        last=f
    if len(changes)<3:raise ValueError('Too few decoded frames')
    dips=[i for i in range(2,len(changes)-1) if changes[i]<.085 and changes[i]*5<min(changes[i-1],changes[i+1]) and .21<changes[i-1]<12 and .21<changes[i+1]<12]
    return changes,dips
def scan(p,target):
    data=probe(p);v=conductor.extract_video_props(data);a=conductor.extract_audio_props(data)
    if not v:raise ValueError('Video required')
    vs=next(x for x in data['streams'] if x['codec_type']=='video')
    fps=Fraction(vs['avg_frame_rate'])
    if fps<=0:raise ValueError('Missing frame rate')
    fmt=data['format'];brand=fmt.get('tags',{}).get('major_brand','').strip()
    codec={'h264':'H.264','hevc':'HEVC','prores':'ProRes 422 HQ' if vs.get('profile')=='HQ' else 'ProRes'}.get(v['codec_name'],v['codec_name'])
    values={'Wrapper':'MOV' if brand=='qt' else 'MP4' if brand and 'mp4' in fmt['format_name'] else fmt['format_name'],'Video codec':codec,'Frame rate':str(fps),'Stored raster':f"{v['width']}x{v['height']}",'Scan':{'progressive':'Progressive','tt':'TFF','bb':'BFF'}.get(vs.get('field_order'),'Unknown')}
    flags=[];m={};checks=[]
    def flag(title,note,frames=[],level='review'):flags.append(dict(title=title,note=note,frames=frames,level=level))
    if not a:flag('Missing soundtrack','No audio stream detected. Confirm picture-only intent.',[], 'fail' if 'Audio codec' in target else 'review')
    else:
        if len(a)>1:flag('Multiple audio streams','Only the first stream is measured. Preserve all tracks.')
        ac=a[0]['codec_name']
        values.update({'Audio codec':'PCM' if ac.startswith('pcm_') else ac.upper(),'Audio layout':{1:'Mono',2:'Stereo',6:'5.1'}.get(a[0]['channels'],'Other'),'Sample rate':str(a[0]['sample_rate']),'PCM depth':'N/A' if not ac.startswith('pcm_') else str(next(x for x in data['streams'] if x['codec_type']=='audio').get('bits_per_sample'))})
        try:
            m=meter(p);values['Program loudness']=str(m['input_i'])
        except Exception as e:flag('Meter failed',str(e),[],'error')
    changes,dips=cadence(p)
    if int(vs.get('nb_frames') or len(changes))!=len(changes):flag('Frame count mismatch','Declared and decoded counts differ',[],'error')
    if dips:flag('Cadence dips',f'{len(dips)} near repeats. Check intentional holds before interpolation.',dips)
    for key,choices in target.items():
        if len(choices)>1:flag(key,'Conflicting values on spec pages. Resolve before export.',[],'error');continue
        if key=='Loudness tolerance':continue
        val=choices[0]['value'];actual=values.get(key,'Unknown')
        ok=actual==val
        if key=='Program loudness' and m:ok=conductor.check_platform(m,dict(target=float(val),tol=float(target.get('Loudness tolerance',[{'value':'0'}])[0]['value']),max_tp=math.inf))
        if key=='Active duration':
            flag('Active duration',f"Container {fmt['duration']}s · confirm {val}s of active picture");continue
        checks.append(dict(field=key,measured=actual,target=val,page=choices[0]['page'],ok=ok))
        if not ok:flag(key,f'{actual} → {val}   /   spec p.{choices[0]["page"]}',[],'fail')
    if m and m['input_tp']>-1:flag('Peak headroom',f"{m['input_tp']} dBTP · exceeds studio screen of −1 dBTP. Confirm destination limit.")
    return dict(values=values,checks=checks,flags=flags,frames=len(changes),duration=float(fmt['duration']),fps=float(fps),meter=m,dips=dips,trace=changes)
def flow_mid(a,b):
    h,w=a.shape[:2];s=min(1,900/w)
    x,y=[cv.cvtColor(cv.resize(im,None,fx=s,fy=s),cv.COLOR_BGR2GRAY) for im in (a,b)]
    dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    grid=np.stack(np.meshgrid(np.arange(w),np.arange(h)),axis=2).astype('float32')
    def warp(f,p,q):
        field=cv.resize(dis.calc(p,q,None),(w,h))*(.5/s)
        return cv.remap(f,grid-field,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    return cv.addWeighted(warp(a,x,y),.5,warp(b,y,x),.5,0)
def pts(p):
    a=run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','json',p])
    return [float(k['best_effort_timestamp_time']) for k in json.loads(a.stdout)['frames']]
def preflight(p,s,target,mode,base=None):
    if mode not in ('motion','delivery','both'):raise ValueError('Select motion, delivery or both')
    if any(f['level']=='error' for f in s['flags']):raise ValueError('Unresolved analysis error')
    st,info,t=base or (probe(p)['streams'],align.probe(p),pts(p))
    if len(st)!=2 or [x['codec_type'] for x in st]!=['video','audio'] or st[1].get('channel_layout')!='stereo' or st[0]['pix_fmt']!='yuv420p' or st[0].get('field_order')!='progressive' or st[0].get('color_range')=='pc' or max(info['w'],info['h'])>4096 or any(abs(float(x['start_time']))>.00001 for x in st):raise ValueError('Requires zero-based progressive limited-range 8-bit 4:2:0, one stereo stream and no ancillary tracks')
    require_color=st[0].get('color_space','unknown')
    if require_color not in ('unknown','bt709','smpte170m','bt470bg'):raise ValueError('Unsupported color matrix')
    rate=s['fps']
    if len(t)!=s['frames'] or max(abs(i/rate-x) for i,x in enumerate(t))>.00001 or abs(float(st[1]['duration'])-len(t)/rate)>.01:raise ValueError('Manual timing conform required')
    idx=s['dips'] if mode!='delivery' else []
    if mode!='delivery' and (len(idx)<3 or len(set(np.diff(idx)))!=1 or idx[1]-idx[0]<4):raise ValueError('No regular isolated cadence. Inspect manually.')
    gain=0
    if mode!='motion':
        req={k:x[0]['value'] for k,x in target.items()}
        if any(req.get(k)!=v for k,v in [('Wrapper','MOV'),('Video codec','ProRes 422 HQ'),('Audio codec','PCM'),('Sample rate','48000'),('Audio layout','Stereo')]) or req.get('PCM depth','24')!='24' or any(not c['ok'] and c['field'] not in ('Wrapper','Video codec','Audio codec','PCM depth','Sample rate','Program loudness') for c in s['checks']): raise ValueError('Unsupported profile or raster/rate/scan change. Manual conform.')
        if 'Program loudness' not in req or not s.get('meter'):raise ValueError('Measured loudness and target required')
        gain=round(float(req['Program loudness'])-s['meter']['input_i'],2)
        if abs(gain)>18 or gain+s['meter']['input_tp']>-1:raise ValueError('Insufficient peak or gain headroom')
    return st,info,t,idx,gain

def options(p,s,target,a):
    modes={}
    try:
        base=(probe(p)['streams'],align.probe(p),pts(p))
    except Exception as e:
        return dict(blocked=str(e)[:160])
    for mode in ('both','delivery','motion'):
        try:
            st,info,t,idx,gain=preflight(p,s,target,mode,base)
            modes[mode]=dict(command=f'patch {a} {mode}',rebuild_frames=len(idx),gain_db=gain,
                audio='copy unchanged. Audio failures remain' if mode=='motion' else 'PCM24 stereo 48000 Hz',
                estimated_peak_dbtp=round(s['meter']['input_tp']+gain,2) if s.get('meter') else None,
                cadence='unchanged' if not idx else 'optical flow, inspect for artifacts')
        except Exception as e:modes[mode]=dict(blocked=str(e)[:160])
    return modes

def patch(p,s,target,out,mode):
    st,info,t,idx,gain=preflight(p,s,target,mode)
    if shutil.disk_usage(out.parent).free<info['w']*info['h']*len(t)*3+200000000:raise ValueError('Insufficient disk headroom')
    cmd=FF+['-v','error']
    if idx:cmd+=['-f','rawvideo','-pix_fmt','bgr24','-s',f"{info['w']}x{info['h']}",'-r',info['fps'],'-i','pipe:0']
    cmd+=['-i',p,'-map','0:v:0','-map',str(int(bool(idx)))+':a:0','-c:v','prores_ks','-profile:v','3','-pix_fmt','yuv422p10le','-threads','4']
    for field in ('color_space','color_transfer','color_primaries'):
        if field in st[0] and st[0][field]!='unknown':cmd+=[{'color_space':'-colorspace','color_transfer':'-color_trc','color_primaries':'-color_primaries'}[field],st[0][field]]
    cmd+=['-c:a','copy'] if mode=='motion' else ['-af',f"atrim=end={float(st[1]['duration'])},volume={gain}dB",'-ar','48000','-c:a','pcm_s24le']
    if not idx:run(cmd+[out])
    else:
        cap=cv.VideoCapture(str(p))
        with sp.Popen(cmd+[out],stdin=sp.PIPE) as proc:
            prev=None;cur=cap.read()[1]
            for i in range(len(t)):
                nxt=cap.read()[1]
                proc.stdin.write((flow_mid(prev,nxt) if i in idx else cur).tobytes())
                prev,cur=cur,nxt
            proc.stdin.close();cap.release()
            if proc.wait():raise ValueError('Encoder failed')
    aft=pts(out);au=probe(out)['streams'][1]
    if len(aft)!=len(t) or max(abs(x-y) for x,y in zip(t,aft))>.00001 or abs(float(au['duration'])-float(st[1]['duration']))>.01 or abs(float(au['start_time']))>.00001:raise ValueError('Candidate timing mismatch')
    return dict(synthetic=idx,gain_db=gain,pts_verified=len(t),audio_delta_ms=round((float(au['duration'])-float(st[1]['duration']))*1000,3))
def pair(ref,src,tick):
    files=[ref,src];meta=[align.probe(f) for f in files]
    result=align.solve(files,meta,tick)
    rows=result['rows'];flags=[x['ref_frame'] for x in rows if x['flags']]
    hits=[]
    if meta[0]['fps']==meta[1]['fps'] and result['ref_count']==result['take_count']:
        caps=[cv.VideoCapture(str(f)) for f in files]
        for i in range(len(rows)):
            a,b=[cv.resize(c.read()[1],(320,180),interpolation=cv.INTER_AREA) for c in caps]
            d=cv.absdiff(a,b).max(axis=2)
            n,labels,stats,_=cv.connectedComponentsWithStats((d>65).astype('uint8'))
            if n>1:
                x,y,w,h,area=map(int,stats[1:][np.argmax(stats[1:,4])])
                if area>=80:
                    mask=labels==1+np.argmax(stats[1:,4])
                    rgb=lambda frame:np.rint(np.median(frame[mask],axis=0)[::-1]).astype(int).tolist()
                    hits.append(dict(frame=i,box=[x,y,w,h],area=area,reference_rgb=rgb(a),current_rgb=rgb(b)))
        for c in caps:c.release()
    shifts=[z['frame'] for z in hits if (z['reference_rgb'][0]-z['reference_rgb'][2])*(z['current_rgb'][0]-z['current_rgb'][2])<0 and min(abs(z[k][0]-z[k][2]) for k in ('reference_rgb','current_rgb'))>60]
    return result,dict(red_blue_reversal=shifts,interpretation='Same-index RGB differences require visual review. Zero timing exceptions do not resolve color or continuity.',offset=int(result['offset']),unused=result['unused'],weak=result['weak_motion'],exceptions=flags,regions=hits,compared=len(rows),pixel_screen=bool(meta[0]['fps']==meta[1]['fps'] and result['ref_count']==result['take_count']))
def privacy(p):
    model=cv.CascadeClassifier(cv.data.haarcascades+'haarcascade_frontalface_default.xml')
    matches=[]
    for i,f in enumerate(align.decode(p,480,270,True)):
        if i%6==0:
            for box in model.detectMultiScale(f,1.15,5,minSize=(25,25)):
                matches.append(dict(frame=i,box=list(map(int,box))))
    return matches
def speech(p,script,tmp):
    home=Path(__file__).resolve().parent
    if not (home/'.speech/env/bin/python').is_file():
        home=Path.home()/'Projects/PortableWrap'
    if not (home/'.speech/env/bin/python').is_file():
        raise ValueError('Optional Whisper runtime unavailable. Verify the script manually.')
    raw=tmp/'mono.pcm'
    run(FF+['-v','error','-i',p,'-map','0:a:0','-ar','16000','-ac','1','-f','s16le',raw])
    try:
        import os
        worker=sp.run([home/'.speech/env/bin/python','-B',home/'whisper_worker.py',raw,'--long'],env=dict(os.environ,TRANSFORMERS_OFFLINE='1',HF_HUB_OFFLINE='1'),capture_output=True,timeout=900)
        if worker.returncode:raise ValueError(worker.stderr.decode(errors='replace')[-320:])
        data=json.loads(worker.stdout)
    finally:raw.unlink(missing_ok=True)
    if not data['segments'] or any('issue' in w for w in data['segments']):raise ValueError('Incomplete transcript')
    def norm(line):return ' '.join(re.findall(r'\w+',line.casefold()))
    text=norm(' '.join(w['text'] for w in data['segments']))
    pending=[];pos=0
    for line in script.splitlines():
        key=norm(line)
        if not key:continue
        i=text.find(key,pos)
        if i<0:pending.append(line)
        else:pos=i+len(key)
    return dict(data,unmatched=pending)

def audio_proof(source,candidate,gain,mode):
    """Independently decode the final track and compare every expected PCM byte."""
    import hashlib
    def fingerprint(path,options):
        cmd=FF+['-v','error','-i',path,'-map','0:a:0',*options,'-c:a','pcm_s24le','-f','s24le','-']
        digest=hashlib.sha256();count=0
        with sp.Popen(cmd,stdout=sp.PIPE) as proc:
            for chunk in iter(lambda:proc.stdout.read(262144),b''):
                count+=len(chunk);digest.update(chunk)
            if proc.wait() or not count:raise ValueError('Audio verification unavailable')
        return digest.hexdigest(),count
    stream=next(s for s in probe(source)['streams'] if s['codec_type']=='audio')
    audio=next(s for s in probe(candidate)['streams'] if s['codec_type']=='audio')
    rate=int(stream['sample_rate']) if mode=='motion' else 48000
    options=[] if mode=='motion' else ['-af',f"atrim=end={float(stream['duration'])},volume={gain}dB",'-ar','48000']
    expected,n=fingerprint(source,options)
    actual,m=fingerprint(candidate,[])
    return dict(match=expected==actual and n==m and int(audio['sample_rate'])==rate and audio['channels']==stream['channels']==2,expected=expected,actual=actual,samples=m//6,rate=rate)
