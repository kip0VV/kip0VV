"""Swept-step Breakout with visible collisions and predictive paddle."""
from math import atan, cos, sin, pi, hypot, log2
from random import Random
from PIL import Image,ImageDraw
from datetime import timedelta

def run(counts,start,today,path):
 w,h=864,200
 xl,xr,roof,bottom=22,842,18,177
 rad=3.0
 pl_y=170;ph=4;pw=22
 def coords(c,r):return 32+15.2*c,25+13.8*r
 grid={(n//7,n%7):counts.get(start+timedelta(days=n),0) for n in range((today-start).days+1)}
 tiles={p for p,v in grid.items() if v}
 health={p:1+(min(2,int(log2(grid[p]))) if len(tiles)<20 else 0) for p in tiles}
 rects={p:(x,y,x+10.5,y+9.5) for p in tiles for x,y in [coords(*p)]}
 colors=[(18,30,54),(53,76,137),(74,102,188),(106,146,238),(119,202,255),(168,229,255)]
 base=Image.new('RGB',(w,h))
 base.putdata([(int(6+10*max(0,1-hypot((x-432)/610,(y-88)/150))),int(9+15*max(0,1-hypot((x-396)/610,(y-99)/175))),int(22+28*max(0,1-hypot((x-432)/630,(y-85)/170)))) for y in range(h) for x in range(w)])
 bd=ImageDraw.Draw(base);bd.rounded_rectangle((13,7,850,191),16,outline=(40,48,75));bd.line((23,182,842,182),fill=(43,62,104))
 # A fixed palette keeps moving frames small and prevents shimmering backgrounds.
 sample=base.copy(); sd=ImageDraw.Draw(sample)
 swatch=colors+[(137,223,255),(218,246,255),(238,255,255),(101,217,248)]
 for i,c in enumerate(swatch):sd.rectangle((i*46,125,i*46+45,170),fill=c)
 pal=sample.quantize(colors=128)
 def make_board():
    im=base.copy(); d=ImageDraw.Draw(im)
    for (c,r),n in grid.items():
        x,y=coords(c,r)
        if n and (c,r) not in tiles:continue
        tier=0 if not n else min(len(colors)-1,1+int(log2(n)))
        d.rounded_rectangle((x,y,x+10.5,y+9.5),1.6,fill=colors[tier])
    return im
 board=make_board()
 rng=Random(625)
 x=431. if not tiles or len(tiles)>=20 else min(802,max(62,sum(coords(*p)[0] for p in tiles)/len(tiles)-65))
 y=158.;xpad=x; vx,vy=(145.,-244.) if len(tiles)>=20 else (87.,-201.)
 speed=hypot(vx,vy);rebounds=0;destroyed=0;finished=False
 frames=[]; trail=[]; sparks=[]; frame=0; clock=0.0
 step=.003; sub=15
 left,right=xl+rad,xr-rad
 def reflect(q):
    m=(q-left)%(2*(right-left))
    return left+(m if m<right-left else 2*(right-left)-m)
 def choose_angle(q):
    if not tiles:return .4
    bottom_tiles=[p for p in tiles if (p[0],p[1]+1) not in tiles]
    opts=[]
    for p in bottom_tiles:
        a,b,_,_=rects[p]; yy=pl_y-rad-(b+rad)
        for cx in (a+5.25+.8,2*left-(a+5.25),2*right-(a+5.25)):
            angle=atan((cx-q)/yy)
            if abs(angle)>.96:continue
            if (q<left+pw+3 and angle>0) or (q>right-pw-3 and angle<0):
                continue
            opts.append((abs(angle-.20)**.7+rng.random()*.32,angle))
    if opts:return min(opts)[1]
    nearest=min(tiles,key=lambda p:abs(rects[p][0]+5.25-q)); aim=rects[nearest][0]+5.25
    return .82 if aim>q else -.82
 target=None
 def rgbline(d,points,fill,width=1):d.line(points,fill=fill,width=width)
 for frame in range(3300):
    for _ in range(sub):
        clock+=step
        if finished: break
        if vy>0 and y<pl_y-rad:
            land=reflect(x+vx*(pl_y-rad-y)/vy)
            if target is None: target=choose_angle(land)
            aim=max(left+pw,min(right-pw,land-target/.98*pw))
            # The paddle is quick, but position still changes continuously.
            xpad+=max(-500*step,min(500*step,aim-xpad))
        ox,oy=x,y
        x+=vx*step;y+=vy*step
        if x<left: x=2*left-x;vx=abs(vx)
        if x>right: x=2*right-x;vx=-abs(vx)
        if y<roof+rad:y=2*(roof+rad)-y;vy=abs(vy)
        if vy>0 and oy<=pl_y-rad<=y and abs(x-xpad)<=pw+rad:
            y=2*(pl_y-rad)-y
            angle=max(-1.04,min(1.04,.98*(x-xpad)/pw))
            if abs(angle)<.065:angle=.065 if vx>=0 else -.065
            rebounds+=1; speed=min(370,(284 if len(rects)>=20 else 220)+rebounds*1.35)
            vx=speed*sin(angle);vy=-speed*cos(angle);target=None
        if y>h+rad:finished=True;end_frame=frame; break
        if tiles:
            for tile in sorted(tiles):
                a,b,c,d=rects[tile]
                if not (a-rad<=x<=c+rad and b-rad<=y<=d+rad):continue
                dx=x-max(a,min(c,x));dy=y-max(b,min(d,y))
                if dx*dx+dy*dy>rad*rad:continue
                if oy>=d+rad or oy<=b-rad:vy=-vy;y=oy
                elif ox>=c+rad or ox<=a-rad:vx=-vx;x=ox
                elif abs(dx)>abs(dy):vx=-vx;x=ox
                else:vy=-vy;y=oy
                health[tile]-=1
                if not health[tile]:tiles.remove(tile);destroyed+=1
                target=None;board=make_board()
                for _ in range(11):
                    angle=rng.random()*2*pi;s=rng.uniform(23,84)
                    sparks.append((clock,x,y,cos(angle)*s,sin(angle)*s))
                if not tiles: won_when=clock
                break
        elif grid and destroyed and clock-won_when>.95:
            finished=True;end_frame=frame;break
        elif not rects and clock>8:
            finished=True;end_frame=frame;break
    im=board.copy();d=ImageDraw.Draw(im)
    trail.append((x,y));tail=trail[-9:]
    for j in range(len(tail)-1):
        alpha=j/8; d.line(tail[j:j+2],fill=(37+int(48*alpha),70+int(83*alpha),110+int(121*alpha)),width=1+(j>=5))
    for born,sx,sy,ux,uy in sparks:
        t=clock-born
        if 0<=t<.58:
            xx=sx+ux*t;yy=sy+uy*t+44*t*t;b=1-t/.58;r=1+1.5*b
            d.ellipse((xx-r,yy-r,xx+r,yy+r),fill=(int(80+75*b),int(120+99*b),int(190+65*b)))
    sparks=[s for s in sparks if clock-s[0]<.58]
    d.rounded_rectangle((xpad-pw,pl_y,xpad+pw,pl_y+ph),2,fill=(101,217,248))
    if y<h:
        d.ellipse((x-5,y-5,x+5,y+5),fill=(70,132,195));d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=(238,255,255))
    if not frames: first=im.copy()
    frames.append(im.quantize(palette=pal,dither=Image.Dither.NONE))
    if finished:break
 else:raise RuntimeError(f'Rally did not end: {len(rects)} active days, {destroyed} cleared, {rebounds} bounces, x={x:.0f}, y={y:.0f}.')
 # Short fade through the empty board between complete games; no live ball jump.
 frames.extend(Image.blend(im,base,j/12).quantize(palette=pal,dither=Image.Dither.NONE) for j in range(1,13))
 frames.extend(Image.blend(base,first,j/12).quantize(palette=pal,dither=Image.Dither.NONE) for j in range(1,13))
 tmp=path.with_suffix('.tmp')
 frames[0].save(tmp,format='GIF',save_all=True,append_images=frames[1:],duration=45,loop=0,optimize=False)
 tmp.replace(path)
 print(f'{sum(counts.values())} commits; {len(rects)} active days; {destroyed} bricks broken; {rebounds} paddle bounces, {clock:.1f} s game, {len(frames)} frames.')
