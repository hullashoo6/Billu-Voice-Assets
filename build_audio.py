import sys,subprocess,json,wave,zipfile,hashlib,math
from pathlib import Path
import numpy as np,imageio_ffmpeg
root=Path.cwd(); pack=root/'pack';(pack/'android_raw').mkdir(exist_ok=True);(pack/'wav').mkdir(exist_ok=True)
ff=imageio_ffmpeg.get_ffmpeg_exe()
cases=[
('billu_meow_hello','archos',.905,1.47,-5.0,'short greeting'),
('billu_meow_curious','archos',1.79,2.43,-6.0,'higher reply'),
('billu_meow_soft','archos',7.54,8.48,-8.0,'softer, longer reply'),
('billu_purr_rest','mukuh',11.00,15.20,-10.0,'gentle one-shot purr')]
rate=44100
def run(args,**kw):
 return subprocess.run([ff,'-v','error','-y',*args],check=True,**kw)
def db(x):return 20*math.log10(max(1e-9,x))
clips={}
preview=[]
for name,src,a,b,peak,note in cases:
 dur=b-a; prefix='highpass=f=100,lowpass=f=9500' if src=='archos' else 'highpass=f=26,lowpass=f=1450,equalizer=f=240:t=q:w=0.8:g=3'
 fade=(.015,.075) if src=='archos' else (.18,.3)
 filt=f'{prefix},afade=t=in:st=0:d={fade[0]},afade=t=out:st={dur-fade[1]:.4f}:d={fade[1]}'
 s=run(['-ss',str(a),'-i',f'sources/{src}.mp3','-t',str(dur),'-ac','1','-ar',str(rate),'-af',filt,'-f','f32le','-'],capture_output=True).stdout
 x=np.frombuffer(s,np.float32).copy()
 x*=10**(peak/20)/np.max(np.abs(x)); pcm=np.int16(np.round(x*32767))
 assert len(pcm)>.4*rate and np.max(np.abs(pcm))<32760
 with wave.open(str(pack/'wav'/f'{name}.wav'),'wb') as wf:
  wf.setnchannels(1);wf.setsampwidth(2);wf.setframerate(rate);wf.writeframes(pcm.tobytes())
 ogg=pack/'android_raw'/f'{name}.ogg'
 run(['-i',str(pack/'wav'/f'{name}.wav'),'-c:a','libvorbis','-q:a','5',str(ogg)])
 dec=run(['-i',str(ogg),'-f','f32le','-'],capture_output=True).stdout
 dx=np.frombuffer(dec,np.float32);assert abs(len(dx)-len(x))<rate*.03 and max(abs(dx))<.99
 row={'file':'android_raw/'+ogg.name,'duration_ms':round(len(pcm)*1000/rate),'decoded_peak_dbfs':round(db(float(max(abs(dx)))),1),'source_start_s':a,'source_end_s':b,'note':note,'license':'CC0-1.0','source_url':('https://freesound.org/people/Archos/sounds/488750/' if src=='archos' else 'https://freesound.org/people/mukuh/sounds/150099/')}
 if src=='archos':
  n=882
  levels=[float(np.sqrt(np.mean(x[k:k+n]**2))) for k in range(0,len(x),n)]
  top=max(levels);row['mouth_activity_20ms']=[round(min(1,y/top),3) for y in levels]
 clips[name]=row;preview.append(pcm)
 print(name,row['duration_ms'],row['decoded_peak_dbfs'],ogg.stat().st_size)
mont=np.concatenate([np.zeros(rate//7,dtype=np.int16)]+[p for x in preview for p in (x,np.zeros(int(rate*.45),dtype=np.int16))])
out=root/'Billu-Cat-Sounds-Preview.mp3'
run(['-f','s16le','-ac','1','-ar',str(rate),'-i','-','-b:a','128k',str(out)],input=mont.tobytes())
run(['-i',str(out),'-f','null','-'])
data={'schema':'billu.cat_audio.v1','channels':1,'sample_rate_hz':rate,'meow_variants':[n for n in clips if '_meow_' in n],'rest_purr':'billu_purr_rest','clips':clips,'command_aliases':{'meow':['बिल्लू, म्याऊँ करो','म्याऊँ करो','म्याऊं करो','meow'],'purr':['घरघराओ','purr']},'policy':{'avoid_immediate_repeat':True,'overlap_max':1,'min_retrigger_ms':700,'autoplay':False}}
(pack/'billu-cat-audio.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')

