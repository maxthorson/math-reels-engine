import sys,json,subprocess,numpy as np
from scipy.signal import resample_poly
v=sys.argv[1];R=48000
def dec(f,af=None):
    c=['ffmpeg','-v','error','-i',f]+(['-af',af] if af else [])+['-ac','1','-ar',str(R),'-f','f32le','-']
    return np.frombuffer(subprocess.run(c,capture_output=True,check=True).stdout,'f4').astype(float)
j=json.loads(subprocess.run(['node','cues.js',v],capture_output=True,text=True,check=True).stdout)
n=int(j['dur']*R);voice=np.zeros(n);a=dec(f'a/{v}.mp3',f"atempo={j['tempo']}" if j['tempo']!=1 else None)[:n];voice[:len(a)]=a
fx=np.zeros(n)
for c in j['cues']:
    s=dec(f"a/{c['f']}.mp3");pk=int(abs(s).argmax()) if 'run_up' not in c['f'] else int(.6*R)
    i=int(c['t']*R)-pk
    if i<0:s=s[-i:];i=0
    s=s[:n-i];fx[i:i+len(s)]+=s*c['g']
k=int(.02*R);env=np.sqrt(np.convolve(voice**2,np.ones(k*8)/(k*8),'same'))
duck=1-.35*np.clip(env/.12,0,1)
m=voice+fx*duck;fade=int(.4*R);m[-fade:]*=np.linspace(1,0,fade)
print(v,'peak',abs(m).max(),'fx rms/voice rms dB',20*np.log10((fx*duck).std()/voice.std()))
raw=(np.clip(m*.9,-1,1)).astype('f4').tobytes()
for out,x in ((f'{v}_mix.wav',['-c:a','pcm_s16le']),(f'{v}_mix.mp3',['-b:a','192k'])):
    subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(R),'-ac','1','-i','-','-af','loudnorm=I=-15:TP=-1.5:LRA=11','-ar',str(R)]+x+[out],input=raw,check=True)
