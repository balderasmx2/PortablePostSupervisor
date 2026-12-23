"""Apply a retained grade to aligned SDR frames and audit the temporal result."""
from fractions import Fraction
import json, shutil, subprocess as sp, tempfile, zipfile
from pathlib import Path
import cv2 as cv
import numpy as np
import colorlab as c

def decode(path, dest, start, count, size):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-read_intervals','%+#650','-show_entries','stream=avg_frame_rate,width,height:frame=best_effort_timestamp_time',
        '-of','json',str(path)],timeout=45))
    meta=info['streams'][0]
    fps=Fraction(meta['avg_frame_rate'])
    times=[float(f['best_effort_timestamp_time']) for f in info['frames'][start:start+count]]
    c.check(1<=fps<=120 and [meta['width'],meta['height']]==size and len(times)==count
            and np.max(abs(np.diff(times)-1/float(fps)))<=.0011,'Need available constant-rate frames at the registered size')
    sp.run(['ffmpeg','-v','error','-xerror','-noautorotate','-i',str(path),'-map','0:v:0',
        '-vf',f'trim=start_frame={start}:end_frame={start+count},scale=in_color_matrix=bt709:out_range=full',
        '-frames:v',str(count),'-fps_mode','passthrough','-pix_fmt','rgb48le','-f','rawvideo',str(dest)],check=True,timeout=180)
    w,h=size
    c.check(dest.stat().st_size==6*w*h*count,'Incomplete frame decode')
    return np.memmap(dest,'<u2',mode='r',shape=(count,h,w,3)),fps,times

def locate(gray,template,x,y):
    h,w=template.shape
    x0,y0=max(0,x-48),max(0,y-48)
    window=gray[y0:y+h+48,x0:x+w+48]
    c.check(min(w,h)>=12 and template.std()>2,'Insufficient texture for tracking')
    corr=cv.matchTemplate(window,template,cv.TM_CCOEFF_NORMED)
    _,best,_,(u,v)=cv.minMaxLoc(corr)
    corr[max(0,v-5):v+6,max(0,u-5):u+6]=-1
    c.check(best>=.8 and best-corr.max()>.035,'Lost or ambiguous track')
    return x0+u,y0+v,best

def flicker(values):
    steps=np.diff(values)
    return dict(rms_ev=float(np.sqrt(np.mean(steps**2))),peak_ev=float(np.max(abs(steps))))

def render(g,assets,verified,folder,args,tick):
    c.check(len(args)==4 and args[0]==g['run'],'Supply current run, count, track|fixed and stable|grade')
    _,number,mode,method=args
    count,start=int(number),g['frame']
    W,H=g['size']
    x,y,w,h=g['rect']
    c.check(3<=count<=120 and count+start<=600 and mode in ('track','fixed') and method in ('grade','stable'),'Use 3–120 aligned frames within F0–599, track|fixed and stable|grade')
    c.check(W*H*count<=130_000_000 and shutil.disk_usage(folder).free>W*H*count*85+100_000_000,'Reduce range or free disk space')
    ids=[g['source'],g['reference']]
    paths=[verified(assets[k]) for k in ids]
    c.check(g['sha']==[assets[k]['sha'] for k in ids],'Source registration changed')
    recipe=[t['changes'] for t in g['history'] if t['outcome']=='Retained']
    c.check(recipe,'Retain a trial first')
    rows=[]
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        d=Path(tmp)
        (src,fps,ts),(ref,other,tr)=[decode(p,d/str(i),start,count,g['size']) for i,p in enumerate(paths)]
        c.check(fps==other,'Frame rates differ')
        for i in range(count):
            if i==0:tick("Measuring frame pairs")
            if mode=='track':
                gray=cv.cvtColor((src[i]>>8).astype('uint8'),cv.COLOR_RGB2GRAY)
                if i==0:template=gray[y:y+h,x:x+w].copy()
                try:x,y,confidence=locate(gray,template,x,y)
                except ValueError as error:raise ValueError(f'F{start+i} · {error}') from error
                c.check(i or [x,y]==g['rect'][:2],'Seed mismatch')
            else:confidence=None
            roi=np.s_[y:y+h,x:x+w]
            a,b=[c.convert(arr[i][roi].astype('f')/65535,c.SPACES[enc],'ACEScg') for arr,enc in zip((src,ref),g['space'])]
            for changes in recipe:a=c.adjust(a,changes)
            rows.append(dict(frame=start+i,source_s=ts[i],reference_s=tr[i],rect=[x,y,w,h],correlation=confidence,
                             residual_ev=c.measure(a)['ev']-c.measure(b)['ev']))
        residual=[r['residual_ev'] for r in rows]
        # Smooth only the exposure error relative to the same-frame reference.
        trend=np.median(np.lib.stride_tricks.sliding_window_view(np.pad(residual,2,mode='edge'),5),axis=1)
        # The run is unique and stays private until all checks pass and state commits.
        archive=folder/'sequence.zip'
        with zipfile.ZipFile(archive,'x') as bundle:
            for i,r in enumerate(rows):
                if i%12==0:tick(f"Verifying EXR {i+1} of {count}")
                x,y,w,h=r['rect']
                roi=np.s_[y:y+h,x:x+w]
                a,b=[c.convert(arr[i].astype('f')/65535,c.SPACES[enc],'ACEScg') for arr,enc in zip((src,ref),g['space'])]
                out=a.copy()
                for changes in recipe:out[roi]=c.adjust(out[roi],changes)
                trim=float(np.clip(trend[i]-residual[i],-.25,.25)) if method=='stable' else 0.
                out[roi]*=2**trim
                m,n,t=map(c.measure,(a[roi],out[roi],b[roi]))
                r.update(trim_ev=trim,before=c.score(m,t),after=c.score(n,t),before_ev=m['ev']-t['ev'],after_ev=n['ev']-t['ev'],
                         out_of_range=n['clipped'],original_out_of_range=m['clipped'])
                c.check(n['clipped']<=m['clipped'] and r['after']<=r['before']+1e-6,
                        f"F{r['frame']} · preview range or match worsened. Sequence withheld.")
                mask=np.zeros((H,W),bool);mask[roi]=True
                name=f"F{r['frame']:04d}.exr"
                r['sha']=c.write(d/'frame.exr',a,b,out,mask)
                bundle.write(d/'frame.exr',name)
                def proxy(img):
                    img=cv.resize(img,(480,max(2,round(480*H/W))),interpolation=cv.INTER_AREA)
                    return np.rint(np.clip(c.convert(img,'ACEScg',c.SPACES['srgb']),0,1)*255).astype('uint8')
                pair=np.hstack([proxy(a),proxy(out)])
                cv.rectangle(pair,(480+round(x*480/W),round(y*480/W)),(480+round((x+w)*480/W)-1,round((y+h)*480/W)-1),(120,245,200),1)
                c.check(cv.imwrite(str(d/f'{i:03}.png'),pair[:,:,::-1]),'Preview failed')
            before,graded,after=[flicker([r[key] for r in rows]) for key in ('before_ev','residual_ev','after_ev')]
            c.check(after['rms_ev']<=before['rms_ev']+.002 and after['peak_ev']<=before['peak_ev']+.005,'Exposure variation increased. Sequence withheld.')
            report=dict(run=folder.name,hero=g['run'],source=ids[0],reference=ids[1],sha=g['sha'],start=start,end_exclusive=start+count,
                fps=str(fps),mode=mode,method=method,before=before,graded=graded,after=after,
                mean_before=float(np.mean([r['before'] for r in rows])),mean_after=float(np.mean([r['after'] for r in rows])),
                max_trim=max(abs(r['trim_ev']) for r in rows),protected=g['protected']*count,
                min_corr=min(r['correlation'] for r in rows) if mode=='track' else None,clearance=False)
            c.check(report['mean_after']<report['mean_before']-1e-6,'No sequence improvement')
            bundle.writestr('recipe.json',json.dumps(dict(report,space=g['space'],config=g['config'],changes=recipe,frames=rows),indent=2,allow_nan=False))
        sp.run(['ffmpeg','-v','error','-framerate',str(fps),'-i',str(d/'%03d.png'),'-vf','pad=iw:ceil(ih/2)*2','-c:v','libvpx-vp9','-pix_fmt','yuv420p','-threads','3','-speed','5','-crf','19','-b:v','0',str(folder/'review.webm')],check=True,timeout=180)
        for k in ids:verified(assets[k])
        with zipfile.ZipFile(archive) as saved:
            c.check(len(saved.infolist())==count+1 and saved.testzip() is None,'Sequence ZIP verification failed')
        report['zip_sha']=c.sha(folder/'sequence.zip')
        (folder/'frames.json').write_text(json.dumps(rows,allow_nan=False))
    return report
