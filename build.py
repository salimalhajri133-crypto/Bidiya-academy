from pathlib import Path
import re,base64,hashlib,collections,json
parts=Path('parts')
raw=b'\n'.join(b''.join(p.read_bytes() for p in sorted(parts.glob(f'{i:02d}-*.txt'))) for i in range(1,9))
assert hashlib.sha256(raw).hexdigest()=='a698275a94d16a06209118b16e571831ec31ebefff50773d6e7215f81d44b21f', 'source checksum mismatch'
s=raw.decode('utf-8')
out=Path('public');out.mkdir(exist_ok=True);(out/'assets').mkdir(exist_ok=True)
counts=collections.Counter()
def asset(raw,ext):
    b=base64.b64decode(raw,validate=True)
    name=f'assets/{hashlib.sha256(b).hexdigest()[:24]}.{ext}'
    (out/name).write_bytes(b);counts[ext]+=1
    return name
s=re.sub(r'data:(audio/mpeg|image/jpeg|image/png);base64,([A-Za-z0-9+/]+={0,2})',lambda m:asset(m[2],{'audio/mpeg':'mp3','image/jpeg':'jpg','image/png':'png'}[m[1]]),s)
s=re.sub(r'"(/9j/[A-Za-z0-9+/]{1000,}={0,2})"',lambda m:'"'+asset(m[1],'jpg')+'"',s)
old="paper.src='data:image/jpeg;base64,'+(SECTION_KEY_IMAGES[current]||(current===91?PRACTICE_IMAGE:DATA.images[current-1]));"
new="paper.src=SECTION_KEY_IMAGES[current]||(current===91?PRACTICE_IMAGE:DATA.images[current-1]);"
assert s.count(old)==1;s=s.replace(old,new)
assert counts['mp3']==95 and 'speechSynthesis' not in s
assert hashlib.sha256(s.encode()).hexdigest()=='c178e48e4e240dfae506756a67a023ec4432825ac1571d9ea080378a2a089e6a', 'website checksum mismatch'
(out/'index.html').write_text(s,encoding='utf-8')
print('Verified: 111 pages, 95 unchanged MP3 recordings; assets:',counts)
