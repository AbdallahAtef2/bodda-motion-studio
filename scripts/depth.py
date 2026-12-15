"""Render an aligned depth plate. Automatic estimation is explicit and local by default."""
import argparse, sys, os, subprocess, tempfile, shutil
from pathlib import Path
from PIL import Image, ImageOps
import bodda_motion as bm

def render(a):
    from depthflow.scene import DepthScene
    class Dolly(DepthScene):
        def update(self):
            t=min(1,max(0,self.tau))
            u=t*t*(3-2*t)
            self.state.isometric=.55
            self.state.steady=.20
            self.state.height=.15+a.strength*.04*u
            self.state.zoom=.965
            self.state.offset=(a.strength*.30*(u-.5),a.strength*.035*(u-.5))
    scene=Dolly(backend='headless')
    scene.ffmpeg.h264(preset='veryfast')
    image=ImageOps.exif_transpose(Image.open(a.image)).convert('RGB')
    depth=ImageOps.exif_transpose(Image.open(a.map)).convert('L') if a.map else None
    scene.input(image=image,depth=depth)
    w,h=bm.SIZES[a.aspect]
    scene.main(time=a.seconds,fps=30,width=w,height=h,output=a.output.resolve(),turbo=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('output',type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--map',type=Path,help='Aligned grayscale depth, near white')
    g.add_argument('--estimate',action='store_true',help='Depth Anything V2 Small. Requires cached weights or explicit --download.')
    p.add_argument('--download',action='store_true',help='Allow downloading model weights for estimation')
    p.add_argument('--seconds',type=float,default=4)
    p.add_argument('--strength',type=float,default=1)
    p.add_argument('--aspect',choices=bm.SIZES,default='16:9')
    p.add_argument('--strict',action='store_true',help='Return an error instead of 2D fallback')
    p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args()
    if not .2<=a.seconds<=60 or not 0<=a.strength<=1: p.error('Seconds 0.2..60, strength 0..1')
    if a.download and not a.estimate: p.error('--download needs --estimate')
    a.output=a.output.resolve()
    if a.output.suffix.lower()!='.mp4' or any(a.output.with_suffix(ext).exists() for ext in ['.mp4','.sheet.jpg','.qc.json']): p.error('Use a fresh .mp4 path')
    im=ImageOps.exif_transpose(Image.open(a.image))
    if getattr(im,'is_animated',False): p.error('Use a still image')
    if a.map:
        d=ImageOps.exif_transpose(Image.open(a.map)).convert('L')
        if d.size!=im.size or d.getextrema()[0]==d.getextrema()[1]: p.error('Supply a non-flat map matching the image dimensions')
    w,h=bm.SIZES[a.aspect]
    if abs(im.width/im.height-w/h)>.005: p.error('Prepare image and depth map in the requested aspect ratio first')
    if not a.download: os.environ['HF_HUB_OFFLINE']='1'
    if a.worker: return render(a)
    with tempfile.TemporaryDirectory(dir=a.output.parent) as td:
        tmp=Path(td)/a.output.name
        args=[sys.executable,str(Path(__file__).resolve()),str(a.image),str(tmp),'--worker',
              '--seconds',str(a.seconds),'--strength',str(a.strength),'--aspect',a.aspect]
        args+=['--map',str(a.map)] if a.map else ['--estimate']
        if a.download: args+=['--download']
        try:
            subprocess.run(args,check=True,timeout=max(300,round(a.seconds*90)))
            bm.qc(tmp,dict(mode='DepthFlow supplied map' if a.map else 'DepthFlow estimated',size=[w,h],seconds=a.seconds,audio=False))
        except (subprocess.SubprocessError,ValueError,OSError,StopIteration) as e:
            if a.strict: raise
            print('DepthFlow failed. Using 2D push.',e,file=sys.stderr)
            subprocess.run([sys.executable,str(Path(bm.__file__)), 'shot',str(a.image),str(a.output),
                            '--aspect',a.aspect,'--move','push','--seconds',str(a.seconds)],check=True)
            return
        for f in Path(td).iterdir(): shutil.move(str(f),str(a.output.parent/f.name))

if __name__=='__main__': main()
