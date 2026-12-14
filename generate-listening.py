import json, subprocess, pathlib, numpy as np, soundfile as sf, torch
from kokoro import KPipeline
torch.set_num_threads(2)
p=KPipeline(lang_code='b',device='cpu')
scripts=json.loads(pathlib.Path('listening-scripts.json').read_text())
out=pathlib.Path('listening');out.mkdir(exist_ok=True)
def silence(sec):return np.zeros(int(24000*sec),dtype=np.float32)
def speak(txt,voice):
    chunks=[a.detach().cpu().numpy() if hasattr(a,'detach') else np.asarray(a) for _,_,a in p(txt,voice=voice,speed=0.88) if a is not None]
    if not chunks:raise ValueError(txt)
    return np.concatenate(chunks).astype(np.float32)
for page,body in scripts.items():
    parts=[]; groups=body.splitlines()
    for i,group in enumerate(groups):
        if len(groups)>1:parts += [speak('Dialogue '+str(i+1)+'.','bf_emma'),silence(0.9)]
        for j,line in enumerate(group.split('|')):
            parts += [speak(line,'bf_emma' if j%2==0 else 'bm_george'),silence(0.55)]
        parts += [silence(3.5)]
    audio=np.concatenate(parts)
    audio=np.concatenate([silence(1),audio,silence(8),audio,silence(1)])
    sf.write('/tmp/track.wav',audio,24000)
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i','/tmp/track.wav','-af','loudnorm=I=-18:TP=-1.5:LRA=9','-codec:a','libmp3lame','-b:a','64k',str(out/(page+'.mp3'))],check=True)
    print(page, len(audio)/24000,flush=True)
