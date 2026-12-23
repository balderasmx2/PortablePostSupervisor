"""Compare two strict NDF picture edits without inferring vendor intent."""
import csv, json, tempfile, zipfile
from pathlib import Path
from fractions import Fraction
from collections import Counter
import conform, finish
from conform import need, sha

def compare(old,new):
    need(old[0]['rate']==new[0]['rate'],'Match timeline frame rates first')
    def links(a,b):
        return [[i for i,o in enumerate(b) if o['source_sha']==n['source_sha']
                and o['src_in']<n['src_out'] and n['src_in']<o['src_out']] for n in a]
    forward,back=links(new,old),links(old,new)
    rows=[]
    def row(n,o,kind,options):
        r=n or o
        prior=o if n and o else None
        return dict(status=kind,old_id=o['shot'] if o else '',new_id=n['shot'] if n else '',
            candidates=' '.join(options),source=r['source'],source_sha=r['source_sha'],tc_origin=r['tc_origin'],
            old_in=o['src_in'] if o else None,old_out=o['src_out'] if o else None,
            new_in=n['src_in'] if n else None,new_out=n['src_out'] if n else None,
            old_record=o['record_tc'] if o else '',new_record=n['record_tc'] if n else '',
            moved=n['rec_in']-o['rec_in'] if prior else None,
            delta=n['frames']-o['frames'] if prior else None,
            beyond_head=max(0,o['pull_in']-n['src_in']) if prior else None,
            beyond_tail=max(0,n['src_out']-o['pull_out_exclusive']) if prior else None,
            old_pull_in=o['pull_in'] if o else None,old_pull_out=o['pull_out_exclusive'] if o else None,
            new_pull_in=n['pull_in'] if n else None,new_pull_out=n['pull_out_exclusive'] if n else None,
            short_head=n['short_head'] if n else None,short_tail=n['short_tail'] if n else None)
    for i,n in enumerate(new):
        ids=forward[i]
        o=None
        if not ids:kind='added'
        elif len(ids)!=1 or len(back[ids[0]])!=1:kind='ambiguous'
        else:
            o=old[ids[0]]
            if (o['src_in'],o['src_out'])==(n['src_in'],n['src_out']):
                kind='unchanged' if o['rec_in']==n['rec_in'] else 'moved'
            elif n['src_in']<o['pull_in'] or n['src_out']>o['pull_out_exclusive']:kind='extend'
            elif n['src_in']>=o['src_in'] and n['src_out']<=o['src_out']:kind='trim'
            else:kind='use handles'
        rows.append(row(n,o,kind,[old[j]['shot'] for j in ids] if kind=='ambiguous' else []))
    for i,o in enumerate(old):
        if not back[i]:rows.append(row(None,o,'removed',[]))
    return rows

def exceptions(rows):
    notes=[]
    for r in rows:
        label=f"{r['new_id']} · {r['source']}"
        if r['beyond_head'] or r['beyond_tail']:
            notes.append(f"{label} · Visible cut [{r['new_in']}, {r['new_out']}) exceeds previous planned pull [{r['old_pull_in']}, {r['old_pull_out']}) by {r['beyond_head']}f head / {r['beyond_tail']}f tail. Confirm additional media.")
        if r['short_head'] or r['short_tail']:
            notes.append(f"{label} · New pull [{r['new_pull_in']}, {r['new_pull_out']}) lacks {r['short_head']}f head / {r['short_tail']}f tail at source limits.")
        if r['status']=='ambiguous':
            notes.append(f"{label} · Confirm source match against {r['candidates']}.")
    return notes

def validate_advice(z,text):
    need(25<=len(text)<=3600 and 'include shot ids' not in text.lower() and 'english report'!=text.lower().strip(),'Write the actual production recommendation')
    rows=z['rows']
    ids=[r['new_id'] or r['old_id'] for r in rows]
    need(any(k in text for k in ids),'Cite a real shot ID from the comparison')
    for r in rows:
        if r['status'] in ('extend','ambiguous') or r['short_head'] or r['short_tail']:
            need(r['new_id'] in text,'Address measured exception '+r['new_id'])

def run(s,p,folder,tick,verify):
    op,*args=p
    if op=='advise':
        z=s.get('lineup')
        need(z and len(args)==2 and args[0]==z['run'] and 'advice' not in z,'Use the current comparison once')
        validate_advice(z,args[1])
        z['advice']=args[1]
        return dict(run=z['run'],measured_exceptions=z.get('exceptions',[]),recorded=True,stored_advice=args[1],decision='needs_review',clearance=False)
    need(op=='compare' and len(args)==3 and args[0]!=args[1],'Choose two distinct edits and a handle count')
    h=int(args[2])
    plans=[]
    for tid in args[:2]:
        tick('Checking sources · '+tid)
        sub=folder/('v'+str(len(plans)+1));sub.mkdir()
        plans.append(finish.pull(s,tid,h,sub,verify,tick))
    old,new=plans
    rows=compare(old['shots'],new['shots'])
    z=dict(run=folder.name,previous=args[0],current=args[1],handles=h,old_sha=old['edit_sha'],new_sha=new['edit_sha'],
           rate=new['shots'][0]['rate'],rows=rows,counts=dict(Counter(r['status'] for r in rows)),
           exceptions=exceptions(rows),extensions=sum(r['status']=='extend' for r in rows),
           shortages=sum(bool(r['short_head'] or r['short_tail']) for r in rows),
           scope='Exclusive outs. Planned handles only. Source overlap suggests lineage. Confirm identity, versions and intent before turnover.',clearance=False)
    with (folder/'changes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    with (folder/'markers.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['record_tc','shot','status','source','short_head','short_tail'])
        for r in rows:
            if r['new_id']:w.writerow([r[k] for k in ('new_record','new_id','status','source','short_head','short_tail')])
    pack=folder/'lineup.zip'
    with zipfile.ZipFile(pack,'x') as bundle:
        for name in ('changes.csv','markers.csv','v1/pull.csv','v2/pull.csv'):bundle.write(folder/name,name)
        bundle.writestr('exceptions.txt','\n'.join(z['exceptions'])+'\n')
        bundle.writestr('comparison.json',json.dumps(z,indent=2))
    z['zip_sha']=sha(pack)
    s['lineup']=z
    return dict(run=z['run'],counts=z['counts'],shortages=z['shortages'],extensions=z['extensions'],measured_exceptions=z['exceptions'],scope=z['scope'],clearance=False)

def fixture():
    import fx_fixture
    d=Path(tempfile.mkdtemp(prefix='fixture-lineup-',dir=Path(__file__).resolve().parent))
    fx_fixture.make(d)
    (d/'shots.edl').unlink()
    for name,cuts in [('01_Assembly',[(1,8,20),(2,10,29),(3,8,25),(4,1,10),(4,28,43)]),
                      ('02_Recut',[(1,8,20),(3,8,25),(2,9,39),(1,30,47),(4,30,40)])]:
        clock=86400
        lines=['TITLE: '+name,'FCM: NON-DROP FRAME']
        for i,(v,a,b) in enumerate(cuts,1):
            ts=' '.join(conform.tc(t,Fraction(24)) for t in (86400+a,86400+b,clock,clock+b-a))
            lines.extend([f'{i:03} AX V C {ts}','* FROM CLIP NAME: '+sorted(d.glob('*.mov'))[v-1].name])
            clock+=b-a
        (d/(name+'.edl')).write_text('\n'.join(lines)+'\n')
    return d
