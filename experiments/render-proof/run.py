"""Run from this directory. Each command writes only under outputs/proof."""
from pathlib import Path
import os, sys, time, json, subprocess, resource, shutil, hashlib

src=Path(__file__).resolve().parent
out=src.parents[1]/'outputs/proof'
out.mkdir(parents=True,exist_ok=True)
os.chdir(out)
os.environ['PWD']=str(out)
os.environ['XDG_CACHE_HOME']=str(out/'cache')
os.environ['XDG_CONFIG_HOME']=str(out/'config')
def run(name,args):
    start=time.monotonic()
    with open(name+'.log','w') as log:
        code=subprocess.call(list(map(str,args)),stdout=log,stderr=subprocess.STDOUT)
    row=dict(stage=name,seconds=round(time.monotonic()-start,3),status=code,
             free=shutil.disk_usage('.').free,peak_child_rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    print(row,flush=True)
    with open('metrics.jsonl','a') as f:
        print(json.dumps(row),file=f)
    if code:
        raise SystemExit(Path(name+'.log').read_text()[-1500:])
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
bl=['blender','-b',str(out/'dummy.blend'),'-t','2','--python-exit-code','1']
ff=['ffmpeg','-y','-loglevel','error']
def render(folder,percent,frames,label):
    Path(folder).mkdir(exist_ok=True)
    run(label,bl+['--python-expr',f'import bpy; bpy.context.scene.render.resolution_percentage={percent}',
                  '-o',out/folder/'####','-f',frames])
stage=sys.argv[1]
if stage=='check':
    run('build',bl[:2]+bl[3:]+['-P',src/'scene.py'])
    render('poses',25,'1,61,148','poses')
if stage=='preview':
    render('preview',50,','.join(map(str,range(1,181,2))),'preview')
    run('preview_encode',ff+['-framerate',15,'-pattern_type','glob','-i','preview/*.png',
                             '-c:v','libx264','-pix_fmt','yuv420p','preview.mp4'])
def snapshot():
    return {str(p):[digest(p),p.stat().st_mtime_ns] for p in sorted(Path('frames').glob('*.png'))}
if stage=='pause':
    assert not snapshot(), 'Use a fresh output directory for a new proof'
    render('frames',100,'1..12','first12')
    saved=snapshot()
    assert len(saved)==12
    Path('checkpoint.json').write_text(json.dumps(dict(source=digest(Path('dummy.blend')),files=saved)))
if stage=='resume':
    checkpoint=json.loads(Path('checkpoint.json').read_text())
    assert checkpoint['source']==digest(Path('dummy.blend'))
    old=checkpoint['files']
    before=snapshot()
    assert all(before.get(k)==v for k,v in old.items())
    missing=[i for i in range(1,181) if f'frames/{i:04}.png' not in before]
    if missing:
        render('frames',100,','.join(map(str,missing)),'remainder')
    after=snapshot()
    assert len(after)==180 and all(after[k]==v for k,v in before.items())
    Path('recovery.json').write_text(json.dumps(dict(preserved=len(before),rendered=len(missing),total=len(after))))
if stage=='rig':
    run('rig',bl+['-P',src/'verify_scene.py'])
if stage=='finish':
    import math, wave, struct
    cues=json.loads((src/'cues.json').read_text())
    rate=48000
    sound=[0.0]*(6*rate)
    # Isolated sync pips and short damped impact sounds, no voice track.
    for sec,hz,duration,volume in [(a,h,.115,.23) for a,_,_,h in cues]+[
            (i/2,106,.075,.17) for i in range(3,9)]+[(4.7,940,.08,.14),(5.35,940,.08,.14)]:
        for i in range(round(duration*rate)):
            t=i/rate
            sound[round(sec*rate)+i]+=volume*math.sin(2*math.pi*hz*t)*min(1,t*350)*(1-t/duration)**2
    with wave.open('sync.wav','wb') as wav:
        wav.setparams((1,2,rate,0,'NONE',''))
        wav.writeframes(struct.pack('<%dh'%len(sound),*(int(x*32767) for x in sound)))
    ass="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cue,DejaVu Sans,69,&H00FFFFFF,&H00FFFFFF,&H00362313,&H00362313,-1,0,0,0,100,100,0,0,3,13,0,2,40,40,108,1
Style: Title,DejaVu Sans,41,&H00FFFFFF,&H00FFFFFF,&H00362313,&H00362313,-1,0,0,0,100,100,5,0,1,0,0,8,30,30,110,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
Dialogue: 0,0:00:00.00,0:00:06.00,Title,,0,0,0,,MOTION TEST   /   01
"""
    for a,z,label,hz in cues:
        ass+=f'Dialogue: 0,0:00:0{a}.00,0:00:0{z}.00,Cue,,0,0,0,,{label}\n'
    Path('cues.ass').write_text(ass)
    run('encode',ff+['-framerate',30,'-start_number',1,'-i','frames/%04d.png','-i','sync.wav',
                     '-vf','ass=cues.ass','-c:v','libx264','-preset','veryfast','-crf',16,
                     '-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','motion.mp4'])
    run('poster',ff+['-ss','4.9','-i','motion.mp4','-frames:v',1,'poster.png'])
    run('strip',ff+['-i','motion.mp4','-vf',
        "select='eq(n,15)+eq(n,60)+eq(n,104)+eq(n,147)+eq(n,179)',scale=270:480,tile=5x1",
        '-frames:v',1,'review.png'])
if stage=='qa':
    run('validation',[sys.executable,src/'qa.py'])
