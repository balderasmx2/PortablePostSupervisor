"""Read-only exchange metadata and piecewise linear retime estimates."""
import csv, json, re, zipfile
from pathlib import Path
from fractions import Fraction
from collections import Counter
from conform import need,tc_frames,sha

def ale(p):
    raw=p.read_bytes()
    text=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
    lines=[v for v in text.splitlines() if v.strip()]
    need(len(lines)>3 and lines[0].strip()=='Heading','Expected ALE Heading')
    i=lines.index('Column');j=lines.index('Data')
    need(j==i+2 and j<len(lines)-1,'Expected a tab-separated column header and data')
    head=dict(v.split('\t',1) for v in lines[1:i] if '\t' in v)
    keys=lines[i+1].split('\t')
    need(len(keys)==len(set(keys)) and len(keys)<=128 and 'Name' in keys,'Check ALE columns and Name')
    fps=head.get('FPS','').strip()
    rate=Fraction(fps) if fps in ('23.976','24','25','29.97','30','50','59.94','60') else None
    data=[r.split('\t') for r in lines[j+1:]]
    need(len(data)<=5000 and all(len(r)==len(keys) for r in data),'Check row widths or split ALE into 5000-row groups')
    names=Counter(v[keys.index('Name')].strip().casefold() for v in data)
    rows=[]
    for num,values in enumerate(data,1):
        d=dict(zip(keys,values));flags=[]
        name=d['Name'].strip()
        if not name:flags.append('Missing name')
        elif names[name.casefold()]>1:flags.append('Repeated name')
        length=declared=None
        try:
            need(rate is not None,'Unknown FPS')
            length=tc_frames(d.get('End',''),rate)-tc_frames(d.get('Start',''),rate)
            if length<=0:flags.append('Check range or rollover')
            if d.get('Duration'):
                declared=tc_frames(d['Duration'],rate)
                if declared!=length:flags.append('Duration mismatch')
        except ValueError:flags.append('Check FPS or timecode · NDF only')
        rows.append(dict(row=num,name=name,tape=d.get('Tape',''),start=d.get('Start',''),end=d.get('End',''),units=length,declared=declared,delta=None if declared is None else declared-length,flags=', '.join(flags)))
    return dict(fps=fps,columns=keys,rows=rows,scope='ALE · Tab-separated metadata. End treated as exclusive. Confirm reel, duplicate names and source timecode.')

def aaf(p):
    import aaf2
    from aaf2.components import Sequence,SourceClip,Timecode
    rows=[];types=Counter()
    with aaf2.open(str(p),'r') as f:
        for mob in f.content.mobs:
            types[type(mob).__name__]+=1
            if not isinstance(mob,aaf2.mobs.CompositionMob):continue
            for slot in mob.slots:
                seg=slot.segment
                parts=seg.positions() if isinstance(seg,Sequence) else [(0,0,seg)]
                for i,pos,item in parts:
                    need(len(rows)<5000,'Limit is 5000 top-level components')
                    kind=type(item).__name__;name='';start=None;flags=[]
                    if isinstance(item,SourceClip):
                        start=item.start
                        name=item.mob.name if item.mob else ''
                        if not item.mob:flags.append('Unresolved mob')
                        else:
                            try:target=item.slot
                            except (IndexError,KeyError):target=None
                            if target is None:flags.append('Unresolved slot')
                            elif getattr(target,'edit_rate',None)!=getattr(slot,'edit_rate',None):flags.append('Mixed rates')
                    elif isinstance(item,Timecode):
                        start=item.start;name=f"{item.fps} "+('DF' if item.drop else 'NDF')
                    else:flags.append('Inspect '+kind)
                    rows.append(dict(composition=mob.name,slot=slot.slot_id,track=slot.media_kind,rate=str(getattr(slot,'edit_rate','')),
                        component=i+1,kind=kind,name=name,offset=pos,units=item.length,start=start,flags=', '.join(flags)))
    need(rows,'No composition components found')
    return dict(mobs=dict(types),rows=rows,scope='AAF · Top-level composition slots. Offsets in slot edit units. Starts in referenced units. Nested effects and media availability require manual checks.')

def ramp(count,start,points,handles):
    n,a,h=map(int,(count,start,handles))
    need(2<=n<=5000 and 0<=a<=10000000 and 0<=h<=120,'Check frames, start and handles')
    need(re.fullmatch(r'[0-9:,.+-]{3,600}',points),'Use frame:percent pairs separated by commas')
    knots=[(int(i),Fraction(v)) for i,v in (pair.split(':') for pair in points.split(','))]
    need(2<=len(knots)<=32 and knots[0][0]==0 and knots[-1][0]==n and all(abs(v)<=1600 for _,v in knots),'Start at 0 and end at the exclusive duration. Maximum speed ±1600%.')
    pos=Fraction(a);rows=[];used=[]
    for (left,v),(right,w) in zip(knots,knots[1:]):
        need(right>left,'Ramp points must increase')
        slope=(w-v)/(right-left)
        for i in range(left,right):
            speed=v+slope*(i-left)
            idx=int(pos+Fraction(1,2))
            need(pos>=0,'Reverse ramp crosses source frame zero')
            jump=idx-used[-1] if used else 1
            rows.append(dict(record=i,speed=float(speed),position=float(pos),source=idx,repeat=int(jump==0),skipped=max(0,abs(jump)-1)))
            used.append(idx)
            pos+=(speed+slope/2)/100
    return dict(rows=rows,distinct=len(set(used)),repeats=sum(r['repeat'] for r in rows),skips=sum(r['skipped'] for r in rows),
                requested_handles=h,pull=[max(0,min(used)-h),max(used)+1+h],scope='Estimate · Equal frame rates, linear speed, nearest integer with ties up. Source end and NLE sampling unverified. Pull out exclusive.')

def export(folder,result):
    rows=result['rows']
    with (folder/'rows.csv').open('w',encoding='utf-8',newline='') as out:
        writer=csv.writer(out);writer.writerow(rows[0])
        for row in rows:
            writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in row.values()])
    with zipfile.ZipFile(folder/'report.zip','x') as z:
        z.write(folder/'rows.csv','rows.csv')
        if result['mode']=='audit':
            for part in folder.glob('*.json'):z.write(part,part.name)
        z.writestr('report.json',json.dumps(result,indent=2,ensure_ascii=False))

def inspect(s,key,verify):
    need(key in s.get('exchange',{}),'Use a source ID such as X01. For existing reports use cutting rows RUN 0.')
    x=s['exchange'][key];path=verify(x)
    r={'.aaf':aaf,'.ale':ale}[path.suffix.lower()](path)
    verify(x)
    r.update(source=key,sha=x['sha'],flagged=sum(bool(z['flags']) for z in r['rows']))
    return r

def findings(r):
    if 'pull' in r:
        used=[v['source'] for v in r['rows']]
        return [dict(source='Ramp',location=f"Record [0,{len(used)})",finding=f"{r['distinct']} distinct source frames, {r['repeats']} adjacent holds, {r['skips']} skips. Source span [{min(used)},{max(used)+1}). Estimated pull [{r['pull'][0]},{r['pull'][1]}). Requested {r['requested_handles']}f handles per side. Planned head {min(used)-r['pull'][0]}f, tail {r['pull'][1]-max(used)-1}f. Media availability unknown. Holds are expected sampling at slow speeds.",action='Verify source limits and NLE sampling.')]
    rows=[]
    for index,v in enumerate(r['rows']):
        if not v['flags']:continue
        if 'slot' in v:
            end=v['offset']+v['units'] if isinstance(v['units'],int) else '?'
            loc=f"{v['composition']} · slot {v['slot']} · [{v['offset']},{end})"
            desc=f"{v['flags']} · {v['units']} units at {v['rate']}"
            if v['kind']=='Filler' and 0<index<len(r['rows'])-1:
                left,right=r['rows'][index-1],r['rows'][index+1]
                if (all(x['kind']=='SourceClip' and x['slot']==v['slot'] and x['composition']==v['composition']
                        and x['component']==v['component']+step and isinstance(x['units'],int)
                        for x,step in ((left,-1),(right,1)))
                        and left['offset']+left['units']==v['offset'] and right['offset']==end):
                    desc+=f" · Between SourceClip [{left['offset']},{v['offset']}) and SourceClip [{end},{end+right['units']})"
            action='Check filler intent. Media status unknown.' if v['kind']=='Filler' else 'Inspect the component in the edit.'
        else:
            loc=f"Row {v['row']} · Tape {v['tape']}"
            desc=f"Clip Name {v['name']} · {v['flags'].replace('Repeated name','Repeated clip Name')}"
            if v['delta']:desc+=f" · {v['declared']} declared vs {v['units']} from End minus Start ({v['delta']:+d} frames)"
            action='Check clip identity and duration against the source log. Cause unknown.'
        rows.append(dict(source=r['source'],location=loc,finding=desc,action=action))
    return rows or [dict(source=r['source'],location='Metadata',finding='No flagged entries in supported fields',action='Verify editorial intent.')]

def classify(report):
    """Label each entry from the source registry, including saved legacy audits."""
    if report.get('mode')!='audit':
        return report['rows']
    def category(row):
        if row['source']=='Ramp':return 'Speed estimate'
        name=report['sources'].get(row['source'],{}).get('name','')
        return {'.aaf':'AAF','.ale':'ALE'}.get(Path(name).suffix.lower(),'Unresolved')
    return [dict(row,category=category(row)) for row in report['rows']]

def audit(s,p,folder,verify):
    speed=ramp(*p)
    rows=[];sources={};failures=[]
    for key,x in s.get('exchange',{}).items():
        try:
            report=inspect(s,key,verify)
        except Exception as e:
            failures.append(key)
            rows.append(dict(source=key,location='Unresolved',finding=str(e)[:160],action='Check the source. No clearance.'))
            continue
        sources[key]=dict(name=x['name'],sha=x['sha'],count=len(report['rows']),scope=report['scope'])
        rows.extend(findings(report))
        (folder/(key+'.json')).write_text(json.dumps(report,ensure_ascii=False))
    rows.extend(findings(speed))
    (folder/'ramp.json').write_text(json.dumps(speed))
    return dict(rows=rows,sources=sources,parameters=p,unresolved=failures,decision='needs_review',
        scope='Source offsets are exclusive at the end. Ramp holds are independent of AAF filler and ALE duration checks. Source availability unverified.')

def run(s,args,folder,verify):
    mode,*p=args
    if mode=='audit':
        r=audit(s,p,folder,verify);label='Editorial review'
    elif mode=='ramp':
        r=ramp(*p);label='Speed map'
    else:
        need(mode=='inspect' and len(p)==1,'Use cutting inspect SOURCE')
        r=inspect(s,p[0],verify)
        label=s['exchange'][p[0]]['name']
    r.update(label=label,run=folder.name,mode=mode,clearance=False)
    r["rows"]=classify(r)
    export(folder,r)
    meta={k:v for k,v in r.items() if k!='rows'}
    if mode=='audit':
        meta['findings']=r['rows'][:25]
    elif mode=='inspect':
        meta['findings']=findings(r)[:25]
    meta.update(count=len(r['rows']),zip_sha=sha(folder/'report.zip'))
    s.setdefault('cutting',{})[folder.name]=meta
    return r

def fixture(d):
    import aaf2
    (d/'sample.ale').write_text('Heading\nFIELD_DELIM\tTABS\nFPS\t24\nColumn\nName\tTape\tStart\tEnd\tDuration\nData\nSummit\tR01\t01:00:00:00\t01:00:01:00\t00:00:01:00\nSummit\tR02\t01:00:00:00\t01:00:01:00\t00:00:00:22\n')
    with aaf2.open(str(d/'sample.aaf'),'w') as f:
        src=f.create.MasterMob('Summit');f.content.mobs.append(src)
        source=src.create_picture_slot(24);source.segment.components.append(f.create.Filler('picture',48))
        mob=f.create.CompositionMob('Offline');f.content.mobs.append(mob)
        seq=mob.create_picture_slot(24).segment
        seq.components.append(src.create_source_clip(source.slot_id,4,20))
        seq.components.append(f.create.Filler('picture',4))
        seq.components.append(src.create_source_clip(source.slot_id,28,12))
