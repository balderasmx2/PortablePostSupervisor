"""Local shot finishing. Drawn points are normalized to 0–1000 on the source."""
import csv,json,math,shutil,zipfile,subprocess as sp,hashlib
from pathlib import Path
from fractions import Fraction
import cv2 as cv
import numpy as np
import checks as qc
import conform
from conform import need,sha,describe

HELP=['finish pull T01 8 (CSV and source ranges, 0–120 handles)',
      'finish turnover PULL_RUN (verified individual native ProRes shot archives)',
      'finish render SOURCE TOOL JSON (wire, dust, beauty, reflection, screen, lock, grain, lens). Only use editor-supplied settings. Use vendor inspect SOURCE FX_ID to review.',
      'finish status (shot runs and warnings). No upload or automatic clearance.']

def pull(s,tid,handles,folder,verify,tick):
    handles=int(handles)
    need(0<=handles<=120,'Use 0–120 frames per side')
    cat=conform.catalog(s,verify)
    need(tid in cat['timelines'],'Import an EDL or XML first')
    doc=s['docs'][cat['timelines'][tid]]
    cuts=conform.plan(verify(doc),cat['records'])
    rows=[]
    for c in cuts:
        k=c['source'];m=cat['records'][k]
        a=max(0,c['src_in']-handles);b=min(m['frames'],c['src_out']+handles)
        rate=Fraction(c['rate'])
        start=conform.tc_frames(m['tc'],rate)
        rows.append(dict(shot=f"{tid}_{c['event']*10:04}",**c,source_sha=m['sha'],tc_origin=m['tc_origin'],
                         pull_in=a,pull_out_exclusive=b,first_tc=conform.tc(start+a,rate),last_tc=conform.tc(start+b-1,rate),
                         head=c['src_in']-a,tail=b-c['src_out'],short_head=max(0,handles-c['src_in']),
                         short_tail=max(0,c['src_out']+handles-m['frames'])))
    with (folder/'pull.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    return dict(timeline=tid,edit_sha=doc['sha'],handles=handles,shots=rows)

def turnover(s,key,folder,verify,tick):
    prior=s.get('finish',{}).get(key,{})
    need(prior.get('mode')=='pull','Generate the pull list first')
    plan=pull(s,prior['timeline'],prior['handles'],folder,verify,tick)
    need(all(v==prior[k] for k,v in plan.items()),'Edit changed. Pull again.')
    records=conform.catalog(s,verify)['records']
    total=sum((q['pull_out_exclusive']-q['pull_in'])*records[q['source']]['width']*records[q['source']]['height'] for q in plan['shots'])
    need(shutil.disk_usage(folder).free>total*5+500000000,'Insufficient disk space for turnover')
    packages=[]
    for row in plan['shots']:
        k=row['source'];shot=row['shot'];m=records[k]
        tick('Turnover · '+shot)
        dest=folder/(shot+'.mov')
        asset=conform.render(verify(s['assets'][k]),m,dest,row['pull_in'],row['pull_out_exclusive'],False,shot,native=True)
        z=dest.with_suffix('.zip')
        with zipfile.ZipFile(z,'x') as archive:
            archive.write(dest,dest.name)
            archive.writestr('shot.json',json.dumps(dict(asset=asset,cut=row,case=s['id'],edit_sha=plan['edit_sha'],clearance=False),indent=2))
        with zipfile.ZipFile(z) as archive,archive.open(dest.name) as f:
            need(hashlib.file_digest(f,'sha256').hexdigest()==asset['sha'],'Archive mismatch')
        packages.append(dict(shot=shot,sha=sha(z),frames=asset['frames'],source=k))
    return dict(packages=packages,pull=key)

def get_frame(cap,i):
    ok,im=cap.read();need(ok and im is not None,'Could not decode F'+str(i))
    return im

def geometry(pts):
    a,b=pts
    x,y=np.minimum(a,b);w,h=np.abs(b-a)
    need(min(w,h)>=4,'Select a larger area')
    return int(x),int(y),int(w),int(h)

def lens(p,m,params):
    span=float(np.linalg.norm(p[0]-p[1]))
    sensor,object_width,distance=[float(params[n]) for n in ['sensor','width','distance']]
    need(1<=sensor<=100 and 0<object_width<1e5 and 0<distance<1e6 and span>=8,'Check gate, measurements and endpoints')
    f=span*sensor*distance/(m['width']*object_width)
    need(math.isfinite(f) and 0.1<f<10000,'Implausible lens geometry')
    return dict(focal_mm=round(f,2),hfov_deg=round(math.degrees(2*math.atan(sensor/(2*f))),2),
                warning='Pinhole estimate from measured width, distance and active sensor width. Requires a front-facing reference. No distortion solve.')

def track(old,new,points,i):
    p=points.astype(np.float32)
    q,ok,_=cv.calcOpticalFlowPyrLK(old,new,p,None,winSize=(25,25))
    r,back,_=cv.calcOpticalFlowPyrLK(new,old,q,None,winSize=(25,25))
    need(ok.all() and back.all() and np.max(np.linalg.norm(r-p,axis=1))<1.8,'Tracking uncertain at F'+str(i))
    return q

def noise(im,rect):
    x,y,w,h=geometry(rect)
    patch=cv.cvtColor(im[y:y+h,x:x+w],cv.COLOR_BGR2GRAY).astype(np.float32)
    hi=cv.filter2D(patch,-1,np.float32([[1,-2,1],[-2,4,-2],[1,-2,1]]))/6
    return float(np.median(np.abs(hi))/.67449)

def effect(im,ref,tool,pts,params,ctx,i):
    h,w=im.shape[:2]
    mask=np.zeros((h,w),np.uint8);detail={}
    strength=float(params.get('strength',.75))
    need(0<strength<=1,'Strength must be in (0,1]')
    if tool in ('lock','screen'):
        gray=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
        q=pts.astype(np.float32)
        if tool=='lock' or params.get('track'):
            if 'gray' in ctx:q=track(ctx['gray'],gray,ctx['points'],i)
            ctx.update(gray=gray,points=q)
        need((q>=0).all() and (q[:,0]<w).all() and (q[:,1]<h).all(),'Target left frame at F'+str(i))
        detail['tracked']=q.tolist()
        if tool=='lock':
            delta=pts[0]-q[0]
            need(abs(delta[0])<w*.4 and abs(delta[1])<h*.4,'Excessive lock displacement')
            return cv.warpAffine(im,np.float32([[1,0,delta[0]],[0,1,delta[1]]]),(w,h),borderMode=cv.BORDER_REFLECT_101),mask,detail
        need(cv.isContourConvex(q) and cv.contourArea(q,oriented=True)>60,'Use clockwise screen corners from top left')
        rh,rw=ref.shape[:2]
        mat=cv.getPerspectiveTransform(np.float32([[0,0],[rw-1,0],[rw-1,rh-1],[0,rh-1]]),q)
        result=cv.warpPerspective(ref,mat,(w,h),borderMode=cv.BORDER_REPLICATE)
        cv.fillConvexPoly(mask,np.rint(q).astype(np.int32),255,cv.LINE_AA)
    elif tool in ('wire','dust'):
        radius=int(params.get('radius',5));need(1<=radius<=100,'Use a 1–100 px brush radius')
        if tool=='wire':
            need(len(pts)>1,'Mark the wire')
            cv.polylines(mask,[pts],False,255,2*radius)
        else:
            for point in pts:cv.circle(mask,tuple(point),radius,255,-1)
        need(0<cv.countNonZero(mask)<w*h*.25,'Mask covers too much of the frame')
        result=cv.inpaint(im,mask,3,cv.INPAINT_TELEA)
    elif tool=='grain':
        a,b=noise(im,pts),noise(ref,pts)
        need(b>a+.05,'Reference patch has no additional measurable grain at F'+str(i))
        sigma=math.sqrt(b*b-a*a)
        need(sigma<=32,'Use flat reference patches')
        detail.update(source_noise=a,reference_noise=b,added_sigma=sigma*strength)
        noise_layer=np.random.default_rng(i).normal(0,sigma,(h,w,1))
        result=np.clip(im+noise_layer,0,255).astype('uint8')
        mask.fill(255)
    else:
        x,y,bw,bh=geometry(pts)
        cv.ellipse(mask,(x+bw//2,y+bh//2),(bw//2,bh//2),0,0,360,255,-1)
        mask=cv.GaussianBlur(mask,(0,0),max(1,min(bw,bh)/15))
        if tool=='beauty':result=cv.bilateralFilter(im,9,42,8)
        elif tool=='reflection':result=ref
        else:raise ValueError('Unknown effect')
    a=mask[:,:,None].astype(np.float32)*(strength/255)
    return np.rint(im*(1-a)+result*a).astype('uint8'),mask,detail

def render(s,k,tool,options,folder,tick,verify):
    params=json.loads(options)
    need(isinstance(params,dict) and tool in ('wire','dust','beauty','reflection','screen','lock','grain','lens'),'Choose an effect')
    assets={**s['assets'],**s.get('finish_media',{})}
    def source(key):
        x=assets[key];p=verify(x)
        return p,describe(key,x,p)
    p,m=source(k);w,h,n=m['width'],m['height'],m['frames']
    need(n<=600 and w*h<=4096*2160,'Use a short shot up to 600 frames and 4K')
    coords=params['points']
    need(0<len(coords)<=100 and all(len(a)==2 and all(type(v) in (float,int) and 0<=v<=1000 for v in a) for a in coords),'Invalid points')
    pts=np.rint(np.float64(coords)*[(w-1)/1000,(h-1)/1000]).astype(np.int32)
    if tool not in ('dust','wire'):need(len(pts)==dict(screen=4,lock=1).get(tool,2),'Wrong number of points')
    start=int(params.get('first',0));end=int(params.get('last',n-1))
    need(0<=start<=end<n,'Check inclusive frame range')
    info=dict(source=k,source_sha=m['sha'],tool=tool,settings=params,first=start,last=end,rate=m['rate'],frames=n)
    if tool=='lens':return dict(info,**lens(pts,m,params))
    ref=None
    if tool in ('screen','reflection','grain'):
        key=params.get('reference');need(key!=k,'Choose a different reference')
        ref,meta=source(key)
        match=['frames','rate']+(['width','height'] if tool!='screen' else [])
        need(all(m[j]==meta[j] for j in match),'Reference dimensions or timing mismatch')
        if tool=='reflection':need(meta['tc']==m['tc'],'Clean plate timecode differs')
        info.update(reference=key,reference_sha=meta['sha'])
    for old in reversed(list(s.get('finish',{}).values())):
        if old.get('output') and all(old.get(a)==v for a,v in info.items()):
            verify(assets[old['output']])
            layers=folder.parent/old['id']/'layers.zip'
            need(layers.is_file() and not layers.is_symlink() and sha(layers)==old['layers_sha'],'Previous layer archive changed. Start a fresh case.')
            return dict(old,reused=True,rendered_now=False)
    need(shutil.disk_usage(folder).free>n*w*h*4+200000000,'Insufficient space')
    out=folder/'candidate.mov'
    cmd=['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pixel_format','bgr24','-video_size',f'{w}x{h}','-framerate',m['rate'],'-i','pipe:0','-i',str(p),'-map','0:v','-map','1:a?','-map_metadata','-1','-map_chapters','-1','-c:v','prores_ks','-profile:v','3','-threads','4','-pix_fmt','yuv422p10le','-c:a','pcm_s24le','-timecode',m['tc'],str(out)]
    caps=[cv.VideoCapture(str(f)) for f in [p,ref] if f];details=[];ctx={}
    tick('Rendering '+tool+' · '+k)
    try:
        with sp.Popen(cmd,stdin=sp.PIPE) as proc,zipfile.ZipFile(folder/'layers.zip','x') as pack:
            try:
                for i in range(n):
                    im=get_frame(caps[0],i);other=get_frame(caps[1],i) if ref else None
                    if start<=i<=end:
                        im,mask,d=effect(im,other,tool,pts,params,ctx,i)
                        details.append(dict(frame=i,**d))
                        if tool not in ('lock','grain'):
                            ok,png=cv.imencode('.png',mask);need(ok,'Mask export failed')
                            pack.writestr(f'masks/{i:05}.png',png.tobytes())
                    proc.stdin.write(im.tobytes())
            finally:proc.stdin.close()
            pack.write(Path(__file__).with_name('import-shot.jsx'),'import-shot.jsx')
            pack.writestr('recipe.json',json.dumps(dict(info,track=details),indent=2))
        need(proc.returncode==0,'Encode failed')
    finally:
        for cap in caps:cap.release()
    verify(assets[k])
    if ref:verify(assets[key])
    ident='FX%03d'%(1+len(s.get('finish_media',{})))
    name=k+'_'+ident+'_'+tool+'.mov'
    record=dict(name=name,path=str(out),sha=sha(out),origin=k,run=folder.name)
    check=describe(ident,record,out)
    need(all(m[j]==check[j] for j in ('frames','rate','width','height','audio','tc')),'Candidate verification failed')
    (folder/'command.json').write_text(json.dumps(cmd))
    s.setdefault('finish_media',{})[ident]=record
    warnings=dict(lock='Translation only. Check reflected borders and tracking.',grain='Adds synthetic monochrome noise. Use flat patches.',screen='Check perspective, occlusion and corner drift.',reflection='Requires an aligned, reflection-free plate.')
    return dict(info,output=ident,output_sha=record['sha'],layers_sha=sha(folder/'layers.zip'),warning=warnings.get(tool,'Fixed image-space mask. Check motion, edges and flicker.'))

def run(s,params,folder,tick,verify):
    mode,*args=params
    fn={'render':render,'turnover':turnover,'pull':pull}[mode]
    info=fn(s,*args,folder=folder,tick=tick,verify=verify)
    if info.get('reused'):return info
    if info.get('output'):info.update(rendered_now=True,reused=False)
    info.update(id=folder.name,mode=mode,clearance=False,decision='needs_review')
    if mode=='pull':info['csv_sha']=sha(folder/'pull.csv')
    s.setdefault('finish',{})[folder.name]=info
    return info
