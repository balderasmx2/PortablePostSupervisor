"""One registered frame pair. RGB working values stay scene-linear and unbounded."""
from pathlib import Path
import shlex
import json, math, subprocess as sp
import cv2 as cv
import numpy as np
import OpenEXR as exr
import PyOpenColorIO as ocio
from align import sha

CONFIG='cg-config-v4.0.0_aces-v2.0_ocio-v2.5'
CFG=ocio.Config.CreateFromBuiltinConfig(CONFIG)
SPACES={'srgb':'sRGB Encoded Rec.709 (sRGB)','gamma24':'Gamma 2.4 Encoded Rec.709','linear709':'Linear Rec.709 (sRGB)'}
Y=np.array([.272229,.674082,.053689],np.float32)
LIMITS={'exposure':1.5,'warmth':.35,'saturation':.5,'contrast':.3}

def check(ok,msg):
    if not ok: raise ValueError(msg)

def convert(rgb,src,dst):
    out=np.array(rgb,dtype=np.float32,order='C',copy=True)
    CFG.getProcessor(src,dst).getDefaultCPUProcessor().applyRGB(out)
    check(np.isfinite(out).all(),'Invalid color transform')
    return out

def decode(path,frame,space):
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(path)]))['streams'][0]
    w,h=meta['width'],meta['height']
    check(0<=frame<600 and w*h<=4096*2160,'Choose F0–599 up to 4K')
    check(meta.get('color_transfer') not in ('smpte2084','arib-std-b67') and meta.get('color_primaries') not in ('bt2020','smpte432','smpte431'),'SDR Rec.709 inputs only')
    raw=sp.check_output(['ffmpeg','-v','error','-xerror','-noautorotate','-i',str(path),'-map','0:v:0','-vf',f'select=eq(n\\,{frame}),scale=in_color_matrix=bt709:out_range=full','-frames:v','1','-fps_mode','passthrough','-pix_fmt','rgb48le','-f','rawvideo','-'],timeout=90)
    check(len(raw)==6*w*h,'Frame unavailable')
    return convert(np.frombuffer(raw,'<u2').reshape(h,w,3).astype(np.float32)/65535,SPACES[space],'ACEScg')

def measure(rgb):
    lum=rgb@Y
    average=max(float(lum.mean()),1e-6)
    r,g,b=rgb.mean(axis=(0,1),dtype=np.float64)/average
    display=convert(rgb,'ACEScg',SPACES['srgb'])
    return dict(ev=math.log2(average/.18),balance=float(r-b),
                contrast=float(lum.std())/average,saturation=float(np.ptp(rgb,axis=2).mean())/average,
                clipped=int(((display<0)|(display>1)).any(axis=2).sum()))

def score(m,ref):
    return sum(w*abs(m[k]-ref[k]) for k,w in zip(('ev','balance','contrast','saturation'),(1,.6,.4,.5)))

def adjust(base,changes):
    check(type(changes)==list and 1<=len(changes)<=3,'Choose 1–3 changes')
    out=base.copy()
    seen=set()
    for c in changes:
        check(isinstance(c,dict),'Each change must be a JSON object')
        check(c.get('target')=='inside','Set target to "inside". Outside pixels are locked.')
        check({'control','value'} <= set(c) <= {'target','control','value','reason'},'Supply target, control and value. Only reason is optional.')
        k,v=c['control'],c['value']
        check(isinstance(k,str) and k in LIMITS,'Use exposure, warmth, saturation or contrast')
        check(k not in seen,'Use each control once per trial')
        check(type(v) in (float,int) and abs(v)<=LIMITS[k],f'{k} must be a number within +/-{LIMITS[k]}')
        if 'reason' in c:
            check(isinstance(c['reason'],str) and 0<len(c['reason'].strip())<=240,'Omit reason or use 1–240 characters')
        seen.add(k)
        if k=='exposure':out*=2**v
        if k=='warmth':out*=[2**v,1,2**-v]
        if k=='contrast':out[:]=.18+(out-.18)*(1+v)
        if k=='saturation':out+=v*(out-(out@Y)[...,None])
    return out

def trial(base,ref,changes):
    out=adjust(base,changes)
    before,after,target=map(measure,(base,out,ref))
    why='More out-of-range preview pixels' if after['clipped']>before['clipped'] else 'No score improvement' if score(after,target)>=score(before,target)-1e-6 else ''
    return out,why

def write(path,base,ref,out,mask):
    check(np.array_equal(base[~mask],out[~mask]),'Protected pixels changed')
    data={'RGB':out,'Source':base,'Reference':ref,'Delta':out-base,'Matte':mask.astype(np.float32)}
    chroma=(.713,.293,.165,.830,.128,.044,.32168,.33767)
    exr.File({'chromaticities':chroma,'workingSpace':'ACEScg','ocioConfig':CONFIG},dict(data)).write(str(path))
    read=exr.File(str(path)).channels()
    for key,value in data.items():
        check(np.array_equal(read[key].pixels,value),'EXR mismatch '+key)
    return sha(path)

def preview(path,image):
    rgb=convert(image,'ACEScg',SPACES['srgb'])
    if rgb.shape[1]>1440:rgb=cv.resize(rgb,(1440,round(rgb.shape[0]*1440/rgb.shape[1])),interpolation=cv.INTER_AREA)
    check(cv.imwrite(str(path),np.rint(np.clip(rgb[:,:,::-1],0,1)*255).astype('uint8')),'Preview failed')

def brief(s):
    prefix=shlex.quote(str(Path(__file__).resolve().with_name("go")))+" "+s['id']+" color "
    grade=s.get("grade")
    if not grade or grade.get("review"):
        return dict(current=grade,task="Stop here. This match is closed or has not been set up.")
    request=grade.get('sequence_request')
    extra={}
    if grade.get('sequence'):
        return dict(current=grade,review_command=prefix+"review "+grade['run']+" 'ENGLISH_REVIEW'",
            task='The sequence already exists. Inspect the measurements and record only the recommendation. Do not render again or claim visual approval.')
    if request:
        extra['sequence_command']=prefix+'sequence '+grade['run']+' '+request
        extra['sequence_task']='After choosing a retained grade, before review, decide whether to render the requested sequence once. Replace the hero run in sequence_command with the latest retained run. Inspect results, cite frame range and residual exposure variation in your review. Skip if unsafe. If it fails, report failure. Use the hero run for review.'
    return dict(current=grade,limits=LIMITS,**extra,
        command_prefix=prefix,
        trial_command=prefix+"try "+grade["run"]+" 'JSON_ARRAY'",
        review_command=prefix+"review "+grade["run"]+" 'ENGLISH_REVIEW'",units='Signed deltas. Exposure in stops. Positive warmth raises red and lowers blue. Contrast pivots at 0.18. Saturation and contrast use 1 + delta.',
        task='Execute the absolute commands directly. Never search for go or change directories. Replace JSON_ARRAY with 1–3 distinct changes. Each object requires target "inside", control and a numeric value. A short reason is optional. Use the run returned by each trial for the next command, including after rollback. Lower weighted distance wins only if preview clipping does not increase. At most 3 trials total. Replace ENGLISH_REVIEW with a recommendation citing IDs, frame, score, clipping and visual checks. No approval or visual claims.',
        example=[dict(target='inside',control='exposure',value=.1,reason='Explain using measured exposure')])

def run(s,args,folder,verified,editor,tick=lambda title:None):
    op,*p=args
    assets={**s['assets'],**s.get('finish_media',{})}
    if op=='start':
        check(editor and len(p) in (9,12),'Set inputs on the color desk')
        src,ref,a,b,*numbers=p
        frame,x,y,w,h=map(int,numbers[:5])
        check(src!=ref and a in SPACES and b in SPACES,'Select two versions and declare their encodings')
        base,target=[decode(verified(assets[i]),frame,e) for i,e in [(src,a),(ref,b)]]
        H,W=base.shape[:2]
        check(base.shape==target.shape and min(x,y)>=0 and min(w,h)>=4 and x+w<=W and y+h<=H and w*h<W*H,'Check matching rasters and region bounds. Leave protected pixels.')
        mask=np.zeros((H,W),bool);mask[y:y+h,x:x+w]=True
        g=dict(source=src,reference=ref,space=[a,b],sha=[assets[i]['sha'] for i in (src,ref)],frame=frame,rect=[x,y,w,h],size=[W,H],history=[],config=CONFIG,clearance=False)
        if len(numbers)==8:
            n,mode,method=numbers[5:]
            check(3<=int(n)<=120 and frame+int(n)<=600 and mode in ('fixed','track') and method in ('stable','grade'),'Check sequence settings')
            g['sequence_request']=f'{int(n)} {mode} {method}'
        out=base
    else:
        g=s['grade']
        recovery=op=='recover'
        if recovery:
            check(len(p)==1 and g.get('sequence_request') and not g.get('sequence'),'Choose a failed sequence without an export')
            failed=p[0]
            p=[g['run'],*g['sequence_request'].split()]
            check(any(e['run']==failed and e['phase']=='error' and e['operation']=='color'
                      and e['inputs']==['sequence',*p] and '[Errno 18]' in e['event']
                      for e in s.get('events',[])), 'No matching failed cross-device export')
        else:
            check(p[0]==g['run'] and 'review' not in g,'Refresh the color brief or start another match')
        if op=='sequence' or recovery:
            import color_sequence
            check(g.get('sequence_request')==' '.join(p[1:]) and not g.get('sequence'),'Use the operator sequence settings once')
            check(sha(folder.parent/g['run']/'match.exr')==g['exr_sha'],'Changed EXR')
            result=color_sequence.render(g,assets,verified,folder,p,tick)
            if recovery:
                result['recovered_from']=failed
                result['decision']='needs_review'
            g['sequence']=result
            return result
        check(len(p)==2,'Supply one quoted argument')
        f=folder.parent/g['run']/'match.exr'
        check(sha(f)==g['exr_sha'],'Changed EXR')
        if op=='review':
            check(20<=len(p[1])<=2400,'Provide a short recommendation')
            g['review']=p[1];g['decision']='needs_review'
            return g
        check(op=='try' and not g.get('sequence') and len(g['history'])<3,'Maximum three trials per match')
        read=exr.File(str(f)).channels()
        base,target,out=[read[k].pixels for k in ('Source','Reference','RGB')]
        mask=read['Matte'].pixels.astype(bool)
        x,y,w,h=g['rect']
        region=np.s_[y:y+h,x:x+w]
        changes=json.loads(p[1])
        proposal,why=trial(out[region],target[region],changes)
        record=dict(trial=folder.name,from_run=g['run'],changes=changes,score=score(measure(proposal),g['target']),clipped=measure(proposal)['clipped'],outcome=why or 'Retained')
        if why:
            g['history'].append(record)
            return g
        out=out.copy()
        out[region]=proposal
        g=dict(g,history=g['history']+[record])
    region=np.s_[y:y+h,x:x+w]
    for name,img in [('source',base),('reference',target),('result',out)]:
        preview(folder/(name+'.png'),img)
    m,t=measure(out[region]),measure(target[region])
    g.update(run=folder.name,current=m,target=t,score=score(m,t),protected=int((~mask).sum()),exr_sha=write(folder/'match.exr',base,target,out,mask))
    g.setdefault('initial',g['score'])
    s['grade']=g
    return g
