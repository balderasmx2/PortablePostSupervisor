from pathlib import Path
import json,cv2,numpy as np,sys,zipfile
root=Path('runs')/sys.argv[1]
state=json.loads((root/'state.json').read_text())
def read(p):
    cap=cv2.VideoCapture(str(p))
    while True:
        ok,img=cap.read()
        if not ok:break
        yield cv2.resize(img,(240,135),interpolation=cv2.INTER_AREA)
    cap.release()
original=np.stack(list(read(state['assets']['V01']['path'])))
for mode in ['proxies','plates','online']:
    info=state['conform'][mode]
    d=root/info['run']
    for item in info['data']['files']:
        if item['source']!='V01':continue
        f=d/item['name']
        data=np.stack(list(read(f))).astype('float32')
        src=original[item['in_frame']:item['out_exclusive']]
        print(mode,item['in_frame'],item['out_exclusive'],len(data),round(float(abs(data-src).mean()),3),'mean abs delta RGB / 255')
        assert data.shape==src.shape
        assert abs(data-src).mean()<6
