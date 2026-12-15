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

# Lightweight viewport controls and on-demand media; original assets stay unchanged.
view_css = "\n.pageViewport{width:100%;overflow-x:auto;direction:ltr;overscroll-behavior-x:contain}\n.pageViewport>.page{width:var(--page-zoom,100%);max-width:none}\n.pageViewport:has(>.page.hidden){display:none}\n.view-controls{display:flex;align-items:center;flex-wrap:wrap;gap:5px;margin-top:7px;padding-top:7px;border-top:1px solid #e0c6f1}\n.view-controls button{font:inherit;font-size:14px;min-height:36px;padding:6px 10px;border:1px solid #8d229f;border-radius:8px;color:#77188f;background:#fff;cursor:pointer}\n.view-controls button:disabled{opacity:.45}\n.view-controls .full-button{margin-inline-start:auto}\nhtml.reading-full main{max-width:none;padding:4px}\nhtml.reading-full header{padding:6px;margin-bottom:4px}\nhtml.reading-full h1{display:none}\nhtml.reading-full .note{display:none}\n@media(max-width:480px){.view-controls button{padding:5px 8px;font-size:13px}.view-controls{gap:4px}}\n@media print{.view-controls{display:none!important}.pageViewport{overflow:visible}.pageViewport>.page{width:100%!important}}\n"
view_js = "\nconst viewport=document.createElement('div');\nviewport.className='pageViewport';\npage.before(viewport);viewport.append(page);\nconst controls=document.createElement('div');\ncontrols.className='view-controls';\ncontrols.setAttribute('role','group');controls.setAttribute('aria-label','تكبير وعرض الملزمة');\ndocument.querySelector('header').append(controls);\nfunction control(label,aria,fn){const b=document.createElement('button');b.type='button';b.textContent=label;b.setAttribute('aria-label',aria);b.onclick=fn;controls.append(b);return b}\nconst levels=[100,125,150,175,200,250,300];let zoomIndex=0;\nconst minus=control('−','تصغير الصفحة',()=>setZoom(zoomIndex-1));\nconst resetZoom=control('100%','إعادة الحجم الطبيعي',()=>setZoom(0));\nconst plus=control('+','تكبير الصفحة',()=>setZoom(zoomIndex+1));\nconst full=control('⛶ ملء الشاشة','تبديل ملء الشاشة',toggleFull);full.className='full-button';\nfunction setZoom(i){const oldWidth=page.offsetWidth||viewport.clientWidth;const center=(viewport.scrollLeft+viewport.clientWidth/2)/Math.max(oldWidth,1);zoomIndex=Math.max(0,Math.min(levels.length-1,i));viewport.style.setProperty('--page-zoom',levels[zoomIndex]+'%');resetZoom.textContent=levels[zoomIndex]+'%';minus.disabled=zoomIndex===0;plus.disabled=zoomIndex===levels.length-1;viewport.scrollLeft=Math.max(0,center*page.offsetWidth-viewport.clientWidth/2)}\nconst rootEl=document.documentElement;\nfunction fullState(on){rootEl.classList.toggle('reading-full',on);full.textContent=on?'⛶ خروج من ملء الشاشة':'⛶ ملء الشاشة';full.setAttribute('aria-pressed',String(on))}\nasync function toggleFull(){if(rootEl.classList.contains('reading-full')){fullState(false);if(document.fullscreenElement&&document.exitFullscreen){try{await document.exitFullscreen()}catch{}}return}fullState(true);if(rootEl.requestFullscreen){try{await rootEl.requestFullscreen()}catch{/* use expanded in-page view on mobile */}}}\ndocument.addEventListener('fullscreenchange',()=>{if(!document.fullscreenElement)fullState(false)});\nsetZoom(0);fullState(false);\npaper.decoding='async';\n$('listenAudio').preload='none';audio.preload='none';\nlet prefetchTimer=0,prefetchImage=null;const prefetched=new Set();\nfunction scheduleNext(){clearTimeout(prefetchTimer);const net=navigator.connection;if(net&&(net.saveData||/^(slow-2g|2g|3g)$/.test(net.effectiveType||'')))return;const next=PAGE_ORDER[PAGE_ORDER.indexOf(current)+1];if(!next||(next>=109&&next<=111))return;const src=SECTION_KEY_IMAGES[next]||(next===91?PRACTICE_IMAGE:DATA.images[next-1]);if(!src||prefetched.has(src))return;const pageAtSchedule=current;prefetchTimer=setTimeout(()=>{if(current!==pageAtSchedule)return;prefetchImage=new Image();prefetchImage.decoding='async';prefetchImage.fetchPriority='low';prefetchImage.onload=()=>prefetched.add(src);prefetchImage.src=src},400)}\npaper.addEventListener('load',scheduleNext);\n"
# Fit the entire page (not just browser fullscreen) using the actual image aspect ratio.
view_css += "\nhtml.fit-whole-page .pageViewport>.page{width:var(--fit-width,100%);margin-inline:auto}\nhtml.fit-whole-page .note,html.fit-whole-page .foot{display:none}\nhtml.fit-whole-page main{max-width:none;padding:4px}\nhtml.fit-whole-page header{padding:6px;margin-bottom:4px}\nhtml.fit-whole-page h1{display:none}\n.view-controls button[aria-pressed=\"true\"]{background:#8513a8;color:white}\n@media print{html.fit-whole-page .pageViewport>.page{width:100%!important}}\n"
view_js += "\nlet fitWhole=false,fitFrame=0;\nconst fitButton=control('▣ ملء الصفحة','عرض الصفحة كاملة دون تمرير',()=>{if(fitWhole){setZoom(0);return}setFit(true);window.scrollTo(0,0);queueFit()});\ncontrols.insertBefore(fitButton,full);\nfunction setFit(on){fitWhole=on;rootEl.classList.toggle('fit-whole-page',on);fitButton.setAttribute('aria-pressed',String(on));if(!on)viewport.style.removeProperty('--fit-width');else{resetZoom.textContent='عرض كامل';minus.disabled=false;plus.disabled=false}}\nfunction fitPage(){if(!fitWhole||page.classList.contains('hidden')||!paper.complete||!paper.naturalWidth||!paper.naturalHeight)return;const availableHeight=Math.max(1,Math.floor((window.visualViewport?window.visualViewport.height:window.innerHeight)-(viewport.getBoundingClientRect().top+window.scrollY)-6));const w=Math.min(viewport.clientWidth,Math.floor(availableHeight*paper.naturalWidth/paper.naturalHeight));viewport.style.setProperty('--fit-width',Math.max(1,w)+'px');viewport.scrollLeft=0}\nfunction queueFit(){if(!fitWhole)return;cancelAnimationFrame(fitFrame);fitFrame=requestAnimationFrame(fitPage)}\npaper.addEventListener('load',queueFit);\nwindow.addEventListener('resize',queueFit);\nif(window.visualViewport)window.visualViewport.addEventListener('resize',queueFit);\ndocument.addEventListener('fullscreenchange',queueFit);\nif(typeof ResizeObserver!=='undefined'){const fitObserver=new ResizeObserver(queueFit);fitObserver.observe(document.querySelector('header'));fitObserver.observe($('listenbar'))}\nfitButton.setAttribute('aria-pressed','false');\n"
view_js = view_js.replace('function setZoom(i){','function setZoom(i){if(typeof fitButton!=="undefined"&&fitWhole)setFit(false);')
# Initialize zoom before fit controls exist without accessing their lexical bindings.
view_js = view_js.replace('setZoom(0);fullState(false);','minus.disabled=true;fullState(false);')
assert '</style>' in html and 'go(1);\n</script>' in html
html=html.replace('</style>',view_css+'</style>',1)
html=html.replace('go(1);\n</script>',view_js+'\ngo(1);\n</script>',1)
# Keep overlays aligned while zooming, and start each new page at its left edge.
html=html.replace('refresh();window.scrollTo(0,0)}','refresh();viewport.scrollLeft=0;window.scrollTo(0,0);queueFit()}',1)

(dist/'index.html').write_text(html,encoding='utf-8')
js=re.findall(r'<script[^>]*>(.*?)</script>',html,re.S)
if shutil.which('node'):
    for i,code in enumerate(js):
        path=root/('syntax-'+str(i)+'.js');path.write_text(code,encoding='utf-8')
        subprocess.run(['node','--check',str(path)],check=True);path.unlink()
manifest={'pages':111,'audio_entries':counts['mp3'],'image_entries':counts['jpg']+counts['png']+counts['webp'],'unique_assets':len(list(assets.iterdir()))}
(dist/'verification.json').write_text(json.dumps(manifest),encoding='utf-8')
print(manifest)
