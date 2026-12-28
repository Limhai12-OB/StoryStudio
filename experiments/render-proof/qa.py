"""Validate the encoded clip and recovery evidence in the output directory."""
from pathlib import Path
from array import array
from statistics import mean
import hashlib, json, subprocess as sp, struct

video=Path('motion.mp4')
assert video.stat().st_size>0
probe=sp.check_output(['ffprobe','-v','error','-count_frames','-show_format','-show_streams',
                      '-of','json',video])
Path('probe.json').write_bytes(probe)
info=json.loads(probe)
assert 'mp4' in info['format']['format_name'].split(',')
v,a=info['streams']
assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['nb_read_frames'])==(
        'h264',1080,1920,'30/1','180')
assert a['codec_name']=='aac' and a['sample_rate']=='48000'
for stream in (v,a):
    assert float(stream['start_time'])==0 and abs(float(stream['duration'])-6)<.034
for i in range(1,181):
    with open(f'frames/{i:04}.png','rb') as f:
        assert struct.unpack('>II',f.read(24)[16:24])==(1080,1920)
for name,(digest,mtime) in json.loads(Path('checkpoint.json').read_text())['files'].items():
    p=Path(name)
    assert p.stat().st_mtime_ns==mtime and hashlib.sha256(p.read_bytes()).hexdigest()==digest
def decode(*args):
    return sp.check_output(['ffmpeg','-v','error','-xerror','-i',video,*args])
decode('-map','0','-f','null','-')
pcm=array('h',decode('-vn','-f','s16le','-'))
peaks=[]
for sec in (0,1,4):
    start=sec*48000
    peak=max(map(abs,pcm[start:start+4800]))
    assert peak>3000
    if sec:
        assert max(map(abs,pcm[start-2400:start-240]))<300
    peaks.append(peak)
assert max(map(abs,pcm))<32000
pixels=decode('-an','-vf','scale=108:192','-pix_fmt','gray','-f','rawvideo','-')
size=108*192
assert len(pixels)==180*size
frames=[pixels[i:i+size] for i in range(0,len(pixels),size)]
luma=[mean(f) for f in frames]
assert min(luma)>30
# Compare central image region only, excluding the title and captions.
def delta(i,j):
    return mean(abs(x-y) for x,y in zip(frames[i][4320:16200],frames[j][4320:16200]))
motion=[delta(i,i+10) for i in range(30,120,10)]
assert min(motion)>1
# White glyphs inside a dark caption panel. Width of each panel identifies cue changes.
widths=[]
for frame in frames:
    rows=[frame[j*108:(j+1)*108] for j in range(173,182)]
    widths.append(max(sum(c<85 for c in row) for row in rows))
    assert max(map(max,rows))>190
ranges=[(min(t),max(t)) for t in (widths[:30],widths[30:120],widths[120:])]
print('caption spans',ranges,flush=True)
assert ranges[0][0]>7 and ranges[0][1]<ranges[2][0] and ranges[2][1]<ranges[1][0]
Path('qa.json').write_text(json.dumps(dict(full_decode=True,native_frames=180,
    min_mean_luma=min(luma),walk_deltas=motion,cue_widths=ranges,
    sync_peaks=peaks,peak_pcm=max(map(abs,pcm)),distinct_frames=len(set(frames)),
    mp4_sha256=hashlib.sha256(video.read_bytes()).hexdigest()),indent=2))
