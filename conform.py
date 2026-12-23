"""Deterministic offline/online interchange. No timeline path is opened."""
from pathlib import Path
from fractions import Fraction
from urllib.parse import unquote,urlsplit
from xml.etree import ElementTree as ET
import csv, json, re, shutil, zipfile, hashlib
import checks as qc
from align import sha

HELP=[
 'conform inventory (registered video IDs, timecodes and edit IDs)',
 'conform proxies [VIDEO_ID ...] (ProRes Proxy for offline edit, all originals if omitted)',
 'conform online VIDEO_ID ... (full-length UHD ProRes HQ from selected originals)',
 'conform plan T01 (read-only cut and relink validation, use an available timeline ID)',
 'conform plates T01 8 (after clean plan, UHD HQ from original ranges with up to 8 handle frames per side, conform XML, EDL and external HDR queue). Never claim HDR conversion or visual approval.']
def need(ok,why):
    if not ok:raise ValueError(why)
def timeline_ids(s):
    docs=s['docs']
    return {f'T{i:02d}':k for i,k in enumerate((k for k in docs if Path(k).suffix.lower() in ('.edl','.xml','.fcpxml')),1)}
def tc_frames(text,rate):
    m=re.fullmatch(r'(\d\d):(\d\d):(\d\d):(\d\d)',text)
    need(m,'Expected non-drop HH:MM:SS:FF. Drop-frame requires manual conform.')
    h,b,s,f=map(int,m.groups());fps=round(rate)
    need(h<24 and b<60 and s<60 and f<fps,'Invalid timecode '+text)
    return ((h*60+b)*60+s)*fps+f
def tc(n,rate):
    fps=round(rate)
    need(0<=n<86400*fps,'Timecode wraps midnight')
    return f'{n//(fps*3600):02d}:{n//(fps*60)%60:02d}:{n//fps%60:02d}:{n%fps:02d}'
def describe(key,x,p,*,audio_tolerance=.01):
    d=qc.probe(p);streams=d['streams']
    videos=[z for z in streams if z['codec_type']=='video']
    need(len(videos)==1,'Expected one video track')
    v=videos[0];rate=Fraction(v['avg_frame_rate'])
    need(rate in [24,25,30,50,60,Fraction(24000,1001),Fraction(30000,1001),Fraction(60000,1001)] and Fraction(v['r_frame_rate'])==rate,'Unsupported rate or VFR')
    stamps=qc.pts(p)
    need(stamps and all(abs(t-stamps[0]-i/float(rate))<.00005 for i,t in enumerate(stamps)),'Nonuniform frame timestamps')
    need(v.get('sample_aspect_ratio','1:1') in ('1:1','N/A') and v.get('field_order','unknown') in ('unknown','progressive') and not any(i.get('rotation') for i in v.get('side_data_list',[])),'Check scan, pixel aspect or rotation')
    sources={j.get('tags',{}).get('timecode') for j in streams+[d.get('format',{})]}-{None,''}
    need(len(sources)<=1,'Conflicting timecodes')
    start=next(iter(sources),'01:00:00:00')
    first=tc_frames(start,rate);tc(first+len(stamps),rate)
    audios=[z for z in streams if z['codec_type']=='audio']
    for a in audios:
        need(a.get('channels') in (1,2) and abs(float(a['start_time'])-stamps[0])<.001 and abs(float(a['duration'])-len(stamps)/float(rate))<audio_tolerance,'Separate audio conform required')
    need(all(t['codec_type'] in ('video','audio') or t.get('codec_tag_string')=='tmcd' for t in streams),'Ancillary tracks would be lost')
    color={k:v[k] for k in ('color_space','color_transfer','color_primaries','color_range') if v.get(k) not in ('unknown','unspecified',None)}
    need(color.get('color_transfer') not in ('smpte2084','arib-std-b67') and color.get('color_range')!='pc' and v['pix_fmt'].startswith('yuv') and not v['pix_fmt'].startswith('yuvj'),'Use limited-range SDR YUV originals')
    return dict(id=key,name=x['name'],sha=x['sha'],reel='R'+x['sha'][:7].upper(),rate=str(rate),tc=start,tc_origin='embedded' if sources else 'assigned',frames=len(stamps),width=v['width'],height=v['height'],audio=[a['channels'] for a in audios],color=color)
def catalog(s,verify):
    records={};blocked={}
    for key,x in s['assets'].items():
        if x.get('parent'):continue
        try:records[key]=describe(key,x,verify(x))
        except Exception as e:blocked[key]=str(e)[:220]
    return dict(records=records,blocked=blocked,timelines=timeline_ids(s))
def name_of(url):
    return Path(unquote(urlsplit(url.replace('\\','/')).path)).name
def resolve(records,name='',reel=''):
    keys=set(records)
    if name:
        keys={k for k,x in records.items() if name.casefold() in (x['name'].casefold(),(x['reel']+'_Proxy.mov').casefold(),(x['reel']+'_UHD.mov').casefold())}
    if reel and reel.upper() not in ('AX','BL'):
        keys={k for k in keys if reel.upper() in (k,records[k]['reel'])}
    need((name or reel.upper() not in ('','AX','BL')) and len(keys)==1,'Offline, conflicting or ambiguous source '+name+' '+reel)
    return records[next(iter(keys))]
def edl(text,records):
    need(not re.search(r'FCM:\s*DROP|^\s*M2\s',text,re.I|re.M),'Drop-frame or retime is unsupported')
    events=[]
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith(('TITLE:','FCM:')):continue
        if line.startswith('*'):
            m=re.match(r'\*\s*(?:FROM CLIP NAME|SOURCE FILE|CLIP NAME):\s*(.+)',line,re.I)
            if m and events:events[-1]['names'].append(name_of(m[1].strip()))
            continue
        parts=line.split()
        need(len(parts)==8 and parts[0].isdigit() and parts[2] in ('V','AA/V','VA','V/A') and parts[3]=='C','Only CMX straight picture cuts · '+line[:70])
        events.append(dict(reel=parts[1],times=parts[4:],names=[]))
    for e in events:
        refs=[resolve(records,n,e['reel']) for n in e['names'] or ['']]
        x=refs[0];need(all(z==x for z in refs),'Conflicting EDL comments')
        rate=Fraction(x['rate'])
        i,o,a,b=[tc_frames(t,rate) for t in e['times']]
        base=tc_frames(x['tc'],rate)
        yield x,i-base,o-base,a,b
def xml_rate(el):
    rate=int(el.findtext('rate/timebase','0'))
    return Fraction(rate*1000,1001) if el.findtext('rate/ntsc','FALSE').upper()=='TRUE' else Fraction(rate)
def rational(t,rate):
    need(t.endswith('s'),'Expected FCPXML seconds')
    value=Fraction(t[:-1])*rate
    need(value.denominator==1,'Subframe or mixed-rate edit')
    return int(value)
def xml_cuts(text,records):
    text=re.sub(r'<!DOCTYPE\s+(xmeml|fcpxml)\s*>','',text,flags=re.I)
    need(not re.search('<!(DOCTYPE|ENTITY)',text,re.I),'Unsupported XML declaration')
    root=ET.fromstring(text)
    if root.tag=='xmeml':
        seq=root.findall('.//sequence')
        need(len(seq)==1,'Expected one sequence')
        seq=seq[0];tracks=seq.findall('media/video/track')
        active=[t for t in tracks if t.findall('clipitem') or t.findall('transitionitem')]
        need(len(active)==1 and not active[0].findall('transitionitem'),'Layers or transitions need manual conform')
        rate=xml_rate(seq)
        need(seq.findtext('timecode/displayformat','NDF')=='NDF','Drop-frame sequence')
        origin=tc_frames(seq.findtext('timecode/string'),rate) if seq.findtext('timecode/string') else int(seq.findtext('timecode/frame','0'))
        files={}
        for f in root.findall('.//file'):
            if f.findtext('pathurl') and f.get('id'):
                fid=f.get('id');url=f.findtext('pathurl')
                need(fid not in files or files[fid]==url,'Conflicting XML file definitions')
                files[fid]=url
        for clip in active[0].findall('clipitem'):
            need(not clip.findall('filter') and clip.findtext('enabled','TRUE').upper()=='TRUE' and not clip.find('file') is None,'Effect, nested or disabled clip')
            f=clip.find('file');url=f.findtext('pathurl') or files.get(f.get('id')) or f.findtext('name') or clip.findtext('name')
            need(url,'Unidentified XML clip')
            x=resolve(records,name_of(url))
            need(Fraction(x['rate'])==rate and xml_rate(clip) in (0,rate),'Mixed rates')
            yield x,int(clip.findtext('in')),int(clip.findtext('out')),origin+int(clip.findtext('start')),origin+int(clip.findtext('end'))
    elif root.tag=='fcpxml':
        seq=root.findall('.//sequence');need(len(seq)==1,'Expected one sequence');seq=seq[0]
        need(seq.get('tcFormat','NDF')=='NDF','Drop-frame sequence')
        formats={f.get('id'):f for f in root.findall('resources/format')}
        rate=1/Fraction(formats[seq.get('format')].get('frameDuration').removesuffix('s'))
        assets={f.get('id'):f for f in root.findall('resources/asset')}
        for clip in seq.find('spine'):
            need(clip.tag=='asset-clip' and clip.get('enabled','1')!='0' and not any(z.tag not in ('metadata','marker','note','keyword') for z in clip),'Unsupported FCPXML layer, retime, transition or effect')
            f=assets[clip.get('ref')]
            media=f.find('media-rep')
            x=resolve(records,name_of(f.get('src') or (media.get('src') if media is not None else f.get('name'))))
            need(Fraction(x['rate'])==rate,'Mixed rates')
            i=rational(clip.get('start','0s'),rate)-rational(f.get('start','0s'),rate)
            a=rational(clip.attrib['offset'],rate);n=rational(clip.attrib['duration'],rate)
            yield x,i,i+n,a,a+n
    else:raise ValueError('Use FCP 7 XML or simple FCPXML')
def plan(path,records):
    text=path.read_text(encoding='utf-8-sig')
    cuts=[];last=None
    for x,i,o,a,b in (edl if path.suffix.lower()=='.edl' else xml_cuts)(text,records):
        need(0<=i<o<=x['frames'] and 0<=a<b and b-a==o-i,'Invalid range or retime on '+x['id'])
        need(last is None or (last==a and cuts[-1]['rate']==x['rate']),'Gap, overlap or rate change before '+x['id'])
        rate=Fraction(x['rate']);last=b
        cuts.append(dict(event=len(cuts)+1,source=x['id'],rate=x['rate'],src_in=i,src_out=o,rec_in=a,rec_out=b,record_tc=tc(a,rate),frames=o-i))
    need(0<len(cuts)<=500,'Expected 1–500 picture cuts')
    return cuts
def render(p,x,dest,lo,hi,proxy,reel,native=False):
    rate=Fraction(x['rate']);start=tc(tc_frames(x['tc'],rate)+lo,rate)
    W,H=(x["width"],x["height"]) if native else (1280,720) if proxy else (3840,2160)
    vf=f'trim=start_frame={lo}:end_frame={hi},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1'
    args=qc.FF+['-v','error','-i',p,'-map','0:v:0','-map','0:a?','-map_metadata','-1','-map_chapters','-1','-vf',vf,'-fps_mode','passthrough','-c:v','prores_ks','-profile:v','0' if proxy else '3','-pix_fmt','yuv422p10le','-threads','6']
    if x['audio']:
        args+=['-af',f'aresample=48000,atrim=start_sample={round(lo*48000/rate)}:end_sample={round(hi*48000/rate)},asetpts=PTS-STARTPTS','-c:a','pcm_s24le']
    for k,val in x['color'].items():
        args+=[{'color_space':'-colorspace','color_transfer':'-color_trc','color_primaries':'-color_primaries','color_range':'-color_range'}[k],val]
    args+=['-metadata','reel_name='+reel,'-timecode',start,dest]
    qc.run(args)
    probe=qc.probe(dest);v=probe['streams'][0];audio=[z for z in probe['streams'] if z['codec_type']=='audio']
    need((v['width'],v['height'],v['codec_name'],v['profile'],v['pix_fmt'])==(W,H,'prores','Proxy' if proxy else 'HQ','yuv422p10le'),'Unexpected output profile')
    need(v['tags']['timecode']==start and Fraction(v['avg_frame_rate'])==rate,'Output TC or rate mismatch')
    need([z['channels'] for z in audio]==x['audio'] and all(z['codec_name']=='pcm_s24le' and int(z['sample_rate'])==48000 and abs(float(z['duration'])-float((hi-lo)/rate))<.002 and abs(float(z['start_time']))<.0001 for z in audio),'Audio mismatch')
    stamps=qc.pts(dest)
    need(len(stamps)==hi-lo and all(abs(t-i/float(rate))<.00005 for i,t in enumerate(stamps)),'Output timeline mismatch')
    need(sha(p)==x['sha'],'Source changed during render')
    return dict(name=dest.name,reel=reel,tc=start,sha=sha(dest),width=W,height=H,audio=x['audio'],frames=len(stamps),rate=x['rate'],source=x['id'],source_sha=x['sha'],source_tc=x['tc'],tc_origin=x['tc_origin'],in_frame=lo,out_exclusive=hi,upscaled=W>x['width'] or H>x['height'],color=x['color'])
def interchange(folder,entries):
    # Each cut points to its own handled plate. All record times are absolute NDF.
    rate=Fraction(entries[0]['rate'])
    origin=entries[0]['rec_in']
    root=ET.Element('xmeml',version='5')
    def child(node,key,text):
        c=ET.SubElement(node,key);c.text=str(text);return c
    def addrate(node):
        r=ET.SubElement(node,'rate');child(r,'timebase',round(rate));child(r,'ntsc','TRUE' if rate.denominator!=1 else 'FALSE')
    def addtc(node,start,reel=None):
        t=ET.SubElement(node,'timecode');addrate(t);child(t,'string',start);child(t,'frame',tc_frames(start,rate));child(t,'displayformat','NDF')
        if reel:child(ET.SubElement(t,'reel'),'name',reel)
    def fmt(node):
        d=ET.SubElement(node,'samplecharacteristics');addrate(d);child(d,'width',entries[0]['width']);child(d,'height',entries[0]['height']);child(d,'pixelaspectratio','square');child(d,'fielddominance','none')
    seq=ET.SubElement(root,'sequence',id='sequence-1');child(seq,'name','Online picture');addrate(seq);child(seq,'duration',entries[-1]['rec_out']-origin);addtc(seq,tc(origin,rate))
    v=ET.SubElement(ET.SubElement(seq,'media'),'video');fmt(ET.SubElement(v,'format'));track=ET.SubElement(v,'track')
    lines=['TITLE: POST SUPERVISOR','FCM: NON-DROP FRAME','']
    for i,x in enumerate(entries,1):
        n=x['rec_out']-x['rec_in'];l=x['head']
        begin=tc_frames(x['tc'],rate)+l
        lines.extend([f"{i:03d}  {x['reel']:<8} V     C        "+' '.join(tc(t,rate) for t in (begin,begin+n,x['rec_in'],x['rec_out'])),'* FROM CLIP NAME: '+x['name'],''])
        c=ET.SubElement(track,'clipitem',id=f'clip-{i}')
        child(c,'name',x['name']);addrate(c);child(c,'duration',x['frames'])
        for key,num in [('start',x['rec_in']-origin),('end',x['rec_out']-origin),('in',l),('out',l+n)]:child(c,key,num)
        f=ET.SubElement(c,'file',id=f'file-{i}');child(f,'name',x['name']);child(f,'pathurl',(folder/x['name']).resolve().as_uri());addrate(f);child(f,'duration',x['frames']);addtc(f,x['tc'],x['reel'])
        fmt(ET.SubElement(ET.SubElement(f,'media'),'video'))
    xml=folder/'Online.xml';ed=folder/'Online.edl'
    ET.ElementTree(root).write(xml,encoding='utf-8',xml_declaration=True)
    ed.write_text('\n'.join(lines)+'\n')
    rec={x['reel']:dict(x,id=x['reel']) for x in entries}
    expected=[(z['reel'],z['head'],z['rec_in'],z['rec_out']) for z in entries]
    for path in (xml,ed):
        need([(z['source'],z['src_in'],z['rec_in'],z['rec_out']) for z in plan(path,rec)]==expected,'Round-trip mismatch')
def run(s,params,folder,tick,verify):
    mode,*selection=params
    need(mode in ('inventory','proxies','online','plan','plates'),'Unknown conform operation')
    tick('Checking source timecodes')
    cat=catalog(s,verify);records=cat['records']
    if mode=='inventory':return cat
    handles=0;timeline=None;plan_hash=None
    if mode in ('plan','plates'):
        need(len(selection) in (1,2) and selection[0] in cat['timelines'],'Choose a registered timeline')
        timeline=selection[0];doc=s['docs'][cat['timelines'][timeline]]
        cuts=plan(verify(doc),records)
        ids=sorted(set(c['source'] for c in cuts))
        plan_hash=hashlib.sha256(json.dumps([doc['sha'],cuts,[records[i]['sha'] for i in ids]],sort_keys=True).encode()).hexdigest()
        if mode=='plan':
            return dict(id=timeline,source_ids=ids,plan_hash=plan_hash,cuts=cuts,frames=sum(c['frames'] for c in cuts),scope='Picture cuts only. Verify editorial intent. No HDR conversion.')
        need(s.get('conform',{}).get('plan',{}).get('data',{}).get('plan_hash')==plan_hash,'Plan this edit first')
        handles=int(selection[1]) if len(selection)>1 else 8
        need(0<=handles<=120,'Handles must be 0–120 frames')
    else:
        need(selection or mode=='proxies','Choose original source IDs')
        ids=list(dict.fromkeys(selection or [k for k,t in s['assets'].items() if not t.get('parent')]))
        for k in ids:need(k in records,k+' · '+cat['blocked'].get(k,'Unknown original'))
        need(len({records[k]['reel'] for k in ids})==len(ids),'Duplicate reel identities. Select one copy per source.')
        cuts=[dict(source=k,src_in=0,src_out=records[k]['frames']) for k in ids]
    need(bool(cuts),'No selected footage')
    proxy=mode=='proxies';items=[];jobs=[];total=0
    for i,c in enumerate(cuts,1):
        x=records[c['source']];l=max(0,c['src_in']-handles);r=min(x['frames'],c['src_out']+handles)
        if timeline:
            reel=f'S{i:03d}'+x['reel'][1:5];name=f"{reel}_{x['reel']}_HQ.mov"
        else:
            reel=x['reel'];name=reel+('_Proxy.mov' if proxy else '_UHD.mov')
        jobs.append((x,c,l,r,reel,name));total+=r-l
    estimate=total*(2500000 if proxy else 14000000)*2
    need(shutil.disk_usage(folder).free>estimate+500000000,'Insufficient space for this batch and its archive')
    for i,(x,c,l,r,reel,name) in enumerate(jobs,1):
        tick(f'{mode.title()} {i}/{len(jobs)} · '+x['id'])
        z=render(verify(s['assets'][x['id']]),x,folder/name,l,r,proxy,reel)
        if timeline:z.update(head=c['src_in']-l,tail=r-c['src_out'],rec_in=c['rec_in'],rec_out=c['rec_out'])
        items.append(z)
    if proxy and len(set(x['rate'] for x in items))==1:
        rate=Fraction(items[0]['rate']);pos=tc_frames('10:00:00:00',rate)
        if pos+sum(z['frames'] for z in items)<86400*round(rate):
            cuts=[]
            for z in items:
                cuts.append(dict(z,rec_in=pos,rec_out=pos+z['frames'],head=0))
                pos+=z['frames']
            interchange(folder,cuts)
            for suffix in ('xml','edl'):(folder/('Online.'+suffix)).rename(folder/('Stringout.'+suffix))
    if timeline:
        interchange(folder,items)
        with (folder/'HDR_queue.csv').open('w',newline='') as stream:
            w=csv.writer(stream);w.writerow(['plate','sha256','source_id','source_in','source_out_exclusive','record_in','head','tail','action'])
            for x in items:w.writerow([x['name'],x['sha'],x['source'],x['in_frame'],x['out_exclusive'],x['rec_in'],x['head'],x['tail'],'PENDING_EXTERNAL_HDR'])
        verify(doc)
    manifest=dict(mode=mode,case=s['id'],timeline=timeline,handles=handles,files=items,clearance=False,hdr_converted=False,scope='NDF. Picture-only interchange. Audio retained in media. Relink extracted MOV files when moving the XML. Check scale, color, sync and handles.')
    (folder/'Conform.json').write_text(json.dumps(manifest,indent=2))
    out=folder/'Edit.zip'
    tick('Verifying edit package')
    files=[f for f in folder.iterdir() if f.suffix in ('.mov','.json','.edl','.xml','.csv')]
    with zipfile.ZipFile(out,'w',allowZip64=True) as z:
        for f in files:z.write(f,f.name)
    with zipfile.ZipFile(out) as z:
        for item in items:
            with z.open(item['name']) as h:need(hashlib.file_digest(h,'sha256').hexdigest()==item['sha'],'Archive mismatch')
    return dict(manifest,zip_sha=sha(out),bytes=out.stat().st_size)
