import hashlib,json,re,subprocess,unicodedata,tempfile,time
def extract(pages):
    hits={}
    def add(field,value):
        choices=hits.setdefault(field,[])
        if not any(x['value']==value for x in choices):
            choices.append(dict(value=value,page=num,quote=raw[:400]))
    for num,page in enumerate(pages,1):
        for raw in page.splitlines():
            raw=' '.join(raw.split())
            s=unicodedata.normalize('NFKD',raw.lower().replace('−','-').replace('–','-')).encode('ascii','ignore').decode()
            s=re.sub(r'(?<=\d),(?=\d)','.',s)
            s=re.sub(r'\b(44|48|96)[. ](100|000)\s*hz\b',r'\1\2 hz',s)
            s=re.sub(r'(-\s*\d+(?:\.\d+)?)\s*(?:\+/-|\+-)\s*\d+(?:\.\d+)?\s*(lufs|lkfs)',r'\1 \2',s)
            s=re.sub(r'(-\s*\d+(?:\.\d+)?)\s+\d+(?:\.\d+)?\s*(lufs|lkfs)',r'\1 \2',s) if '±' in raw else s
            if not s or re.search(r'\b(no|not|avoid|except|prohibido|excluye|rechazado|never|forbidden|example|ejemplo)\b',s):continue
            for field,pattern,value in [
                ('Wrapper',r'\b(?:quicktime|mov)\b','MOV'),('Wrapper',r'\bmp4\b','MP4'),('Wrapper',r'\bmxf\b','MXF'),
                ('Video codec',r'\bdvcpro\s*hd\b','DVCPRO HD'),('Video codec',r'\bprores\s*422\s*hq\b','ProRes 422 HQ'),
                ('Video codec',r'\bh\.?264\b','H.264'),('Video codec',r'\b(?:hevc|h\.?265)\b','HEVC'),
                ('Video codec',r'\bmpeg[ -]?2\b','MPEG-2'),
                ('Scan',r'\b(?:upper field first|top field first|tff|campo superior primero)\b','TFF'),
                ('Scan',r'\b(?:bottom field first|bff|campo inferior primero)\b','BFF'),
                ('Scan',r'\b(?:progressive|progresivo)\b','Progressive'),
                ('Audio codec',r'\b(?:l?pcm)\b','PCM'),('Audio codec',r'\baac\b','AAC'),
                ('Audio layout',r'\b(?:stereo|estereo)\b','Stereo'),
                ('Audio layout',r'\bmono\b','Mono'),('Audio layout',r'\b5\.1\b','5.1')]:
                if re.search(pattern,s):add(field,value)
            for w,h in re.findall(r'\b(\d{3,4})\s*[x*]\s*(\d{3,4})\b',raw.lower().replace('×','x')):
                add('Stored raster',w+'x'+h)
            for rate in re.findall(r'(?<![\d.])(23\.976|24|25|29\.97|30|50|59\.94|60|30000/1001|60000/1001|24000/1001)\s*(?:fps|frames per second|frames/s|cuadros/s|cps)\b',s):
                add('Frame rate',{'29.97':'30000/1001','59.94':'60000/1001','23.976':'24000/1001'}.get(rate,rate))
            for hz in re.findall(r'(?<![\d.])(44\.1|48|96)\s*khz\b',s):add('Sample rate',str(round(float(hz)*1000)))
            for hz in re.findall(r'\b(44100|48000|96000)\s*hz\b',s):add('Sample rate',hz)
            if re.search(r'\b(?:audio|pcm|lpcm|khz|hz)\b',s):
                for bits in re.findall(r'\b(16|24|32)[ -]*bits?\b',s):add('PCM depth',bits)
            if 'integrated' in s or not re.search(r'readings|between| to -|moment|short.term|peak|pico|loudness range|maximum|maximo|minimum|minimo',s):
                for tol in re.findall(r'(?:\+/-|±)\s*(\d+(?:\.\d+)?)',raw):
                    if 'lufs' in s or 'lkfs' in s:add('Loudness tolerance',str(float(tol)))
                for n in re.findall(r'(-\s*\d{1,2}(?:\.\d+)?)\s*(?:lufs|lkfs)\b',s):
                    if -36<=float(n.replace(' ',''))<=-10:add('Program loudness',str(float(n.replace(' ',''))))
            if re.search(r'\b(?:duration|duracion|active|activo|spot)\b',s):
                for n in re.findall(r'\b(\d{1,4})\s*(?:seconds?|segundos?|s|sec)\b',s):add('Active duration',n)
    return hits

