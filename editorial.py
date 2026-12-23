"""Read-only interchange, captions, OCR, client notes and interview checks."""
import xml.etree.ElementTree as ET
from urllib.parse import unquote,urlsplit
from difflib import SequenceMatcher
from screens import *
def timeline(files,assets):
    refs=[];items=[];errors=[];clips=0
    def add(x):
        if x and not x.startswith(('generator:','data:')):
            refs.append(Path(unquote(urlsplit(x.replace('\\','/')).path)).name)
    for path in files:
        text=path.read_text(encoding='utf-8-sig')
        ext=path.suffix.lower()
        if ext=='.edl':
            entries=[]
            for line in text.splitlines():
                m=re.search(r'\b(?:FROM CLIP NAME|SOURCE FILE|CLIP NAME):\s*(.+)',line,re.I)
                if m:add(m[1].strip())
                tc=re.findall(r'\d\d:\d\d:\d\d[:;]\d\d',line)
                if len(tc)>=4:
                    clips+=1
                    if tc[-2]>=tc[-1]:items.append(row('Invalid record interval · '+tc[-2]))
                    if entries and entries[-1]!=tc[-2]:items.append(row('Gap or transition · '+entries[-1]+' → '+tc[-2]))
                    entries.append(tc[-1])
            if not entries:errors.append(path.name)
        elif ext=='.otio':
            def visit(z):
                nonlocal clips
                if isinstance(z,dict):
                    typ=z.get('OTIO_SCHEMA','').split('.')[0]
                    if typ=='Clip':clips+=1
                    if typ in ('Gap','MissingReference','LinearTimeWarp','FreezeFrame'):items.append(row(typ+' · '+str(z.get('name',''))))
                    add(z.get('target_url',''))
                    for v in z.values():visit(v)
                if isinstance(z,list):
                    for v in z:visit(v)
            visit(json.loads(text))
        else:
            if re.search('<!(DOCTYPE|ENTITY)',text,re.I):
                text=re.sub(r'<!DOCTYPE\s+(xmeml|fcpxml)\s*>','',text,flags=re.I)
                if re.search('<!(DOCTYPE|ENTITY)',text,re.I):raise ValueError('Unsupported XML declaration')
            root=ET.fromstring(text)
            for e in root.iter():
                tag=e.tag.split('}')[-1]
                if tag=='pathurl':add(e.text)
                if tag in ('asset','media-rep'):add(e.get('src'))
                if tag in ('clipitem','asset-clip','clip'):
                    clips+=1
                    if e.get('enabled')=='0' or e.findtext('enabled')=='FALSE':items.append(row('Disabled clip · '+str(e.get('name',e.findtext('name','')))))
                    lo,hi=e.findtext('start'),e.findtext('end')
                    if lo and hi and int(hi)<=int(lo):items.append(row('Check clip range or transition · '+lo))
                if tag in ('gap','timeMap','transition','filter'):items.append(row('Inspect '+tag+' · '+str(e.attrib)[:100]))
            for track in root.findall('.//track'):
                last=None
                for clip in track.findall('clipitem'):
                    lo,hi=clip.findtext('start'),clip.findtext('end')
                    if not lo or not hi:continue
                    if last is not None and int(lo)>last>=0:items.append(row('Track gap',last,int(lo)-1))
                    last=int(hi)
    names={k:x['name'] for k,x in assets.items() if not x.get('parent')}
    missing_items=[]
    for ref in sorted(set(refs)):
        exact=[k for k,n in names.items() if n==ref]
        if len(exact)==1:continue
        scores=sorted(((SequenceMatcher(None,Path(ref).stem.lower(),Path(n).stem.lower()).ratio(),k) for k,n in names.items()),reverse=True)
        suggestions=[k for score,k in scores[:3] if score>=.5]
        missing_items.append(row(ref+' · '+('possible match '+', '.join(suggestions) if suggestions else 'no nearby name')))
    return dict(timeline=report(f'{clips} clip records · edited timeline coordinates',items+[row('Unparsed '+e) for e in errors]) if clips or items else missing('Need supported EDL, XML or OTIO'),
                offline=report(f'{len(set(refs))} references · registered basenames only, never auto-relink',missing_items) if refs else missing('No external media names in timeline'))
def captions(path,fps,duration,segments,lang):
    raw=path.read_text(encoding='utf-8-sig').replace('\r','')
    def ts(t):
        parts=list(map(float,t.replace(',','.').split(':')))
        return sum(v*60**i for i,v in enumerate(reversed(parts)))
    pattern=r'((?:\d+:)?\d\d:\d\d[.,]\d{3})\s*-->\s*((?:\d+:)?\d\d:\d\d[.,]\d{3})'
    cues=[];items=[];last=0
    for block in re.split(r'\n\s*\n',raw):
        if '-->' not in block:continue
        m=re.search(pattern,block)
        if not m:items.append(row('Malformed cue'));continue
        a,b=map(ts,m.groups());text=re.sub('<[^>]+>','',block[m.end():].partition('\n')[2]).strip()
        cues.append((a,b,text))
        errors=[]
        if a<last:errors.append('overlap or order')
        if b<=a or b>duration+.05 or not text:errors.append('invalid range or empty')
        if not .8<=b-a<=7:errors.append('duration')
        if len(text)/max(.01,b-a)>20:errors.append('over 20 characters/s')
        if len(text.splitlines())>2 or max(map(len,text.splitlines()),default=0)>42:errors.append('line length')
        if segments and not any(a<z['end_ms']/1000 and b>z['start_ms']/1000 for z in segments):errors.append('outside ASR windows')
        if errors:items.append(row(', '.join(errors)+' · '+text[:90],int(a*fps),int(b*fps)))
        last=b
    if not cues:return missing('No readable subtitle cues')
    label='Timed cues · ASR overlap only' if segments else 'Timed cues · speech alignment unavailable'
    try:
        base=Path('/usr/share/hunspell')/('es_MX' if lang=='es' else 'en_US')
        if not base.with_suffix('.dic').exists():raise OSError()
        lib=ct.CDLL('libhunspell-1.7.so.0')
        lib.Hunspell_create.restype=ct.c_void_p
        lib.Hunspell_spell.argtypes=[ct.c_void_p,ct.c_char_p]
        lib.Hunspell_destroy.argtypes=[ct.c_void_p]
        h=lib.Hunspell_create(bytes(base.with_suffix('.aff')),bytes(base.with_suffix('.dic')))
        if not h:raise OSError()
        try:
            for a,b,text in cues:
                bad=[w for w in re.findall(r"[^\W\d_]+",text) if len(w)>2 and not lib.Hunspell_spell(h,w.encode())]
                if bad:items.append(row('Check spelling · '+', '.join(bad[:10]),int(a*fps),int(b*fps)))
        finally:lib.Hunspell_destroy(h)
        label+=' · '+base.name
    except (OSError,AttributeError):items.append(row('Spelling dictionary unavailable'))
    return report(label,items,cues=cues)
def norm(text):return ' '.join(re.findall(r'\w+',text.casefold()))
def contains(text,value):
    return bool(value.strip() and re.search(r'(?<!\w)'+re.escape(value.strip())+r'(?!\w)',text,re.I))
def graphics(p,cfg,logo,fps):
    margin=float(cfg.get('safe_margin',.1))
    if not 0<margin<.5:raise ValueError('Invalid title margin')
    template=cv.imread(str(logo),0) if logo else None
    if logo and template is None:raise ValueError('Unreadable logo')
    tokens=[];unsafe=[];marks=[];samples=[];brand=cfg.get('brand',{})
    reg=roi(brand,'region')
    if reg and 'rgb' in brand:target=np.array(brand['rgb'],float).reshape(3)
    with video(p) as cap:
        step=max(1,int(cfg.get('ocr_step',round(fps))),math.ceil(cap.get(cv.CAP_PROP_FRAME_COUNT)/90))
        for i,im in frames(cap):
            if i%step:continue
            samples.append(i)
            if template is not None:
                if any(a>b for a,b in zip(template.shape,im.shape)):raise ValueError('Logo larger than picture')
                score=cv.matchTemplate(cv.cvtColor(im,cv.COLOR_BGR2GRAY),template,cv.TM_SQDIFF_NORMED).min()
                if score>.12:marks.append(row(f'Logo uncertain · template error {score:.2f}',i))
            if reg and 'rgb' in brand:
                med=np.median(crop(im,reg),axis=(0,1))[::-1]
                if max(abs(med-target))>float(brand.get('tolerance',25)):marks.append(row('Brand color drift · RGB '+str(med.astype(int).tolist()),i))
            h,w=im.shape[:2]
            pic=cv.resize(im,(min(w,1600),round(h*min(w,1600)/w)))
            H,W=pic.shape[:2]
            res=sp.run(['tesseract','stdin','stdout','--psm','11','-l','eng','tsv'],input=cv.imencode('.png',pic)[1].tobytes(),capture_output=True,timeout=30)
            if res.returncode:raise ValueError('Tesseract failed')
            words=[]
            for t in csv.DictReader(io.StringIO(res.stdout.decode()),delimiter='\t',quoting=csv.QUOTE_NONE):
                if float(t['conf'])<60 or not t['text'].strip():continue
                token=t['text'].strip()
                if not any(ch.isalnum() for ch in token):continue
                if len(token)<3 and not any(ch.isdigit() for ch in token) and float(t['conf'])<95:continue
                x,y,a,b=[int(t[k]) for k in ('left','top','width','height')]
                words.append(t['text'])
                if x/W<margin or y/H<margin or (x+a)/W>1-margin or (y+b)/H>1-margin:
                    unsafe.append(row('Outside title safe · '+t['text'],i,box=[x/W,y/H,a/W,b/H]))
            tokens.append((i,' '.join(words)))
    if not samples:raise ValueError('Empty graphics scan')
    issues=[]
    for entry in cfg.get('graphics',[]):
        lo,hi=entry.get('start',0),entry.get('end',samples[-1])
        if not any(lo<=i<=hi and contains(t,entry['text']) for i,t in tokens):issues.append(row('Unconfirmed copy · '+entry['text'],lo,hi))
    for word in brand.get('required',[]):
        if not any(contains(t,word) for i,t in tokens):marks.append(row('Missing brand copy · '+word))
    ok=any(t for _,t in tokens)
    if not ok:issues.append(row('No confident text found'))
    label=f'English OCR · {len(samples)} samples every {step} frames'
    return dict(graphics=report(label,issues,ocr=tokens),safe=report(f'{margin:.0%} title margin · sampled words only',unsafe) if ok else missing('No words to position'),
        brand=report('Native logo template, configured region or copy only',marks) if template is not None or brand.get('required') or (reg and 'rgb' in brand) else missing('Supply logo.png or brand rules'))
def notes(entries,results,checks):
    items=[]
    for n in entries:
        lo=int(n.get('start',0));hi=int(n.get('end',lo))
        kind=n.get('test');value=n.get('value');status='unverified'
        if lo<0 or hi<lo:raise ValueError('Invalid note interval')
        if kind=='field':
            for c in checks:
                if c['field']==n.get('field'):status='match' if c['measured']==str(value) else 'mismatch'
        if kind in ('text','remove_text'):
            texts=[t for i,t in results.get('graphics',{}).get('ocr',[]) if lo<=i<=hi]
            if texts and value:
                seen=any(contains(t,str(value)) for t in texts)
                status='candidate' if seen==(kind=='text') else 'check'
        if kind in ('changed','unchanged'):
            data=results.get('versions',{}).get('frame_metrics',[])
            if 0<=lo<=hi<len(data):status='candidate' if any(x[0]>.03 for x in data[lo:hi+1])==(kind=='changed') else 'check'
        items.append(row(status.upper()+' · '+n['note'],lo,hi,outcome=status))
    return report('Evidence per client request · changes alone cannot prove intent',items) if items else missing('Supply notes in qc.json')
