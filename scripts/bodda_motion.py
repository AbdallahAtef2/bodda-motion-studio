"""Bodda Motion 0.5 • independent helper for both Motion Studio workflows.
Python 3.10+, FFmpeg with libx264 and ffprobe on PATH. No cloud calls.
  python bodda_motion.py check
  python bodda_motion.py shot photo.jpg take.mp4 --aspect 16:9 --move drift --seconds 4
  python bodda_motion.py shot clip.mp4 portrait.mp4 --aspect 9:16
  python bodda_motion.py shot photo.jpg focus.mp4 --framing fill --focus 0.8 0.4
  python bodda_motion.py demo sample.mp4
  python bodda_motion.py qc sample.mp4
Demo uses Pillow with libraqm + Noto Sans Arabic Bold and DejaVu Sans Mono Bold.
Set BODDA_ARABIC and BODDA_MONO to font paths if fc-match is unavailable.
Media inputs must be local. Use --still for single-frame formats not detected.
Video keeps its whole timeline and first audio stream. Camera moves apply to stills.
Fit protects the composition. Fill intentionally crops around a manual focal point.
Review the QC sheet and the actual video. Technical checks cannot judge the edit.
"""
import argparse, json, math, os, shutil, subprocess as sp, sys, tempfile
from pathlib import Path
from functools import lru_cache

FPS = 30
SIZES = {'9:16': (1080,1920), '16:9': (1920,1080)}
FF = ['ffmpeg','-nostdin','-v','error','-xerror','-n']
ENC = ['-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart']

def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

def video(info):
    return next(s for s in info['streams'] if s['codec_type']=='video' and not s.get('disposition',{}).get('attached_pic'))

def audio(info):
    return next((s for s in info['streams'] if s['codec_type']=='audio'),None)

def length(info):
    return float(video(info).get('duration') or info['format'].get('duration') or 0)

def check():
    found = {k:shutil.which(k) for k in ['ffmpeg','ffprobe','depthflow','node','blender']}
    found['python']=sys.version.split()[0]
    if found['ffmpeg']:
        found['libx264']=' libx264 ' in sp.check_output(['ffmpeg','-hide_banner','-encoders'],text=True)
    try:
        from PIL import features
        found['raqm']=features.check('raqm')
        found['demo_fonts']=[font(ar,38).getname() for ar in [True,False]]
    except (OSError,ImportError,RuntimeError) as err:
        found['demo_problem']=str(err)
    print(json.dumps(found,ensure_ascii=False,indent=2))
    if not (found['ffprobe'] and found.get('libx264')):
        raise SystemExit('Need ffmpeg with libx264 and ffprobe')

def camera(move, frames, w, h):
    t=f'(on/{max(1,frames-1)})'
    s=f'({t}*{t}*(3-2*{t}))'
    x='(iw-iw/zoom)/2'
    y='(ih-ih/zoom)/2'
    z='1'
    if move=='push': z=f'1+0.08*{s}'
    if move=='pull': z=f'1.08-0.08*{s}'
    if move in ['pan_up','pan_down']:
        z='1.08'
        y='(ih-ih/zoom)*'+(s if move=='pan_down' else f'(1-{s})')
    if move=='drift':
        z=f'1.04+0.04*{s}'
        x+=f'+22*sin(2*PI*{t})'
        y+=f'+16*cos(2*PI*{t})'
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={w}x{h}:fps={FPS},setsar=1"

def shot(a,dest):
    src=a.source.resolve(strict=True)
    info=probe(src)
    v=video(info)
    fmt=info['format']['format_name']
    still=a.still or (fmt.endswith('_pipe') or fmt=='image2') and not length(info)
    w,h=SIZES[a.aspect]
    frames=round(a.seconds*FPS)
    if still and not 2<=frames<=FPS*60: raise ValueError('Choose 2 frames through 60 seconds')
    if not still and a.move is not None: raise ValueError('Camera presets are for stills. Omit --move for clips.')
    if not still and not length(info): raise ValueError('Unknown duration. Verify source or use --still for a photo.')
    if not all(0<=x<=1 for x in a.focus): raise ValueError('Focus coordinates must be 0 to 1')
    move=(a.move or 'push') if still else 'none'
    W,H=(2*w,2*h) if still and move!='none' else (w,h)
    base=f"[0:{v['index']}]scale=trunc(iw*sar/2)*2:ih,setsar=1,"
    if a.framing=='fill':
        x,y=a.focus
        graph=base+f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:'clip(iw*{x}-ow/2,0,iw-ow)':'clip(ih*{y}-oh/2,0,ih-oh)',setsar=1"
    else:
        # Preserve every edge, with breathing room for the full camera path.
        pad=0.84 if move in ['pan_up','pan_down'] else 0.89 if move!='none' else 1
        mw,mh=int(W*pad/2)*2,int(H*pad/2)*2
        graph=(base+"split=2[bg][fg];"
               f"[bg]scale={W//4}:{H//4}:force_original_aspect_ratio=increase,crop={W//4}:{H//4},"
               f"gblur=sigma=18,eq=brightness=-0.20,scale={W}:{H},setsar=1[b];"
               f"[fg]scale={mw}:{mh}:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[f];"
               "[b][f]overlay=(W-w)/2:(H-h)/2:shortest=1,setsar=1")
    extra=[]
    if still:
        graph+=','+camera(move,frames,w,h)
        extra=['-frames:v',str(frames),'-an']
    else:
        graph+=f',fps={FPS}'
        extra=['-map','0:a:0?','-c:a','aac','-b:a','192k']
    sp.run(FF+['-i',str(src),'-filter_complex',graph+'[out]','-map','[out]']+extra+ENC+[str(dest)],check=True)
    return dict(mode='2D photo' if still else 'clip',move=move,framing=a.framing,
                seconds=frames/FPS if still else length(info),audio=not still and audio(info) is not None,
                size=[w,h])

def qc(path,expect=None):
    info=probe(path)
    v=video(info)
    s=audio(info)
    d=length(info)
    if d<=0: raise ValueError('No video duration')
    result=dict(file=path.name,seconds=d,size=[v['width'],v['height']],fps=v['avg_frame_rate'],
                audio=bool(s),expected=expect,warnings=[],errors=[])
    if expect:
        if abs(d-expect['seconds'])>0.08: result['errors'].append('duration changed')
        for key in ['size','audio']:
            if expect[key]!=result[key]: result['errors'].append(key+' mismatch')
    if s and s.get('duration') and abs(float(s['duration'])-d)>0.12:
        result['warnings'].append('Check sound and picture endpoints')
    # Decode the full stream to expose corrupt frames. Make a separate visual sampling sheet.
    sp.run(FF+['-i',str(path),'-map','0:v:0','-map','0:a:0?','-f','null','-'],check=True)
    with tempfile.TemporaryDirectory() as td:
        for i,f in enumerate([0,.25,.5,.75,1]):
            t=max(0,(d-min(.1,d/2))*f)
            sp.run(FF+['-ss',str(t),'-i',str(path),'-frames:v','1','-vf','scale=300:-2',
                       str(Path(td)/f'{i}.png')],check=True)
        sp.run(FF+['-i',str(Path(td)/'%d.png'),'-vf','tile=5x1:padding=4','-frames:v','1',
                   str(path.with_suffix('.sheet.jpg'))],check=True)
    report=json.dumps(result,indent=2)
    path.with_suffix('.qc.json').write_text(report,encoding='utf-8')
    print(report)
    if result['errors']: raise ValueError('Failed media checks')

@lru_cache(None)
def font(ar,size):
    from PIL import ImageFont
    family='Noto Sans Arabic' if ar else 'DejaVu Sans Mono'
    p=os.environ.get('BODDA_ARABIC' if ar else 'BODDA_MONO')
    if not p and shutil.which('fc-match'):
        p=sp.check_output(['fc-match',family+':style=Bold','-f','%{file}'],text=True)
    if not p: raise RuntimeError('Set BODDA_ARABIC and BODDA_MONO to font paths')
    return ImageFont.truetype(p,size)

def demo(dest):
    """Clear Stack COUNT example. Timings and table values are editable here."""
    from PIL import Image,ImageDraw,features
    if not features.check('raqm'): raise RuntimeError('Demo needs Pillow with libraqm')
    W,H=1080,1920
    rows=['Salma',None,'Omar']
    starts=[1.5,5.0]
    dur=10
    mint='#52F0C8'
    gold='#FFBA72'
    white='#F1F6FF'
    mist='#99ABC4'
    bg=Image.new('RGB',(W,H),'#091123')
    b=ImageDraw.Draw(bg)
    for y in range(H):
        k=(1-y/H)**3
        b.line((0,y,W,y),fill=(int(7+6*k),int(15+21*k),int(31+24*k)))
    for x in range(0,W,54):
        for y in range(0,H,54):
            b.ellipse((x,y,x+2,y+2),fill='#233750')
    def smooth(t):
        t=max(0,min(1,t))
        return t*t*(3-2*t)
    def frame(t):
        im=bg.copy()
        draw=ImageDraw.Draw(im)
        def label(x,y,txt,size,color=white,ar=False,anchor='mm'):
            draw.text((x,y),txt,font=font(ar,size),fill=color,anchor=anchor,direction='rtl' if ar else 'ltr')
        def box(x,y,w,h,fill,outline=None,r=30,stroke=2):
            draw.rounded_rectangle((x,y,x+w,y+h),r,fill=fill,outline=outline,width=stroke)
        for i in range(3):
            z=180-13*i
            draw.polygon([(88,z),(115,z-12),(142,z),(115,z+12)],fill=[mint,'#0C2034',mint][i],outline=mint,width=3)
        label(166,170,'CLEAR STACK',35,white,anchor='lm')
        label(967,170,'SQL  /  01',30,mint,anchor='rm')
        label(540,320+int(28*(1-smooth(t/.42))),'كل واحدة هترجّع كام؟',76,white,True)
        box(86,453,908,507,'#101F36','#2D435E',36)
        label(135,512,'users',40,mint,anchor='lm')
        label(934,512,'03 ROWS',29,mist,anchor='rm')
        draw.line((87,569,993,569),fill='#2D435E',width=2)
        label(205,617,'id',32,mist)
        label(388,617,'name',32,mist,anchor='lm')
        draw.line((320,594,320,933),fill='#2D435E',width=2)
        phase=0 if t<starts[1] else 1
        tau=t-starts[phase]
        color=[mint,gold][phase]
        current=int(tau/.72) if 0<=tau<2.16 else -1
        for j,val in enumerate(rows):
            y=709+92*j
            if j==current:
                prog=smooth((tau-j*.72)/.27)
                box(110,y-40,int(80+775*prog),80,'#153C41' if phase==0 else '#392F30',color,16)
            label(205,y,str(j+1),42,white)
            label(388,y,val or 'NULL',44,white if val else gold,anchor='lm')
            if tau>=j*.72+.26:
                hit=phase==0 or val is not None
                label(891,y,'+1' if hit else '+0',39,color if hit else mist)
        for p,expr in enumerate(['COUNT(*)','COUNT(name)']):
            x=86+465*p
            elapsed=t-starts[p]
            col=[mint,gold][p]
            active=0<=elapsed<3.4
            box(x,1015,443,299,'#12243A' if active else '#0E1B30',col if active else '#30455F',34,4)
            label(x+222,1090,expr,49,col)
            hits=[j*.72+.26 for j,v in enumerate(rows) if p==0 or v is not None]
            n=sum(elapsed>=tick for tick in hits)
            pulse=max([0]+[max(0,1-abs(elapsed-tick-.10)/.14) for tick in hits])
            label(x+222,1210,'?' if elapsed<0 else str(n),int(122+18*pulse),white if elapsed<0 else col)
        cues=[(0,'ركّز في الصف التاني',mist),(1.5,'بنعدّ كل الصفوف',mint),
              (5,'بنعدّ الأسماء بس',gold),(5.72,'الاسم هنا ناقص',gold),
              (6.44,'عندنا اسمين بس',gold),(8,'٣ صفوف، لكن اسمين بس',white)]
        start,txt,ink=[c for c in cues if t>=c[0]][-1]
        label(540,1454+int(14*(1-smooth((t-start)/.2))),txt,57,ink,True)
        box(106,1582,868,8,'#253852',r=4)
        box(106,1582,max(8,int(868*t/dur)),8,mint,r=4)
        return im
    cmd=FF+['-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-framerate',str(FPS),
            '-i','pipe:0','-an']+ENC+[str(dest)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for i in range(FPS*dur):
            proc.stdin.write(frame(i/FPS).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('Demo encode failed')
    return dict(mode='silent SQL graphic',seconds=dur,size=[W,H],audio=False)

def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    subs=p.add_subparsers(dest='cmd',required=True)
    subs.add_parser('check')
    q=subs.add_parser('qc')
    q.add_argument('output',type=Path)
    d=subs.add_parser('demo')
    d.add_argument('output',type=Path)
    s=subs.add_parser('shot')
    s.add_argument('source',type=Path)
    s.add_argument('output',type=Path)
    s.add_argument('--aspect',choices=SIZES,default='9:16')
    s.add_argument('--seconds',type=float,default=5,help='Still duration only')
    s.add_argument('--still',action='store_true',help='Explicitly treat input as a still')
    s.add_argument('--move',choices=['push','pull','pan_up','pan_down','drift','none'])
    s.add_argument('--framing',choices=['fit','fill'],default='fit')
    s.add_argument('--focus',nargs=2,type=float,default=(.5,.5),help='Manual x y coordinates from 0 to 1 in fill mode')
    a=p.parse_args()
    if a.cmd=='check': return check()
    path=a.output.resolve()
    if a.cmd!='qc' and path.suffix.lower()!='.mp4': p.error('Use an MP4 output')
    for item in [path.with_suffix('.sheet.jpg'),path.with_suffix('.qc.json')]+([] if a.cmd=='qc' else [path]):
        if item.exists(): p.error('Choose a new filename. Already exists: '+str(item))
    if a.cmd=='qc': return qc(path)
    with tempfile.TemporaryDirectory(dir=path.parent) as td:
        tmp=Path(td)/path.name
        expect=demo(tmp) if a.cmd=='demo' else shot(a,tmp)
        qc(tmp,expect)
        for f in Path(td).iterdir(): shutil.move(str(f),str(path.parent/f.name))

if __name__=='__main__':
    main()
