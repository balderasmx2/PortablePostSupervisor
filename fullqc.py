"""Single-video Studio scan and offline review of its saved evidence."""
import suite
GROUPS=('picture','audio','graphics','ai')

def scan(path,progress=lambda _:None,expected=None):
    import supervisor as ps
    ps.require(path.is_file() and not path.is_symlink() and path.suffix.lower() in ps.VIDEO_TYPES
               and not path.resolve().is_relative_to(ps.RUN),'Choose a local video outside runs')
    progress('1/6 · Checking source and building full-length preview')
    key=ps.new(path.parent,{'master':path},full=True)
    state=ps.read(key)
    if expected:ps.require(state['assets']['V01']['sha']==expected,'Source changed. Scan again.')
    progress('2/6 · Decoding video and measuring cadence and loudness')
    ps.act(key,['inspect','V01'],'Studio')
    for i,group in enumerate(GROUPS,3):
        progress(str(i)+'/6 · '+dict(picture='Checking picture and legal levels',audio='Checking audio',graphics='Sampling titles and safe areas',ai='Sampling continuity with local vision')[group])
        ps.act(key,['qc','V01',group],'Studio')
    ps.act(key,['fullqc','seal'],'Studio')
    return key

def run(s,args,run,verify,actor):
    from supervisor import require
    x=s['assets']['V01']
    require(s.get('goal')=='fullqc' and args,'Choose a Full Video QC case')
    if args==['seal']:
        require(actor=='Studio' and not s.get('qc_snapshot'),'Studio only')
        verify(x)
        require('frames' in x and all(k in x['screens'] for g in GROUPS for k in suite.GROUPS[g]),'Incomplete run')
        s['qc_snapshot']=dict(run=run.name,sha=x['sha'],frames=x['frames'])
        return s['qc_snapshot']
    require(s.get('qc_snapshot'),'Wait for Studio to finish')
    base=dict(source='V01',snapshot=s['qc_snapshot'],clearance=False)
    if args==['brief']:
        return dict(**base,name=x['name'],fps=x['fps'],duration=x['duration'],meter=x['meter'],
                    flags=[dict(v,frames=v['frames'][:200],total_frames_flagged=len(v['frames'])) for v in x['flags']],
                    groups={g:{k:x['screens'][k]['status'] for k in suite.GROUPS[g]} for g in GROUPS},
                    recorded=bool(s.get('review')),instructions='Use fullqc inspect GROUP for recorded findings. Choose picture, audio, graphics or ai. Report failed and unavailable checks. Samples cannot establish continuity or clearance. No delivery target, reference, script or mouth region. Finish once with fullqc review needs_review "English findings, frames and next actions".')
    require(not s.get('review'),'Review already recorded')
    if args[0]=='inspect':
        require(len(args)>=2 and all(g in GROUPS for g in args[1:]),'Choose picture, audio, graphics or ai')
        data={}
        for group in args[1:]:
            for k in suite.GROUPS[group]:
                v=x['screens'][k]
                data[k]={f:v[f] for f in ('status','run','count','scope','model') if f in v}
                data[k]['examples']=v['items'][:10]
        s['qc_read']=sorted(set(s.get('qc_read',[])).union(args[1:]))
        return dict(**base,checks=data)
    require(len(args)==3 and args[0]=='review' and args[1] in ('needs_review','hold') and 30<=len(args[2])<=6000,'Use fullqc review needs_review "Evidence and next actions"')
    require(s.get('qc_read'),'Read evidence before review')
    result=dict(**base,recorded=True,id='V01',run=run.name,decision=args[1],reason=args[2],
                unread=sorted(set(GROUPS)-set(s['qc_read'])),scope='Studio measurements only. Human review required.')
    s['review']=result
    return result
