from pathlib import Path
import re, base64, hashlib
src = b'\n'.join(b''.join(p.read_bytes() for p in sorted(Path('source').glob(f'{i:02d}-*.part'))) for i in range(1,9))
assert hashlib.sha256(src).hexdigest() == 'a698275a94d16a06209118b16e571831ec31ebefff50773d6e7215f81d44b21f', 'Source checksum mismatch'
s = src.decode('utf-8')
out=Path('public')
(out/'assets').mkdir(parents=True,exist_ok=True)
def save(d,ext):
    raw=base64.b64decode(d,validate=True)
    path='assets/'+hashlib.sha256(raw).hexdigest()[:24]+'.'+ext
    (out/path).write_bytes(raw)
    return path
s=re.sub(r'data:(image/jpeg|audio/mpeg);base64,([A-Za-z0-9+/=]+)',lambda m:save(m[2],'mp3' if m[1]=='audio/mpeg' else 'jpg'),s)
s=re.sub(r'"(/9j/[A-Za-z0-9+/=]+)"',lambda m:'"'+save(m[1],'jpg')+'"',s)
s=s.replace("'data:image/jpeg;base64,'+(SECTION_KEY_IMAGES[current]||(current===91?PRACTICE_IMAGE:DATA.images[current-1]))","SECTION_KEY_IMAGES[current]||(current===91?PRACTICE_IMAGE:DATA.images[current-1])")
assert hashlib.sha256(s.encode()).hexdigest()=='c178e48e4e240dfae506756a67a023ec4432825ac1571d9ea080378a2a089e6a','Website checksum mismatch'
assert len(list((out/'assets').iterdir()))==236
(out/'index.html').write_text(s,encoding='utf-8')
print('Verified exact approved website, 236 assets')
