"""Local vendor review. Display transforms never enter the measurements."""
import json, datetime, re, csv, io, zipfile
from fractions import Fraction
from pathlib import Path
import numpy as np
import cv2 as cv
from conform import need,describe
from align import sha
HELP=['vendor mask RUN_ID (measure outside the actual screen matte for its original comparison)',
      'vendor inspect PLATE VERSION [x y w h] (optional expected rectangle in thousandths of frame, up to 600 frames, same-index RGB screen)',
      'vendor status (reviewed pairs, notes, approved scope, revision IDs)',
      'vendor advise RUN_ID "English risks, ranges and follow-ups" (advisory only, never approval)']

def box(coords):
    x,y,w,h=map(int,coords)
    need(0<=x<x+w<=1000 and 0<=y<y+h<=1000,'Invalid expected area')
    return [x,y,w,h]

def ranges(seq):
    out=[]
    for f in seq:
        if not out or f>out[-1][1]+1:out.append([f,f])
        else:out[-1][1]=f
    return out

def counts(rows):
    result={}
    for label,field in [('outside_total','outside'),('largest_connected','largest')]:
        value=max(r[field] for r in rows)
        result[label]=dict(pixels=value,frames=[r['frame'] for r in rows if r[field]==value] if value else [])
    return result

def measured(z):
    result=counts(z['signals'])
    if z['roi']:
        x,y,w,h=z['roi']
        result['rectangle_thousandths']=dict(left=x,top=y,right=x+w,bottom=y+h)
    result['peak_definition']='First frame tied for largest connected cluster, not total pixel count. Inclusive finding ranges.'
    result['minimum_cluster_px']=max(12,(z['media'][0]['width']*z['media'][0]['height']+9999)//10000)
    return result

def check_matte(s,z,folder,verify):
    v=s['finish_media'][z['version']]
    item=s['finish'][v['run']]
    need(item['source']==z['plate'] and item['tool']=='screen','Compare screen candidate with its immediate parent')
    archive=folder.parent/v['run']/'layers.zip'
    need(not archive.is_symlink() and sha(archive)==item['layers_sha'],'Invalid layer archive')
    paths=[verify(s['assets'][i]) for i in (z['plate'],z['version'])]
    check=measured(z)
    caps=[cv.VideoCapture(str(path)) for path in paths]
    rows=[];outside_roi=0
    try:
        with zipfile.ZipFile(archive) as pack:
            for i in range(z['frames']):
                a,b=[cap.read()[1] for cap in caps]
                need(a is not None and b is not None and a.shape==b.shape,'Frame decode mismatch')
                h,w=a.shape[:2]
                mask=np.zeros((h,w),np.uint8)
                if item['first']<=i<=item['last']:
                    mask=cv.imdecode(np.frombuffer(pack.read(f'masks/{i:05}.png'),np.uint8),cv.IMREAD_GRAYSCALE)
                    need(mask is not None and mask.shape==(h,w) and mask.any(),'Missing or invalid screen matte')
                if z['roi']:
                    x,y,rw,rh=z['roi']
                    inside=mask[y*h//1000:((y+rh)*h+999)//1000,x*w//1000:((x+rw)*w+999)//1000]
                    outside_roi+=cv.countNonZero(mask)-cv.countNonZero(inside)
                delta=((cv.absdiff(a,b).max(axis=2)>=30)&(mask==0)).astype('uint8')
                n,_,stats,_=cv.connectedComponentsWithStats(delta)
                rows.append(dict(frame=i,outside=cv.countNonZero(delta),largest=int(stats[1:,4].max()) if n>1 else 0))
    finally:
        for cap in caps:cap.release()
    result=dict(**counts(rows),frames_checked=len(rows),matte_pixels_beyond_rectangle=outside_roi if z['roi'] else None,
                ranges=ranges(r['frame'] for r in rows if r['largest']>=check['minimum_cluster_px']),
                scope='Outside nonzero rendered matte, raw 8-bit RGB channel difference >=30. No judgment of intent.')
    (folder/'mask-counts.json').write_text(json.dumps(rows))
    return result

def summary(z):
    return dict({k:v for k,v in z.items() if k!='signals'},measurements=measured(z))

def scan(s,params,run,tick,verify):
    if len(params)==1:
        item=s.get('finish_media',{}).get(params[0])
        need(item,'Specify both PLATE and VERSION, or one FX output ID')
        params=[item['origin'],params[0]]
    need(len(params) in (2,6),'Use PLATE VERSION and optionally x y width height')
    a,b,*coords=params
    need(a!=b and a in s['assets'] and b in s['assets'],'Choose two different sources')
    roi=box(coords) if coords else None
    paths=[];meta=[]
    for k in (a,b):
        x=s['assets'][k];p=verify(x)
        paths.append(p);meta.append(describe(k,x,p))
    r,t=meta
    need(all(r[key]==t[key] for key in ('frames','rate','width','height','tc')),'Frame count, FPS, raster or start TC differs. Conform first.')
    n=r['frames'];need(0<n<=600,'Choose a shot of 1–600 frames')
    w,h=r['width'],r['height']
    scale=min(1,960/w,540/h);W,H=max(1,round(w*scale)),max(1,round(h*scale))
    allowed=np.zeros((h,w),bool)
    if roi:
        x,y,rw,rh=roi
        allowed[y*h//1000:((y+rh)*h+999)//1000,x*w//1000:((x+rw)*w+999)//1000]=True
    tick('Measuring paired frames · '+a+' / '+b)
    caps=[cv.VideoCapture(str(p)) for p in paths]
    signals=[];prev=None
    try:
        for i in range(n):
            images=[cap.read()[1] for cap in caps]
            need(all(img is not None and img.shape==(h,w,3) for img in images),'Decode failed at F'+str(i))
            diff=cv.absdiff(*images).max(axis=2)
            mask=diff>=30
            outside=(mask & ~allowed).astype('uint8')
            # Reject isolated noise by connected area, retain raw counts too.
            count,_,stats,_=cv.connectedComponentsWithStats(outside)
            area=0;rect=None
            if count>1:
                left,top,width,height,area=map(int,stats[1+np.argmax(stats[1:,4])])
                if area>=max(12,w*h*.0001):rect=[left,top,width,height]
            gray=[cv.cvtColor(im,cv.COLOR_BGR2GRAY) for im in images]
            boil=None
            if prev:
                stable=cv.absdiff(prev[0],gray[0])<=2
                if stable.mean()>.05:boil=round(float(cv.absdiff(prev[1],gray[1])[stable].mean()),3)
            prev=gray
            signals.append(dict(frame=i,inside=int(mask.sum()-int(outside.sum())),outside=int(outside.sum()),box=rect,largest=area,static_change=boil))
            pair=np.hstack([cv.resize(im,(W,H),interpolation=cv.INTER_AREA) for im in images])
            need(cv.imwrite(str(run/f'{i}.png'),pair,[cv.IMWRITE_PNG_COMPRESSION,1]),'Preview failed')
    finally:
        for cap in caps:cap.release()
    for k in (a,b):verify(s['assets'][k])
    flags=[q for q in signals if q['box']]
    return dict(id=run.name,plate=a,version=b,media=meta,roi=roi,width=W,height=H,frames=n,rate=r['rate'],
                signals=signals,ranges=ranges(q['frame'] for q in flags),peak=max(signals,key=lambda q:q['largest']),
                notes=[],approvals=[],history=[],clearance=False,warning='Same-index decoded 8-bit RGB. Unregistered motion, grades and compression can trigger differences. Range ends inclusive. Check original pixels and timing manually.')

def draft(s,z):
    lines=['Subject — Final delivery request / '+z['version']+' / '+z['media'][1]['name'],'',
           'Please supply the final deliverables for the creatively approved version below.',
           'Reviewed version SHA-256 '+z['media'][1]['sha'], 'Review '+z['id']+' · F0–'+str(z['frames']-1)+' · '+z['rate']+' fps','',
           'Registered specification excerpts for confirmation']
    for field,opts in s.get('rules',{}).items():
        if len(opts)==1:lines.append(f"- {field} · {opts[0]['value']} (p. {opts[0]['page']})")
        else:lines.append('- Confirm conflicting values for '+field)
    if not s.get('rules'):lines.append('No specification registered. Confirm technical requirements before sending.')
    return '\n'.join(lines+['','Please confirm handles, color pipeline, mattes, project files and delivery date. Technical QC of final files remains pending.','Local draft only. No delivery authorization.'])

def run(s,args,folder,tick,verify,editor):
    action,*params=args;items=s.setdefault('vendor',{})
    if action=='inspect':
        z=scan(s,params,folder,tick,verify)
        fx=s.get('finish_media',{}).get(z['version'])
        if fx and fx['origin']==z['plate'] and s['finish'][fx['run']]['tool']=='screen':
            z['matte_check']=check_matte(s,z,folder,verify)
        previous=next((r for r in reversed(list(items.values())) if r['plate']==z['plate'] and r['version']==z['version']),None)
        if previous:
            previous['superseded']=z['id']
            previous.pop('draft',None)
            z['notes']=json.loads(json.dumps(previous['notes']))
        z['followups']=[]
        for old in items.values():
            if old['plate']!=z['plate'] or old['version']==z['version'] or old.get('superseded'):continue
            for n in old['notes']:
                if n['resolved']:continue
                i,j=n['start'],n['end']
                def measure(record):
                    return sum(v['outside']+v['inside'] for v in record['signals'][i:j+1])
                z['followups'].append(dict(source=old['version'],note=n['text'],start=i,end=j,
                    prior_pixels=measure(old),current_pixels=measure(z)))
        items[z['id']]=z
        return summary(z)
    key,*values=params
    need(key in items,'Unknown vendor review')
    z=items[key]
    need(not z.get('superseded'),'Use the latest review for this pair')
    for m in z['media']:
        need(s['assets'][m['id']]['sha']==m['sha'],'Version changed')
        verify(s['assets'][m['id']])
    if action=='mask':
        need(z['version'] in s.get('finish_media',{}),'Choose a screen replacement')
        z['matte_check']=check_matte(s,z,folder,verify)
        return summary(z)
    need(editor or action=='advise','Operator only')
    if action=='note':
        first,last,department,priority,text,points=values
        i,j=int(first),int(last)
        need(0<=i<=j<z['frames'] and text.strip() and len(text)<=1400,'Enter a note and valid frame range')
        need(department in ('Comp','Color','Production','Edit') and priority in ('Normal','High','Blocking'),'Check routing')
        pts=json.loads(points)
        need(isinstance(pts,list) and len(pts)<=400 and all(isinstance(p,list) and len(p)==2 and all(type(v) is int and 0<=v<=1000 for v in p) for p in pts),'Invalid drawing')
        z['notes'].append(dict(id=folder.name,start=i,end=j,team=department,priority=priority,text=text,points=pts,resolved=False))
        z['approvals']=[];z.pop('draft',None)
    elif action=='resolve':
        note=next((n for n in z['notes'] if n['id']==values[0]),None)
        need(note is not None,'Unknown note')
        note['resolved']=True
    elif action=='advise':
        need(len(values)==1 and 0<len(values[0].strip())<=4000,'Supply a recommendation')
        z['advice']=values[0]
    elif action=='decision':
        decision,=values
        need(decision in ('Changes requested','Creative','Technical','Client','Request final'),'Unknown decision')
        if decision=='Changes requested':
            z['approvals']=[];z.pop('draft',None)
        else:
            need(not any(not n['resolved'] for n in z['notes']),'Resolve notes before approving')
            if decision=='Request final':
                need('Creative' in z['approvals'],'Record creative approval first')
                if 'delivery' in s['docs']:verify(s['docs']['delivery'])
                z['draft']=draft(s,z)
            elif decision not in z['approvals']:z['approvals'].append(decision)
    else:raise ValueError('Unknown review operation')
    z['history'].append(dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),operation=action,run=folder.name,operator=editor,value=values[0] if action=='decision' else ''))
    return summary(z)

def export(z,folder):
    raw=io.BytesIO()
    with zipfile.ZipFile(raw,'w') as out:
        out.writestr('review.json',json.dumps(z,indent=2))
        if z.get('draft') and not z.get('superseded'):out.writestr('request-final.txt',z['draft'])
        f=io.StringIO();rows=csv.writer(f)
        rows.writerow(['Version','Frame in','Last frame','Seconds','Department','Priority','Resolved','Note'])
        for n in z['notes']:
            rows.writerow([z['version'],n['start'],n['end'],round(n['start']/float(Fraction(z['rate'])),4),n['team'],n['priority'],n['resolved'],"'"+n['text']])
            img=cv.imread(str(folder/f"{n['start']}.png"))
            points=np.int32([[z['width']+x*(z['width']-1)/1000,y*(z['height']-1)/1000] for x,y in n['points']])
            if len(points)>1:cv.polylines(img,[points],False,(40,170,255),3)
            out.writestr(n['id']+'.png',cv.imencode('.png',img)[1].tobytes())
        out.writestr('notes.csv',f.getvalue())
    return raw.getvalue()
