"""Picture-only, same-index offline assembly and rough compositing."""
from pathlib import Path
import json,zipfile,subprocess as sp,re
import cv2 as cv
import numpy as np
import checks as qc
from conform import describe,need,sha
from stageplan import validate,report

HELP=['slap pass V01 or slap pass edit (last validated conform plan, straight cuts)',
      'slap prep V01 V02 V03 V04 36 (performance, clean, background, grayscale matte, hero index. Use - for clean or matte, provide at least one). Picture only. Inspect warnings. Never certify performance or claim an AI render.',
      'slap status (latest bundles, IDs and frame ranges)']

def attach(s,run):
    root=Path.home()/'Projects/PortableCreativeStudio/runs'
    files=[p for p in root.glob('st-*/blocking.json') if re.fullmatch('st-[a-f0-9]{10}',p.parent.name)
           and p.is_file() and not p.is_symlink() and not p.parent.is_symlink()]
    need(files,'Save a plan in Creative Studio first.')
    p=max(files,key=lambda f:f.stat().st_mtime_ns)
    need(p.stat().st_size<16384,'Plan exceeds size limit')
    plan=validate(json.loads(p.read_text()))
    f=run/'blocking.json';f.write_text(json.dumps(plan))
    entry=dict(name=plan['shot'],id=p.parent.name,sha=sha(f),path=str(f))
    s['docs']['stage']=entry
    return dict(id=entry['id'],shot=plan['shot'])

def run(s,args,folder,tick,verify):
    mode,*ids=args
    need(mode in ('pass','prep'),'Choose pass or prep')
    records={};paths={}
    def register(k):
        if k in records:return
        need(k in s['assets'],'Choose a registered clip')
        x=s['assets'][k];paths[k]=verify(x)
        records[k]=describe(k,x,paths[k])
    notes=['SDR picture proxy only. Verify actor edges, feet, eyelines, shadows, lighting and sync before remix.']
    plan=s['docs'].get('stage')
    if plan:
        f=verify(plan);stage=validate(json.loads(f.read_text()))
        (folder/'blocking.json').write_bytes(f.read_bytes())
        (folder/'camera-report.md').write_text(report(stage))
        notes.append('Blocking is a planning reference. Confirm measured distances and camera motion.')
    else:notes.append('No camera report attached.')
    tick('Checking registered sources and timing')
    if mode=='pass' and ids==['edit']:
        edit=s.get('conform',{}).get('plan',{}).get('data')
        need(edit,'Validate the edit in Agentic Conform first.')
        cuts=edit['cuts']
        for c in cuts:register(c['source'])
        main=cuts[0]['source'];hero=0
    else:
        need(len(ids)==(5 if mode=='prep' else 1),'Check arguments')
        main=ids[0];register(main)
        cuts=[dict(source=main,src_in=0,src_out=records[main]['frames'])]
        hero=int(ids[-1]) if mode=='prep' else 0
    info=records[main]
    n=sum(c['src_out']-c['src_in'] for c in cuts)
    need(0<=hero<n<=600,'Choose a valid hero and up to 600 output frames')
    if mode=='prep':
        _,clean,bg,matte,_=ids
        active=[k for k in ids[:4] if k!='-']
        need(bg!='-' and (clean!='-' or matte!='-') and len(active)==len(set(active)),'Use distinct clips. Provide background plus matte or clean plate.')
        for k in active:register(k)
        notes.append('Synthetic contact shadow for placement only. Confirm same-index registration.')
        if matte=='-':notes.append('Difference estimate for locked camera only. Marks, shadows or camera movement can leak into the mask.')
    for k,x in records.items():
        need(all(x[a]==info[a] for a in ('width','height','rate')),'Raster or rate mismatch '+k)
        if mode=='prep':
            need(x['frames']==n and x['tc']==info['tc'] and x['tc_origin']==info['tc_origin'] and abs(qc.pts(paths[k])[0]-qc.pts(paths[main])[0])<.00005,'Timing mismatch '+k)
    scale=min(1,1280/info['width'],720/info['height'])
    w,h=[int(info[a]*scale/2)*2 for a in ('width','height')]
    out=folder/('slap-'+mode+'.mp4')
    cmd=['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',info['rate'],'-i','pipe:0','-c:v','libx264','-threads','4','-pix_fmt','yuv420p','-crf','15',str(out)]
    def frame(cap):
        ok,img=cap.read();need(ok,'Incomplete decode')
        return cv.resize(img,(w,h),interpolation=cv.INTER_AREA)
    def png(z,name,img):
        ok,buf=cv.imencode('.png',img);need(ok,'PNG encode failed')
        z.writestr(name,buf.tobytes())
    tick('Building rough cut' if mode=='pass' else 'Compositing · preserve performance')
    data=dict(mode=mode,frames=n,rate=info['rate'],hero=hero,sources=records,cuts=cuts,range_end_exclusive=True,notes=notes,clearance=False,
              stage=plan and plan['id'],raster=[w,h],roles=ids[:4],rendered_now=True)
    caps={};i=0
    with zipfile.ZipFile(folder/'bundle.zip','x') as z:
        with sp.Popen(cmd,stdin=sp.PIPE) as enc:
            try:
                if mode=='prep':
                    caps={k:cv.VideoCapture(str(p)) for k,p in paths.items()}
                    data['mask']='supplied' if matte!='-' else 'estimated'
                    data['check_mask_frames']=[]
                for cut in cuts:
                    k=cut['source']
                    if mode=='pass':
                        if k in caps:caps[k].release()
                        caps[k]=cv.VideoCapture(str(paths[k]))
                        for _ in range(cut['src_in']):need(caps[k].grab(),'Cannot reach edit in')
                    for _ in range(cut['src_in'],cut['src_out']):
                        src=frame(caps[k]);image=src
                        if mode=='prep':
                            back=frame(caps[bg])
                            if clean!='-':base=frame(caps[clean])
                            if matte!='-':
                                m=frame(caps[matte])
                                need(np.mean(np.ptp(m,axis=2))<3,'Supply a grayscale white-on-black matte')
                                mask=cv.cvtColor(m,cv.COLOR_BGR2GRAY)
                            else:
                                diff=cv.absdiff(base,src).max(2)
                                mask=cv.GaussianBlur(cv.morphologyEx((diff>35).astype('uint8')*255,cv.MORPH_CLOSE,np.ones((5,5),'uint8')),(5,5),0)
                            box=cv.boundingRect((mask>127).astype('uint8'))
                            x,y,bw,bh=box
                            if not bw or mask.mean()>195:data['check_mask_frames'].append(i)
                            shadow=np.zeros((h,w),np.uint8)
                            if bw and y+bh<h-1:cv.ellipse(shadow,(x+bw//2,y+bh),(max(1,bw//2),max(1,h//70)),0,0,360,65,-1)
                            a=mask[:,:,None]/np.float32(255)
                            shade=cv.GaussianBlur(shadow,(0,0),max(1,h/100))[:,:,None]/np.float32(255)
                            image=np.rint(src*a+back*(1-shade)*(1-a)).astype('uint8')
                            png(z,f'actor/{i:05}.png',np.dstack((src,mask)))
                            png(z,f'inverse/{i:05}.png',255-mask)
                            if i==hero:
                                png(z,'performance.png',src);png(z,'background.png',back)
                                if clean!='-':png(z,'clean.png',base)
                        if i==hero:need(cv.imwrite(str(folder/'hero.png'),image),'Hero encode failed')
                        enc.stdin.write(image.tobytes());i+=1
            finally:
                for cap in caps.values():cap.release()
                enc.stdin.close()
        need(enc.returncode==0 and i==n and len(qc.pts(out))==n,'Failed render check')
        if mode=='prep':
            need(len(data['check_mask_frames'])<n,'No usable mask. Check roles.')
            if data['check_mask_frames']:notes.append('Manual mask check needed at flagged frames.')
            (folder/'remix.txt').write_text('Use hero.png as layout reference. Preserve the original face, expression, body, gesture and frame timing. Modify only the environment through the inverse matte. Match lens, lighting and floor contact. Review edges and re-composite original performance locally. No automatic clearance.')
        for k in records:verify(s['assets'][k])
        qc.proxy(out,folder/'view.webm')
        z.writestr('manifest.json',json.dumps(data,indent=2))
        for f in [out,*[folder/name for name in ('hero.png','remix.txt','blocking.json','camera-report.md')]]:
            if f.exists():z.write(f,f.name)
    data['zip_sha']=sha(folder/'bundle.zip')
    return data
