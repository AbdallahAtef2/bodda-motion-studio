"""Combine consecutive, pre-framed shots and a separate narration. Resolve paths next to the JSON plan."""
import argparse, json, subprocess, tempfile, shutil, math
from pathlib import Path
import bodda_motion as bm

def assemble(plan,output):
    doc=json.loads(plan.read_text(encoding='utf-8-sig'))
    def local(name): return (plan.parent/name).resolve(strict=True)
    shots=doc['shots']
    if not shots or len(shots)>120: raise ValueError('Provide 1 to 120 shots per section')
    voice=local(doc['voice'])
    track=bm.probe(voice)
    a=bm.audio(track)
    if not a: raise ValueError('Narration has no audio stream')
    duration=float(a.get('duration') or track['format']['duration'])
    total=0
    args=[]
    graph=[]
    w,h=bm.SIZES[doc['aspect']]
    for i,entry in enumerate(shots):
        path=local(entry['file'])
        inf=bm.probe(path)
        v=bm.video(inf)
        if [v['width'],v['height']]!=[w,h]: raise ValueError(f'Frame shot {i+1} to {w}x{h} first')
        if bm.audio(inf) and doc.get('replace_clip_audio') is not True:
            raise ValueError('Set replace_clip_audio true only if the separate voice should replace all clip audio')
        start=float(entry.get('in',0))
        seconds=float(entry.get('seconds',bm.length(inf)-start))
        n=round(seconds*30)
        if not math.isfinite(start) or start<0 or n<2 or start+n/30>bm.length(inf)+.025:
            raise ValueError(f'Invalid source range in shot {i+1}')
        args+=['-i',str(path)]
        graph.append(f'[{i}:{v["index"]}]trim=start={start},setpts=PTS-STARTPTS,fps=30,trim=end_frame={n},setsar=1,format=yuv420p[v{i}]')
        total+=n
    if abs(total/30-duration)>.075: raise ValueError(f'Voice {duration:.3f}s, timeline {total/30:.3f}s. Adjust the shots. Narration left intact.')
    graph.append(''.join(f'[v{i}]' for i in range(len(shots)))+f'concat=n={len(shots)}:v=1:a=0[base]')
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        temp=Path(td)/output.name
        out='[base]'
        if doc.get('captions'):
            sub=local(doc['captions'])
            if sub.suffix.lower()!='.srt': raise ValueError('Expected a UTF-8 SRT')
            (Path(td)/'captions.srt').write_text(sub.read_text(encoding='utf-8-sig'),encoding='utf-8')
            margin=55 if h>w else 27
            graph.append(f"[base]subtitles=captions.srt:force_style='FontName=Noto Sans Arabic,FontSize=17,Outline=1,Alignment=2,MarginV={margin},MarginL=18,MarginR=18'[sub]")
            out='[sub]'
        subprocess.run(bm.FF+args+['-i',str(voice),'-filter_complex',';'.join(graph),'-map',out,'-map',f'{len(shots)}:a:0','-c:a','aac','-b:a','192k']+bm.ENC+[str(temp)],cwd=td,check=True)
        bm.qc(temp,dict(mode='narrated sequence',seconds=total/30,size=[w,h],audio=True))
        for f in (temp,temp.with_suffix('.sheet.jpg'),temp.with_suffix('.qc.json')):
            shutil.move(str(f),str(output.parent/f.name))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    out=a.output.resolve()
    if out.suffix.lower()!='.mp4' or any(out.with_suffix(x).exists() for x in ['.mp4','.sheet.jpg','.qc.json']): p.error('Supply a fresh MP4 output')
    assemble(a.plan.resolve(strict=True),out)
