"""Build a private, self-contained interactive replay of the specific Summit rehearsal."""
import base64, json, subprocess, sys
from pathlib import Path

def encode(data):
    return base64.b64encode(data).decode('ascii')

def replay(case, output):
    state = json.loads((case / 'state.json').read_text())
    if not state.get('demo') or state['review']['verified_facts']['comparisons']['V02']['red_blue_reversal'] != list(range(89,98)):
        raise ValueError('Requires the recorded Summit demo with the nine-frame reference mismatch.')
    master, copy = state['assets']['V01'], state['assets']['C01']
    if (len(master['checks']) != 10 or len(copy['checks']) != 10 or
        sum(not c['ok'] for c in master['checks']) != 6 or not all(c['ok'] for c in copy['checks']) or
        len(master['dips']) != 11 or copy['dips'] or master['meter']['input_i'] != -9.4 or
        copy['meter']['input_i'] != -23 or not state['review']['recorded']):
        raise ValueError('Delivery evidence does not match this demonstration.')
    sources = [Path(state['assets'][k]['path']) for k in ('V02', 'V01', 'C01')]
    import hashlib
    for key, source in zip(('V02', 'V01', 'C01'), sources):
        if hashlib.sha256(source.read_bytes()).hexdigest() != state['assets'][key]['sha']:
            raise ValueError('Source changed')
    def convert(src, *args):
        return subprocess.check_output(['ffmpeg','-v','error','-i',str(src),*args,'pipe:1'])
    frames = [[] for _ in range(25)]
    for src in sources:
        images = convert(src,'-an','-vf','trim=start_frame=80:end_frame=105,crop=312:234:405:143','-fps_mode','passthrough','-q:v','2','-f','mjpeg').split(b'\xff\xd9')
        if len(images)!=26:
            raise ValueError('Unexpected frame count '+str(len(images))+'')
        for row, img in zip(frames, images):
            row.append(encode(img+b'\xff\xd9'))
    audio = convert(sources[-1],'-vn','-af','volume=5dB','-b:a','96k','-f','mp3')
    template = Path(__file__).with_suffix('.html').read_text()
    with output.open('x') as f:
        f.write(template.replace('AUDIO_DATA',encode(audio)).replace('FRAME_DATA',json.dumps(frames)))

if __name__=='__main__':
    replay(Path(sys.argv[1]), Path(sys.argv[2]))
