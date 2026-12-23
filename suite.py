"""Case-local QC routing. No commands are accepted from sidecars."""
from screens import *
import screens,editorial,local_ai,outputs
from align import sha

GROUPS={'picture':['black','flash','pixels','flicker','focus','color','legal'],
        'audio':['sound','sync'],'graphics':['graphics','safe','brand'],
        'edit':['timeline','offline','subtitles'],'versions':['versions','notes'],
        'ai':['interview','hallucination']}
HELP=['qc ID all|picture|audio|graphics|edit|versions|ai [REFERENCE_ID] (all includes local AI and OCR. Optional reference compares versions. Candidate vs parent by default. Unavailable never means pass.)',
      'findings ID CHECK (read detailed results by key)',
      'cleanup ID (separate review WAV only; audition required)',
      'package CANDIDATE_ID (local private review ZIP with MOV, MP4, manifest; no delivery approval)']
def add_docs(folder,s):
    files=list(folder.iterdir())
    if s['demo']:
        files.extend(p for p in (Path(__file__).parent/'training').iterdir() if not (folder/p.name).exists())
    for f in sorted(files):
        if (f.suffix.lower() not in ('.srt','.vtt','.edl','.xml','.fcpxml','.otio') and f.name not in ('qc.json','logo.png')) or f.is_symlink() or not f.is_file():continue
        if f.stat().st_size>16000000:raise ValueError('Sidecar too large')
        s['docs'][f.name]=dict(name=f.name,path=str(f),sha=sha(f))
def config(s,x):
    docs=s['docs'];d=json.loads(Path(docs['qc.json']['path']).read_text()) if 'qc.json' in docs else {}
    if not isinstance(d,dict):raise ValueError('Expected qc.json object')
    name=s['assets'].get(x.get('parent'),x)['name']
    data={**d,**d.get('clips',{}).get(name,{})}
    update=overrides(x.get('brief',{}))
    if 'brand' in update:update['brand']={**data.get('brand',{}),**update['brand']}
    return {**data,**update}
def summary(reports):
    return {k:{**{f:v[f] for f in ('scope','count','status','run','reference') if f in v},'leads':v['items'][:3]} for k,v in reports.items()}
def perform(s,a,params,run,tick,verify):
    x=s['assets'][a];p=verify(x);cfg=config(s,x);fps=x['fps']
    group=params[1] if len(params)>1 else 'all'
    if group!='all' and group not in GROUPS:raise ValueError('Choose a QC group')
    ref=params[2] if len(params)>2 else x.get('parent')
    if ref:
        if ref not in s['assets'] or ref==a:raise ValueError('Choose a different registered reference ID')
        other=verify(s['assets'][ref])
    docs={k:Path(d['path']) for k,d in s['docs'].items()}
    items={};evidence={};mouth=[]
    def capture(keys,func):
        try:
            got=func()
            if len(keys)==1:got={keys[0]:got}
        except Exception as e:
            got={key:report(str(e)[:300] or type(e).__name__,status='failed') for key in keys}
        for k,v in got.items():
            v.update(run=run.name,asset=a)
            if k in ('versions','notes'):v['reference']=ref
            evidence[k]=v
            items[k]={key:value for key,value in v.items() if key not in ('frame_metrics','ocr','cues','scores')}
            if k=='graphics':items[k]['sample_copy']=[dict(start=i,note=text[:240]) for i,text in v.get('ocr',[]) if text][:25]
    def pic():
        nonlocal mouth
        result,mouth=screens.picture(p,cfg)
        return result
    speech=x.get('speech',{})
    if not speech and x.get('proof',{}).get('pcm',{}).get('match'):speech=s['assets'][x['parent']].get('speech',{})
    segments=speech.get('segments',[])
    def subs():
        paths=[f for f in docs.values() if f.suffix.lower() in ('.srt','.vtt')]
        name=s['assets'].get(x.get('parent'),x)['name']
        paths=[f for f in paths if f.stem==Path(name).stem] or paths
        if len(paths)!=1:return missing('Supply one SRT/VTT or match the video stem')
        return editorial.captions(paths[0],fps,x['duration'],segments,cfg.get('language','en'))
    for g,keys in GROUPS.items():
        if group not in ('all',g):continue
        tick('QC · '+g.title()+' · '+a)
        if g=='picture':
            capture(keys[:-1],pic);capture(['legal'],lambda:legal(p))
        if g=='audio':
            def sound():
                m=mouth
                if not m and cfg.get('mouth'):m=screens.picture(p,cfg)[1]
                return audio(p,fps,m)
            capture(keys,sound)
        if g=='graphics':
            capture(keys,lambda:editorial.graphics(p,cfg,docs.get('logo.png'),fps))
        if g=='edit':
            paths=[f for f in docs.values() if f.suffix.lower() in ('.edl','.xml','.fcpxml','.otio')]
            capture(keys[:2],lambda:editorial.timeline(paths,s['assets']))
            capture(['subtitles'],subs)
        if g=='versions':
            capture(['versions'],lambda:version(p,other) if ref else missing('Select a previous version'))
            if 'graphics' not in evidence and any(i.get('test') in ('text','remove_text') for i in cfg.get('notes',[])):
                capture(GROUPS['graphics'],lambda:editorial.graphics(p,cfg,docs.get('logo.png'),fps))
            capture(['notes'],lambda:editorial.notes(cfg.get('notes',[]),evidence,x['checks']))
        if g=='ai':
            capture(['interview'],lambda:local_ai.interview(cfg.get('questions'),segments,fps))
            capture(['hallucination'],lambda:local_ai.hallucination(p,cfg))
    verify(x)
    if ref:verify(s['assets'][ref])
    (run/'screens.json').write_text(json.dumps(evidence,allow_nan=False,ensure_ascii=False))
    x.setdefault('screens',{}).update(items)
    if 'notes' in items or 'versions' in items:x['compared_to']=ref
    if 'ai' in (group,'all') and speech:
        x['screens']['interview']['speech_run']=speech.get('run')
    return dict(id=a,run=run.name,reference=ref,results=summary(items),clearance=False)
def artifact(op,s,a,run,tick,verify):
    x=s['assets'][a];p=verify(x)
    tick('Rendering review WAV' if op=='cleanup' else 'Building private review bundle')
    if op=='cleanup':
        file=run/'audition.wav'
        data=outputs.clean(p,file,config(s,x))
    else:
        file=run/'bundle.zip'
        data=outputs.pack(p,file,s['id'],a,x)
    verify(x)
    result=dict(id=a,run=run.name,sha=sha(file),name=file.name,data=data,clearance=False)
    x.setdefault('deliverables',{})[op]=result
    return result

def overrides(u):
    d={}
    if u.get('questions'):d['questions']=u['questions'].splitlines()
    if u.get('supers'):d['graphics']=[{'text':t} for t in u['supers'].splitlines() if t.strip()]
    if u.get('words'):d['brand']=dict(required=u['words'].splitlines())
    if u.get('samples'):d['vision_frames']=[int(i) for i in u['samples'].split(',')]
    if u.get('mouth'):d['mouth']=roi(u,'mouth')
    if u.get('lang'):d['language']=u['lang']
    if u.get('margin'):d['safe_margin']=float(u['margin'])/100
    if u.get('filters'):d['cleanup']=u['filters'].split(',')
    if u.get('room'):
        start,end,copy=map(float,u['room'].split(','))
        if not (0<=start<end and copy>=0):raise ValueError('Invalid room tone selection')
        d['room_tone']=[dict(start=start,end=end,copy_from=copy)]
    if u.get('requests'):
        d['notes']=[]
        for t in u['requests'].splitlines():
            m=re.fullmatch(r'(\d+)-(\d+)\s*\|\s*(text|remove_text|changed|unchanged)\s*\|\s*(.+)',t)
            d['notes'].append(dict(start=int(m[1]),end=int(m[2]),test=m[3],value=m[4],note=t) if m else dict(note=t))
    return d
