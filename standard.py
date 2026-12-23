"""Batch preflight and non-destructive edit copies."""
from fractions import Fraction
from pathlib import Path
import json,re,shutil,zipfile
from conform import describe,need,sha,tc_frames
import checks as qc

HELP=['standard scan PREFIX v001 V01 native keep (match original V01) or standard scan PREFIX v001 1920x1080 24000/1001 keep. Use convert instead of keep only if explicitly requested. Flag names, frame size and rate for all originals.',
      'standard build SCAN_ID (after scan only, separate verified copies and JSON relink map, no delivery clearance)',
      'standard status (latest scan and build)']
RATES=('24000/1001','24','25','30000/1001','30','50','60000/1001','60')

def scan(s,args,verify):
    prefix,version,size,fps,policy=args
    need(re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,39}',prefix) and re.fullmatch('v[0-9]{3}',version),'Use a short project code and v001 style version')
    need(policy in ('keep','convert'),'Choose keep or convert')
    src={k:x for k,x in s['assets'].items() if not x.get('parent')}
    records={};blocked={}
    for k,x in src.items():
        try:records[k]=describe(k,x,verify(x))
        except Exception as e:blocked[k]=str(e)[:200]
    if size in src and fps=='native':
        ref=records.get(size)
        need(ref,'Choose a supported reference or an explicit size and rate. '+blocked.get(size,''))
        w,h,fps=ref['width'],ref['height'],ref['rate']
    else:
        need(re.fullmatch(r'\d{2,4}x\d{2,4}',size),'Use WIDTHxHEIGHT')
        w,h=map(int,size.split('x'))
    need(fps in RATES and all(16<=v<=4096 and v%2==0 for v in (w,h)) and w*h<=4096*2160,'Choose even dimensions up to DCI 4K and a supported rate')
    rows=[]
    for k,x in src.items():
        row=dict(id=k,name=x['name'],sha=x['sha'],flags=[],warnings=[])
        rows.append(row)
        if k in blocked:
            row.update(action='blocked',problem=blocked[k]);continue
        r=records[k];flags=row['flags'];notes=row['warnings']
        row.update(width=r['width'],height=r['height'],rate=r['rate'],frames=r['frames'],tc=r['tc'],tc_origin=r['tc_origin'],in_frame=0,out_exclusive=r['frames'])
        if (r['width'],r['height'])!=(w,h):
            flags.append('SIZE')
            if min(w/r['width'],h/r['height'])>1:notes.append('Upscale')
            if w*r['height']!=h*r['width']:notes.append('Padded to fit')
        if r['rate']!=fps:
            flags.append('FPS')
            notes.append('Frame drops or repeats · check motion and sync')
            if policy=='keep':blocked[k]='Enable rate conversion to rebuild this batch'
            if r['tc_origin']=='embedded' and not r['tc'].endswith(':00'):
                blocked[k]='Nonzero frame timecode needs a manual rate conform'
        ext='.mov' if flags else Path(x['name']).suffix.lower()
        new=f'{prefix}_{k}_{version}{ext}'
        action='transcode' if flags else 'rename copy' if new!=x['name'] else 'copy'
        if new!=x['name']:flags.append('NAME')
        row.update(output=new,action=action)
        if k in blocked:row.update(action='blocked',problem=blocked[k])
    return dict(settings=args,width=w,height=h,rate=fps,rows=rows,blocked=blocked,can_build=not blocked,
                flagged=sum(bool(r['flags']) for r in rows),clearance=False)

def convert(p,out,x,w,h,fps):
    rate=Fraction(fps)
    tc_frames(x['tc'],rate)
    vf='setpts=PTS-STARTPTS'
    if x['rate']!=fps:vf+=f',fps={fps}:round=near'
    vf+=f',scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1'
    cmd=qc.FF+['-v','error','-i',p,'-map','0:v:0','-map','0:a?','-map_metadata','-1','-map_chapters','-1','-vf',vf,'-fps_mode','passthrough','-c:v','prores_ks','-profile:v','3','-pix_fmt','yuv422p10le','-threads','4','-c:a','pcm_s24le','-timecode',x['tc']]
    for key,val in x['color'].items():
        cmd+=[{'color_space':'-colorspace','color_transfer':'-color_trc','color_primaries':'-color_primaries','color_range':'-color_range'}[key],val]
    qc.run(cmd+[out])
    def audio(f):
        return [(a['channels'],a['sample_rate'],float(a['duration']),float(a['start_time'])) for a in qc.probe(f)['streams'] if a['codec_type']=='audio']
    before,after=audio(p),audio(out)
    need(len(before)==len(after) and all(a[:2]==b[:2] and abs(a[2]-b[2])<=.01 and abs(b[3])<.001 for a,b in zip(before,after)),'Audio duration or channel mismatch')
    return list(map(str,cmd))

def run(s,args,folder,tick,verify):
    mode,*params=args
    if mode=='scan':return scan(s,params,verify)
    prior=s.get('standard',{}).get('scan')
    need(mode=='build' and prior and params==[prior['run']],'Scan first and use the latest scan ID')
    data=prior['data']
    need(data['can_build'],'Resolve blocked clips before building')
    need(data==dict(scan(s,data['settings'],verify),run_id=prior['run']),'Plan changed. Scan again.')
    files=[];commands=[]
    with zipfile.ZipFile(folder/'Standard.zip','x') as bundle:
        for row in data['rows']:
            k=row['id'];tick('Standardize · '+k)
            x=s['assets'][k];p=verify(x);r=describe(k,x,p)
            out=folder/row['output']
            if row['action']=='transcode':
                commands.append(convert(p,out,r,data['width'],data['height'],data['rate']))
            else:
                shutil.copyfile(p,out)
                need(sha(out)==x['sha'],'Copy verification failed')
            v=describe(k,dict(name=out.name,sha=sha(out)),out,audio_tolerance=.0101+.5/float(Fraction(data['rate'])))
            need(all(v[key]==data[key] for key in ('width','height','rate')) and v['tc']==r['tc'] and v['audio']==r['audio'],'Output verification failed '+k)
            delta=v['frames']/Fraction(v['rate'])-r['frames']/Fraction(r['rate'])
            need(abs(delta)<=Fraction(1,2)/Fraction(v['rate']),'Duration differs by more than half a frame')
            files.append(dict(source=row,output=v,video_delta_ms=round(float(delta)*1000,3)))
            bundle.write(out,out.name)
            verify(x)
        bundle.writestr('relink.json',json.dumps(files,indent=2))
    (folder/'commands.json').write_text(json.dumps(commands))
    return dict(scan=prior['run'],files=files,zip_sha=sha(folder/'Standard.zip'),clearance=False,decision='needs_review')
