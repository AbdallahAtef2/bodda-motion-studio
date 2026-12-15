"""Draw a reproducible dusk landscape and its matching geometric depth plate."""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from pathlib import Path
import sys, random, math
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path('plates')
out.mkdir(exist_ok=True)
if any((out/name).exists() for name in ('lake.png','depth.png')): raise SystemExit('Use an empty destination')
rng=random.Random(27)
W,H=1920,1080
Y,X=np.mgrid[:H,:W]
colors=np.array([(16,26,62),(43,68,115),(180,100,115),(255,168,111),(255,217,153),(68,102,133),(12,27,54)])
sky=np.stack([np.interp(Y,[0,222,421,550,680,740,1080],v) for v in colors.T],axis=2)
dist=((X-1120)**2+(Y-480)**2)**.5
sky+=np.exp(-dist[:,:,None]/200)*np.array([92,57,12])
sky[dist<102]=[255,238,177]
im=Image.fromarray(sky.clip(0,255).astype('uint8'))
dep=Image.new('L',(W,H),8)
art=ImageDraw.Draw(im)
z=ImageDraw.Draw(dep)
for i in range(270):
    x,y=rng.randrange(W),rng.randrange(320)
    r=rng.choice([0,1,1,1,2])
    art.ellipse((x-r,y-r,x+r,y+r),fill=rng.choice(['#7286a4','#b1bacd','#ffe6b7']))
for j,(base,col,gray) in enumerate([(552,'#ac677a',40),(605,'#754e72',64),(690,'#403858',95),(772,'#222b47',124)]):
    edge=[(0,800)]
    for x in range(0,W+1,2):
        y=base-abs(x-1110)*(.19+.045*j)+sum(math.sin(x/k+1.9*j+k)*k**.71 for k in (290,105,42,13,5,2)) + rng.uniform(-3,3)
        edge.append((x,min(785,int(y))))
    edge.append((W,820))
    art.polygon(edge,fill=col)
    z.polygon(edge,fill=gray)
    if j==3:
        for x,y in edge[1:-1:2]:
            h=rng.randint(5,30)
            for ctx,c in [(art,col),(z,gray)]: ctx.polygon([(x-4,y+6),(x,y-h),(x+5,y+6)],fill=c)
lake=712
ref=np.array(im)
for y in range(lake,H):
    t=(y-lake)/(H-lake)
    row=ref[int(lake-1-(y-lake)*.97)]
    ref[y]=np.roll(row,int(rng.gauss(0,3+14*t)),axis=0)*(.86-.45*t)+np.array([4,14,25])
    z.line((0,y,W,y),fill=int(130+90*t))
im=Image.fromarray(ref)
art=ImageDraw.Draw(im)
for i in range(1200):
    y=rng.randint(716,1079)
    x=int(rng.gauss(1120,29+(y-715)*.29)) if i<680 else rng.randrange(W)
    width=rng.randint(4,43)
    art.line((x,y,x+width,y),fill=rng.choice(['#ffad76','#bc7471','#e19b7b'] if i<680 else ['#464762','#32354f']))
for ctx,c in [(art,'#0a1629'),(z,240)]:
    ctx.polygon([(0,827),(521,1012),(725,1080),(0,1080)],fill=c)
    ctx.polygon([(1920,812),(1480,1019),(1384,1080),(1920,1080)],fill=c)
for x in [7,140,218,307,393,451,520,1515,1602,1774,1889,1912]:
    b=935+min(x,W-x)*.25
    ht=(1-min(x,W-x)/690)*rng.uniform(520,1090)
    for ctx,c in [(art,'#091628'),(z,248)]:ctx.polygon([(x-10,b+50),(x,b-ht),(x+11,b+50)],fill=c)
    for i in range(145):
        t=rng.random()
        y=b-ht+t*ht
        reach=ht*(.025+t*.17)*rng.uniform(.46,1.1)*rng.choice([-1,1])
        pts=[(x,y-ht*.06),(x+reach*.55,y),(x+reach,y+ht*.051),(x+reach*.28,y+ht*.033),(x,y+ht*.07)]
        for ctx,c in [(art,'#091628'),(z,248)]:ctx.polygon(pts,fill=c)
im.save(out/'lake.png')
dep.filter(ImageFilter.GaussianBlur(2)).save(out/'depth.png')
