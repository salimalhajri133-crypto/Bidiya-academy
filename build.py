from pathlib import Path
import re,base64,hashlib,collections
root=Path('public')
root.mkdir(exist_ok=True)
assets=root/'assets'
assets.mkdir(exist_ok=True)
s=''.join(p.read_text(encoding='utf-8') for p in sorted(Path('parts').glob('*.txt')))
assert s.startswith('<!doctype html>') and s.endswith('</html>')
counts=collections.Counter()
def save(b64,ext):
    raw=base64.b64decode(b64,validate=True)
    filename=hashlib.sha256(raw).hexdigest()+'.'+ext
    p=assets/filename
    if not p.exists(): p.write_bytes(raw)
    counts[ext]+=1
    return './assets/'+filename
s=re.sub(r'data:(image/jpeg|audio/mpeg);base64,([A-Za-z0-9+/=]{100,})',lambda m:save(m[2],{'image/jpeg':'jpg','audio/mpeg':'mp3'}[m[1]]),s)
s=re.sub(r'"/9j/[A-Za-z0-9+/=]{100,}"',lambda m:'"'+save(m[0][1:-1],'jpg')+'"',s)
prefix="paper.src='data:image/jpeg;base64,'+"
assert s.count(prefix)==1
s=s.replace(prefix,'paper.src=')
assert counts['mp3']==95,counts
assert counts['jpg']>=111,counts
(root/'index.html').write_text(s,encoding='utf-8')
print('Published original assets:',dict(counts),'HTML bytes:',len(s.encode()))
