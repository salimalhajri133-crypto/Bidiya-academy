import base64, hashlib, re, pathlib, json, subprocess, shutil
from collections import Counter
root=pathlib.Path(__file__).resolve().parent
html=''.join(p.read_text(encoding='utf-8') for p in sorted((root/'bundle').glob('*.part')))
dist=root/'dist'; assets=dist/'assets'; assets.mkdir(parents=True,exist_ok=True)
counts=Counter()
def extract(m):
    mime=m.group(1); payload=m.group(2)
    if not mime and not payload.startswith(('/9j/','iVBORw0KGgo','UklGR')): return m.group(0)
    raw=base64.b64decode(payload,validate=True)
    if mime: ext={'audio/mpeg':'mp3','image/jpeg':'jpg','image/png':'png','image/webp':'webp'}[mime]
    elif raw.startswith(b'\xff\xd8\xff'): ext='jpg'
    elif raw.startswith(b'\x89PNG'): ext='png'
    elif raw.startswith(b'RIFF'): ext='webp'
    else: raise ValueError('Unrecognized image')
    if ext=='mp3' and not (raw.startswith(b'ID3') or raw[0]==255): raise ValueError('Invalid MP3 header')
    name=hashlib.sha256(raw).hexdigest()+'.'+ext
    p=assets/name
    if not p.exists(): p.write_bytes(raw)
    counts[ext]+=1
    return '"assets/'+name+'"'
html=re.sub(r'"(?:data:(audio/mpeg|image/jpeg|image/png|image/webp);base64,)?([A-Za-z0-9+/=]{256,})"',extract,html)
assert counts['mp3']==95, counts
assert counts['jpg']>=108, counts
assert "paper.src='data:image/jpeg;base64,'+" in html
html=html.replace("paper.src='data:image/jpeg;base64,'+","paper.src=")
assert not re.search(r'data:(?:audio/mpeg|image/jpeg);base64,[A-Za-z0-9+/=]{256}',html)
assert 'speechSynthesis' not in html
p=re.search(r'const PAGE_ORDER\s*=\s*(\[[^\]]+\])',html)
assert p and len(json.loads(p.group(1)))==111, 'Unexpected page order'
(dist/'index.html').write_text(html,encoding='utf-8')
js=re.findall(r'<script[^>]*>(.*?)</script>',html,re.S)
if shutil.which('node'):
    for i,code in enumerate(js):
        path=root/('syntax-'+str(i)+'.js');path.write_text(code,encoding='utf-8')
        subprocess.run(['node','--check',str(path)],check=True);path.unlink()
manifest={'pages':111,'audio_entries':counts['mp3'],'image_entries':counts['jpg']+counts['png']+counts['webp'],'unique_assets':len(list(assets.iterdir()))}
(dist/'verification.json').write_text(json.dumps(manifest),encoding='utf-8')
print(manifest)
