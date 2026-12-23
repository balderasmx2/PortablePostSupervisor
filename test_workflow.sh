#!/bin/bash
set -eu
id=$(./go demo);echo "$id" > runs/plus-sample
echo "$id"
./go "$id" inspect V01 >/dev/null
./go "$id" qc V01 all V02 >runs/$id/initial.json
./go "$id" patch V01 both >/dev/null
./go "$id" compare V02 C01 >/dev/null
./go "$id" qc C01 all V01 >runs/$id/final.json
./go "$id" package C01 >runs/$id/pack-result.json
./go "$id" cleanup V01 >runs/$id/clean-result.json
/usr/bin/python3 - "$id" <<'PY'
import sys,json
from pathlib import Path
p=Path('runs')/sys.argv[1]
for name in ('initial','final'):
 q=json.loads((p/(name+'.json')).read_text())['results']
 print(name,' '.join(k+':'+str(v['count']) for k,v in q.items()))
 print({k:v['scope'] for k,v in q.items() if v['status'] in ['failed','unavailable']})
 print([a['note'] for a in q['interview']['leads']])
PY
