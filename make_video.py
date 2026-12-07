#!/usr/bin/env python3
"""ASTRAL AGE: The Eighth Gate — procedural 60s vertical video.

Renders 1080x1920 @24fps with PIL/numpy, synthesises a synth-pad soundtrack,
and pipes frames to ffmpeg (H.264 + AAC). Everything is generated here:
original character (Vess), original visuals, original audio. No assets.
"""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 1080, 1920, 24, 60
BEAT = DUR / 8.0
HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.join(os.path.dirname(HERE), "scratch")
os.makedirs(SCRATCH, exist_ok=True)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANSB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Vess's constellation: 8 stars = the 8 gates = her cloak sigil (the twist).
CONST = [(0.50,0.06),(0.78,0.20),(0.90,0.48),(0.74,0.76),(0.50,0.92),
         (0.26,0.76),(0.10,0.48),(0.22,0.20)]
CONST_LINKS = [(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(6,7),(7,0),(0,4),(7,3)]

def lerp(a,b,t): return a+(b-a)*t
def mix(c1,c2,t): return tuple(int(lerp(c1[i],c2[i],t)) for i in range(3))

def vgrad(w,h,stops):
    """Vertical gradient image from [(pos,(r,g,b)),...]."""
    arr = np.zeros((h,w,3),dtype=np.float32)
    ys = np.linspace(0,1,h)
    for i in range(len(stops)-1):
        p0,c0 = stops[i]; p1,c1 = stops[i+1]
        m = (ys>=p0)&(ys<=p1)
        t = np.where(p1>p0,(ys[m]-p0)/max(p1-p0,1e-6),0)
        for ch in range(3):
            arr[m,:,ch] = lerp(c0[ch],c1[ch],t)[:,None]
    return Image.fromarray(arr.astype(np.uint8))

def nebula(w,h,stops,blobs,seed,stars=260):
    img = vgrad(w,h,stops).convert("RGB")
    small = Image.new("RGB",(w//4,h//4),(0,0,0))
    d = ImageDraw.Draw(small)
    rng = random.Random(seed)
    for (x,y,r,c) in blobs:
        d.ellipse([x-r,y-r*0.62,x+r,y+r*0.62],fill=c)
    small = small.resize((w,h),Image.BILINEAR).filter(ImageFilter.GaussianBlur(46))
    img = Image.blend(img,Image.blend(img,small,0.85),0.55)
    d = ImageDraw.Draw(img,"RGBA")
    for _ in range(stars):
        x,y = rng.uniform(0,w),rng.uniform(0,h*0.92)
        r = rng.choice([1,1,1,2,2,3]); a = rng.randint(90,255)
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,250,235,a))
        if r==3:
            d.line([x-7,y,x+7,y],fill=(255,250,235,110),width=1)
            d.line([x,y-7,x,y+7],fill=(255,250,235,110),width=1)
    return img

def glow_sprite(size,color,peak=200):
    g = Image.new("L",(size,size),0)
    d = ImageDraw.Draw(g)
    for r in range(size//2,0,-2):
        a = int(peak*(1-r/(size/2))**2)
        d.ellipse([size//2-r,size//2-r,size//2+r,size//2+r],fill=a)
    out = Image.new("RGBA",(size,size),color+(0,))
    out.putalpha(g)
    return out

def paste_glow(img,cx,cy,size,color,peak=180):
    g = glow_sprite(size,color,peak)
    img.alpha_composite(g,(int(cx-size/2),int(cy-size/2)))

def striped_sun(d,cx,cy,r,top,mid,bot,cut=(0,0,0)):
    for yy in range(int(cy-r),int(cy+r)):
        t = (yy-(cy-r))/(2*r)
        c = mix(top,mid,t*2) if t<0.5 else mix(mid,bot,(t-0.5)*2)
        dx = math.sqrt(max(r*r-(yy-cy)**2,0))
        d.line([cx-dx,yy,cx+dx,yy],fill=c+(255,),width=1)
    # 80s stripe cuts, thicker toward the base
    y = cy + r*0.08; th = 3
    while y < cy+r:
        dx = math.sqrt(max(r*r-(y-cy)**2,0))
        d.rectangle([cx-dx,y,cx+dx,y+th],fill=cut+(255,))
        y += th + max(6,int(r*0.085)); th += 2

def grid_floor(img,horizon,color,alpha=150,vp_x=None):
    d = ImageDraw.Draw(img,"RGBA")
    vp_x = W//2 if vp_x is None else vp_x
    for i in range(-14,15):
        d.line([vp_x+i*26,horizon,vp_x+i*150,H],fill=color+(alpha,),width=2)
    y = horizon; step = 7
    while y < H:
        d.line([0,y,W,y],fill=color+(alpha,),width=2)
        y += step; step = int(step*1.32)+2

def sigil_sprite(size,color=(140,240,255),alpha=210,tri=True):
    s = Image.new("RGBA",(size,size),(0,0,0,0))
    d = ImageDraw.Draw(s,"RGBA")
    c = size/2
    for rr,w_ in [(0.49,4),(0.44,2),(0.36,3),(0.27,2)]:
        r = size*rr
        d.ellipse([c-r,c-r,c+r,c+r],outline=color+(alpha,),width=w_)
    for k in range(36):
        a = k*math.pi/18; r0,r1 = size*0.44,size*(0.49 if k%3==0 else 0.465)
        d.line([c+r0*math.cos(a),c+r0*math.sin(a),c+r1*math.cos(a),c+r1*math.sin(a)],
               fill=color+(alpha,),width=3 if k%3==0 else 2)
    for k in range(12):
        a = k*math.pi/6 + 0.26; r = size*0.315
        x,y = c+r*math.cos(a),c+r*math.sin(a)
        d.rectangle([x-4,y-4,x+4,y+4],outline=color+(alpha,),width=2)
    if tri:
        pts = [(c+size*0.24*math.cos(-math.pi/2+k*2*math.pi/3),
                c+size*0.24*math.sin(-math.pi/2+k*2*math.pi/3)) for k in range(3)]
        d.polygon(pts,outline=color+(alpha,),width=3)
    return s

def crystal(img,cx,base,h,w_,c_dark,c_mid,c_lite,lean=0):
    d = ImageDraw.Draw(img,"RGBA")
    tip = (cx+lean,base-h)
    pts = [(cx-w_,base),(cx-w_*0.55,base-h*0.55),tip,(cx+w_*0.6,base-h*0.5),(cx+w_,base)]
    d.polygon(pts,fill=c_mid+(255,))
    d.polygon([(cx-w_,base),(cx-w_*0.55,base-h*0.55),(cx,base-h*0.3),(cx-w_*0.2,base)],fill=c_dark+(255,))
    d.polygon([tip,(cx+w_*0.6,base-h*0.5),(cx,base-h*0.3)],fill=c_lite+(255,))
    d.polygon([(cx-w_*0.55,base-h*0.55),tip,(cx,base-h*0.3)],fill=mix(c_mid,c_lite,0.55)+(255,))
    d.line([tip,(cx,base-h*0.3)],fill=(255,255,255,200),width=3)
    d.line([(cx-w_*0.55,base-h*0.55),(cx-w_*0.2,base)],fill=(255,255,255,120),width=2)

def star4(d,cx,cy,r,color):
    d.polygon([(cx,cy-r),(cx+r*0.22,cy-r*0.22),(cx+r,cy),(cx+r*0.22,cy+r*0.22),
               (cx,cy+r),(cx-r*0.22,cy+r*0.22),(cx-r,cy),(cx-r*0.22,cy-r*0.22)],fill=color)

# ---------------------------------------------------------------- Vess
def vess_sprite(height=1040, pose="raise", rim=(90,230,230)):
    """Vess, hooded star-cartographer. One design, reused every panel."""
    w_ = int(height*0.62)
    s = Image.new("RGBA",(w_,height),(0,0,0,0))
    d = ImageDraw.Draw(s,"RGBA")
    cx = w_*0.44
    head_r = height*0.085
    hy = height*0.13
    cloak_top = hy + head_r*0.55
    hem_y = height*0.985
    sw = w_*0.30  # shoulder half width
    hw = w_*0.40  # hem half width
    indigo = (38,30,86); indigo_d = (22,18,54); indigo_l = (72,60,140)
    # staff (behind cloak on the right side)
    staff_x = cx + sw*0.92
    staff_top = height*(0.045 if pose=="raise" else 0.10)
    staff_bot = height*(0.86 if pose=="plant" else 0.97)
    if pose=="raise": staff_top = height*0.03
    d.line([staff_x,staff_top+height*0.07,staff_x,staff_bot],fill=(196,150,70,255),width=max(6,int(height*0.009)))
    # orbiting ring + star at staff head
    ring_r = height*0.052
    rcx, rcy = staff_x, staff_top+height*0.045
    d.ellipse([rcx-ring_r,rcy-ring_r*0.42,rcx+ring_r,rcy+ring_r*0.42],outline=(255,214,120,255),width=max(4,int(height*0.006)))
    star4(d,rcx,rcy,height*0.045,(255,226,150,255))
    star4(d,rcx,rcy,height*0.02,(255,255,240,255))
    # cloak body: bell silhouette with wavy hem
    pts = [(cx-sw,cloak_top),(cx+sw,cloak_top),(cx+hw,hem_y-height*0.03)]
    for k in range(6,-1,-1):
        x = cx-hw + (2*hw)*(k/6)
        y = hem_y - (height*0.012 if k%2 else 0)
        pts.append((x,y))
    d.polygon(pts,fill=indigo+(255,))
    # cloak shading: darker left fall, lit right fall
    d.polygon([(cx-sw,cloak_top),(cx,cloak_top+height*0.02),(cx-hw*0.25,hem_y),(cx-hw,hem_y-height*0.03)],fill=indigo_d+(255,))
    d.polygon([(cx,cloak_top+height*0.02),(cx+sw,cloak_top),(cx+hw,hem_y-height*0.03),(cx+hw*0.45,hem_y)],fill=indigo_l+(120,))
    # fold lines
    for fx in (-0.55,-0.2,0.25,0.6):
        d.line([cx+fx*sw,cloak_top+height*0.1,cx+fx*hw*1.15,hem_y-height*0.02],fill=(16,12,40,160),width=max(3,int(height*0.004)))
    # rim light on the lit edge
    d.line([(cx+sw,cloak_top),(cx+hw,hem_y-height*0.03)],fill=rim+(230,),width=max(5,int(height*0.007)))
    d.line([(cx-sw,cloak_top),(cx-hw,hem_y-height*0.03)],fill=(255,120,200,150),width=max(4,int(height*0.005)))
    # gold trim band + sigil clasp (mini constellation)
    d.line([cx-sw*0.98,cloak_top+height*0.16,cx+sw*0.98,cloak_top+height*0.16],fill=(255,196,90,255),width=max(4,int(height*0.006)))
    clx, cly, clr = cx, cloak_top+height*0.115, height*0.042
    d.ellipse([clx-clr,cly-clr,clx+clr,cly+clr],fill=(30,24,70,255),outline=(255,206,100,255),width=max(4,int(height*0.006)))
    for (a,b) in CONST_LINKS:
        d.line([clx+(CONST[a][0]-0.5)*clr*1.5,cly+(CONST[a][1]-0.5)*clr*1.5,
                clx+(CONST[b][0]-0.5)*clr*1.5,cly+(CONST[b][1]-0.5)*clr*1.5],fill=(255,206,100,220),width=2)
    for (px,py) in CONST:
        x,y = clx+(px-0.5)*clr*1.5, cly+(py-0.5)*clr*1.5
        d.ellipse([x-3,y-3,x+3,y+3],fill=(255,230,160,255))
    # hood + pale mask face
    d.ellipse([cx-head_r*1.28,hy-head_r*1.35,cx+head_r*1.28,hy+head_r*1.15],fill=indigo_d+(255,))
    d.arc([cx-head_r*1.28,hy-head_r*1.35,cx+head_r*1.28,hy+head_r*1.15],300,80,fill=rim+(255,),width=max(5,int(height*0.007)))
    d.ellipse([cx-head_r*0.82,hy-head_r*0.95,cx+head_r*0.82,hy+head_r*0.95],fill=(238,232,222,255))
    d.ellipse([cx-head_r*0.82,hy-head_r*0.95,cx+head_r*0.82,hy+head_r*0.2],fill=(214,204,190,255))
    # gold brow sigil on mask
    star4(d,cx,hy-head_r*0.52,head_r*0.16,(230,170,60,255))
    # glowing amber eyes (bigger when facing camera)
    er = head_r*(0.20 if pose=="front" else 0.15)
    for sgn in (-1,1):
        ex = cx + sgn*head_r*0.36; ey = hy + head_r*0.02
        d.ellipse([ex-er*1.9,ey-er*1.9,ex+er*1.9,ey+er*1.9],fill=(255,170,40,90))
        d.ellipse([ex-er,ey-er,ex+er,ey+er],fill=(255,176,46,255))
        d.ellipse([ex-er*0.4,ey-er*0.4,ex+er*0.4,ey+er*0.4],fill=(255,244,200,255))
    # hand on staff
    hx, hyy = staff_x, cloak_top+height*0.13
    d.ellipse([hx-height*0.02,hyy-height*0.02,hx+height*0.02,hyy+height*0.02],fill=(238,232,222,255))
    if pose=="map":
        # glowing star-map scroll held in front
        mx0,my0,mx1,my1 = cx-w_*0.34,height*0.40,cx+w_*0.30,height*0.66
        d.rectangle([mx0,my0,mx1,my1],fill=(250,240,205,255))
        d.rectangle([mx0,my0,mx1,my1],outline=(230,170,60,255),width=6)
        for (a,b) in CONST_LINKS:
            d.line([mx0+(mx1-mx0)*CONST[a][0],my0+(my1-my0)*CONST[a][1],
                    mx0+(mx1-mx0)*CONST[b][0],my0+(my1-my0)*CONST[b][1]],fill=(120,80,200,255),width=4)
        for (px,py) in CONST:
            x,y = mx0+(mx1-mx0)*px,my0+(my1-my0)*py
            star4(d,x,y,14,(255,170,40,255))
        d.ellipse([mx0-8,my0-8,mx0+16,my0+16],fill=(230,170,60,255))
        d.ellipse([mx1-16,my0-8,mx1+8,my0+16],fill=(230,170,60,255))
    return s

def chrome_text(text,size,tracking=6):
    font = ImageFont.truetype(SERIF,size)
    tmp = Image.new("L",(10,10),0)
    td = ImageDraw.Draw(tmp)
    widths = [td.textlength(ch,font=font) for ch in text]
    tw = int(sum(widths)+tracking*(len(text)-1))+40
    th = int(size*1.5)
    mask = Image.new("L",(tw,th),0)
    md = ImageDraw.Draw(mask)
    x = 20
    for ch,wch in zip(text,widths):
        md.text((x,size*0.18),ch,font=font,fill=255)
        x += wch+tracking
    grad = vgrad(tw,th,[(0.0,(255,255,255)),(0.34,(190,240,255)),(0.5,(90,140,220)),
                         (0.56,(255,190,240)),(0.78,(255,150,210)),(1.0,(255,220,170))])
    out = Image.new("RGBA",(tw,th),(0,0,0,0))
    out.paste(grad,(0,0),mask)
    # dark outline + neon under-glow
    edge = Image.new("RGBA",(tw,th),(0,0,0,0))
    em = mask.filter(ImageFilter.MaxFilter(9))
    edge.paste((16,10,40,255),(0,0),em)
    glow = Image.new("RGBA",(tw,th),(0,0,0,0))
    glow.paste((120,220,255,160),(0,0),mask.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(8)))
    res = Image.new("RGBA",(tw,th),(0,0,0,0))
    res.alpha_composite(glow); res.alpha_composite(edge); res.alpha_composite(out)
    return res

def constellation_layer(w_,h_,color=(255,224,150),line_a=170,star_r=16):
    s = Image.new("RGBA",(w_,h_),(0,0,0,0))
    d = ImageDraw.Draw(s,"RGBA")
    for (a,b) in CONST_LINKS:
        d.line([w_*CONST[a][0],h_*CONST[a][1],w_*CONST[b][0],h_*CONST[b][1]],fill=color+(line_a,),width=4)
    for (px,py) in CONST:
        x,y = w_*px,h_*py
        star4(d,x,y,star_r,color+(255,))
        d.ellipse([x-5,y-5,x+5,y+5],fill=(255,255,245,255))
    return s

# ---------------------------------------------------------------- scenes
def bg1():
    img = nebula(W,H,[(0,(16,8,52)),(0.45,(74,20,110)),(0.75,(150,40,120)),(1,(30,10,60))],
        [(200,300,320,(90,40,160)),(880,520,360,(190,60,140)),(540,1050,420,(70,30,130))],seed=11)
    d = ImageDraw.Draw(img,"RGBA")
    striped_sun(d,W//2,560,330,(255,214,120),(255,130,150),(255,80,170),cut=(74,20,110))
    # sea horizon + reflection shimmer
    d.rectangle([0,1330,W,H],fill=(24,10,58,255))
    rng = random.Random(5)
    for i in range(90):
        y = 1360+i*6; ln = rng.randint(30,190); x = W//2+rng.randint(-260,260)-ln//2
        d.line([x,y,x+ln,y],fill=mix((255,170,150),(255,90,170),i/90)+(160,),width=3)
    d.line([0,1330,W,1330],fill=(255,190,160,255),width=4)
    # shore rocks silhouette
    d.polygon([(0,1920),(0,1620),(140,1560),(300,1640),(520,1580),(760,1650),(940,1570),(1080,1630),(1080,1920)],fill=(12,6,30,255))
    return img.convert("RGBA")

def bg2():
    img = nebula(W,H,[(0,(4,26,52)),(0.5,(10,60,90)),(1,(6,20,50))],
        [(250,350,340,(20,110,140)),(850,700,380,(30,60,140)),(540,300,300,(120,40,140))],seed=22)
    d = ImageDraw.Draw(img,"RGBA")
    d.rectangle([0,1240,W,H],fill=(4,22,44,255))
    img = img.convert("RGBA")
    spill = Image.new("RGBA",(W,H),(0,0,0,0))
    ImageDraw.Draw(spill).polygon([(470,1240),(610,1240),(760,H),(320,H)],fill=(140,240,255,52))
    img.alpha_composite(spill)
    grid_floor(img,1240,(90,230,230),150)
    d = ImageDraw.Draw(img,"RGBA")
    d.line([0,1240,W,1240],fill=(150,255,255,255),width=4)
    # gate pillars
    for gx in (170,910):
        d.polygon([(gx-46,1240),(gx-30,420),(gx+30,420),(gx+46,1240)],fill=(200,225,255,255))
        d.polygon([(gx-46,1240),(gx-30,420),(gx,420),(gx,1240)],fill=(120,160,220,255))
        d.polygon([(gx,420),(gx+30,420),(gx+46,1240),(gx,1240)],fill=(240,250,255,255))
    d.rectangle([140,360,940,430],fill=(220,238,255,255))
    d.rectangle([140,360,940,392],fill=(255,255,255,255))
    return img.convert("RGBA")

def bg3():
    img = nebula(W,H,[(0,(26,10,64)),(0.55,(52,22,104)),(1,(20,10,48))],
        [(540,700,480,(90,50,170)),(150,300,260,(50,90,180)),(930,350,260,(160,60,170))],seed=33)
    d = ImageDraw.Draw(img,"RGBA")
    d.rectangle([0,1560,W,H],fill=(16,8,40,255))
    # giant amethyst crystals framing the shot
    crystal(img,120,1620,1080,120,(70,40,150),(140,90,220),(220,190,255),lean=40)
    crystal(img,250,1620,760,90,(60,80,170),(110,150,230),(210,235,255),lean=20)
    crystal(img,960,1620,1120,125,(70,40,150),(150,95,225),(225,195,255),lean=-40)
    crystal(img,825,1620,700,85,(90,50,160),(170,110,230),(240,210,255),lean=-15)
    crystal(img,540,1620,420,70,(60,80,170),(120,160,235),(215,240,255),lean=0)
    crystal(img,400,1640,300,55,(70,40,150),(140,90,220),(220,190,255),lean=12)
    crystal(img,680,1640,320,58,(70,40,150),(150,95,225),(225,195,255),lean=-12)
    img = img.convert("RGBA")
    paste_glow(img,540,1180,760,(170,120,255),150)
    paste_glow(img,540,1650,820,(190,150,255),130)
    return img

def bg4():
    img = nebula(W,H,[(0,(8,14,58)),(0.55,(34,26,96)),(1,(14,10,50))],
        [(200,260,300,(60,60,160)),(880,300,320,(140,50,150)),(540,900,380,(40,80,150))],seed=44)
    d = ImageDraw.Draw(img,"RGBA")
    for (mx,my,mr,c1,c2) in [(185,430,150,(240,240,250),(170,180,215)),(895,430,150,(255,226,190),(215,175,150))]:
        d.ellipse([mx-mr,my-mr,mx+mr,my+mr],fill=c1+(255,))
        d.ellipse([mx-mr*0.5,my-mr*0.35,mx-mr*0.1,my+mr*0.05],fill=c2+(255,))
        d.ellipse([mx+mr*0.15,my+mr*0.25,mx+mr*0.5,my+mr*0.55],fill=c2+(255,))
        d.ellipse([mx-mr*1.45,my-mr*0.22,mx+mr*1.45,my+mr*0.22],outline=(255,220,170,220),width=5)
    # light bridge: bright arc deck + rails (low in frame so Vess fills the middle)
    for k in range(41):
        t = k/40; x = lerp(185,895,t); y = 1360 - math.sin(t*math.pi)*110
        d.ellipse([x-16,y-16,x+16,y+16],fill=(170,240,255,255))
    d.line([(185+ (895-185)*(k/40), 1360-math.sin(k/40*math.pi)*110) for k in range(41)],fill=(220,250,255,255),width=14)
    d.line([(185+ (895-185)*(k/40), 1300-math.sin(k/40*math.pi)*110) for k in range(41)],fill=(255,200,240,200),width=4)
    for k in range(0,41,4):
        t=k/40; x=lerp(185,895,t); y=1360-math.sin(t*math.pi)*110
        d.line([x,y-60,x,y],fill=(170,240,255,180),width=4)
    # bridge glow under-deck
    d.line([(185+ (895-185)*(k/40), 1392-math.sin(k/40*math.pi)*110) for k in range(41)],fill=(120,200,255,90),width=26)
    d.rectangle([0,1560,W,H],fill=(10,8,38,255))
    d.polygon([(0,1920),(0,1660),(240,1600),(480,1680),(720,1610),(1080,1670),(1080,1920)],fill=(8,6,30,255))
    img = img.convert("RGBA")
    paste_glow(img,540,1180,700,(120,160,255),110)
    return img

def bg5():
    img = nebula(W,H,[(0,(10,10,54)),(0.5,(40,24,96)),(1,(18,12,52))],
        [(300,300,320,(70,50,160)),(800,600,340,(150,60,150)),(540,1200,400,(40,70,140))],seed=55)
    d = ImageDraw.Draw(img,"RGBA")
    # observatory dome + pillars
    d.pieslice([240,180,840,780],180,360,fill=(200,220,250,255))
    d.pieslice([240,180,840,780],180,360,outline=(255,255,255,255),width=6)
    d.rectangle([505,150,575,330],fill=(10,10,40,255))
    d.rectangle([505,150,575,330],outline=(255,220,160,255),width=4)
    for px in (120,960):
        d.rectangle([px-34,760,px+34,1560],fill=(170,195,240,255))
        d.rectangle([px-34,760,px,1560],fill=(110,140,200,255))
        d.rectangle([px-52,720,px+52,770],fill=(230,242,255,255))
    d.rectangle([0,1560,W,H],fill=(12,10,40,255))
    d.line([0,1560,W,1560],fill=(255,214,140,255),width=4)
    return img.convert("RGBA")

def bg6():
    img = nebula(W,H,[(0,(6,30,44)),(0.45,(30,50,90)),(1,(40,20,70))],
        [(300,250,320,(30,120,110)),(820,350,340,(120,60,160))],seed=66,stars=200)
    d = ImageDraw.Draw(img,"RGBA")
    # chrome dunes: smooth metallic bands
    bands = [((210,225,255),(120,150,220)),((255,200,235),(170,110,200)),
             ((190,245,235),(90,170,190)),((255,225,180),(200,140,120)),((200,210,250),(110,120,200))]
    y = 1080
    for i,(lite,dark) in enumerate(bands):
        pts = [(0,H)]
        for x in range(0,W+40,40):
            pts.append((x, y + math.sin(x/210+i*1.7)*46 + i*30))
        pts.append((W,H))
        d.polygon(pts,fill=mix(lite,dark,0.45)+(255,))
        top = [(x, y + math.sin(x/210+i*1.7)*46 + i*30) for x in range(0,W+40,40)]
        d.line(top,fill=lite+(255,),width=7)
        y += 165
    return img.convert("RGBA")

def bg7():
    img = nebula(W,H,[(0,(14,8,56)),(0.5,(52,24,104)),(1,(16,10,48))],
        [(540,650,520,(100,50,170)),(180,300,260,(40,90,160)),(900,320,260,(160,60,150))],seed=77)
    return img.convert("RGBA")

def bg8():
    img = nebula(W,H,[(0,(30,16,80)),(0.4,(120,50,130)),(0.72,(230,120,130)),(1,(60,24,70))],
        [(540,420,460,(200,110,150)),(200,250,260,(90,50,170)),(880,280,260,(240,160,120))],seed=88)
    d = ImageDraw.Draw(img,"RGBA")
    striped_sun(d,W//2,1330,300,(255,230,160),(255,160,140),(255,100,160),cut=(120,50,130))
    d.rectangle([0,1600,W,H],fill=(20,10,44,255))
    d.polygon([(0,1920),(0,1660),(260,1600),(540,1670),(820,1605),(1080,1665),(1080,1920)],fill=(14,8,34,255))
    d.line([0,1600,W,1600],fill=(255,200,160,255),width=4)
    return img.convert("RGBA")

# ---------------------------------------------------------------- frames
TITLE = None; TITLE_SM = None; SIGIL = None; SIGIL_GOLD = None
VESS = {}; CONST_L = None
BGS = []

def build_assets():
    global TITLE,TITLE_SM,SIGIL,SIGIL_GOLD,CONST_L,BGS
    TITLE = chrome_text("ASTRAL AGE",118)
    TITLE_SM = chrome_text("ASTRAL AGE",72)
    SIGIL = sigil_sprite(900)
    SIGIL_GOLD = sigil_sprite(900,color=(255,214,130))
    CONST_L = constellation_layer(920,620)
    for pose in ("raise","walk","plant","front","map"):
        VESS[pose] = vess_sprite(1080,pose)
    BGS = [bg1(),bg2(),bg3(),bg4(),bg5(),bg6(),bg7(),bg8()]

def zoom_crop(img,t,amt=0.075,cx=0.5,cy=0.46):
    s = 1.0 + amt*t
    cw,ch = int(W/s),int(H/s)
    x0 = int((W-cw)*cx); y0 = int((H-ch)*cy)
    return img.crop((x0,y0,x0+cw,y0+ch)).resize((W,H),Image.BILINEAR)

def put_vess(img,pose,cx,base_y,hgt,bob=0.0):
    spr = VESS[pose]
    w_ = int(spr.width*hgt/spr.height)
    r = spr.resize((w_,hgt),Image.BILINEAR)
    x = int(cx - w_*0.44); y = int(base_y - hgt + bob)
    img.alpha_composite(r,(x,y))
    return (cx + w_*0.44*0 + (w_*0.44+ (w_*0.30*0.92)) - w_*0.44, y)  # approx staff head x

def staff_head(cx,base_y,hgt,pose):
    w_ = int(VESS[pose].width*hgt/VESS[pose].height)
    x = cx - w_*0.44
    sx = x + (w_*0.44 + w_*0.30*0.92)
    sy = (base_y-hgt) + hgt*(0.075 if pose=="raise" else 0.145)
    return sx,sy

def twinkles(img,t,seed,n=26):
    d = ImageDraw.Draw(img,"RGBA")
    rng = random.Random(seed)
    for i in range(n):
        x = rng.uniform(30,W-30); y = rng.uniform(30,H*0.8)
        ph = rng.uniform(0,6.28)
        a = int(90+150*abs(math.sin(t*3.1+ph)))
        r = 3+2*abs(math.sin(t*2.2+ph))
        star4(d,x,y,r,(255,246,220,a))

def frame(beat,t):
    """beat 0..7, t 0..1 within beat. Returns RGBA 1080x1920."""
    img = zoom_crop(BGS[beat],t).copy()
    pulse = 0.75+0.25*math.sin(t*math.pi*4)
    bob = math.sin(t*math.pi*2)*7
    d = ImageDraw.Draw(img,"RGBA")
    if beat==0:
        sig = SIGIL.rotate(t*28,resample=Image.BILINEAR,expand=False)
        img.alpha_composite(sig.resize((760,760),Image.BILINEAR),(160,180))
        img.alpha_composite(TITLE,((W-TITLE.width)//2,86))
        put_vess(img,"raise",W//2,1730,1120,bob)
        sx,sy = staff_head(W//2,1730,1120,"raise")
        paste_glow(img,sx,sy,int(300*pulse),(255,210,120),190)
    elif beat==1:
        sig = SIGIL.rotate(-t*36,resample=Image.BILINEAR,expand=False)
        img.alpha_composite(sig.resize((860,860),Image.BILINEAR),(110,300))
        paste_glow(img,W//2,730,int(620*pulse),(120,240,255),130)
        put_vess(img,"walk",W//2,1560,1060,bob)
        sx,sy = staff_head(W//2,1560,1060,"walk")
        paste_glow(img,sx,sy,int(260*pulse),(255,210,120),180)
        # gate light spill on floor
    elif beat==2:
        paste_glow(img,W//2,1150,int(700*pulse),(190,140,255),150)
        put_vess(img,"walk",W//2,1660,980,bob)
        sx,sy = staff_head(W//2,1660,980,"walk")
        paste_glow(img,sx,sy,int(280*pulse),(255,210,120),190)
        for k,(gx,gy,gs) in enumerate([(250,520,300),(830,460,340),(540,320,260)]):
            s_ = SIGIL_GOLD.rotate(t*30*(1 if k%2 else -1)+k*40,resample=Image.BILINEAR,expand=False)
            img.alpha_composite(s_.resize((gs,gs),Image.BILINEAR),(gx-gs//2,gy-gs//2))
    elif beat==3:
        # comet sweeping across the upper sky
        cxp = lerp(-150,W+150,t); cyp = lerp(210,600,t)
        for k in range(16):
            fx = cxp-k*30; fy = cyp-k*13
            r = max(5,30-k*1.7)
            d.ellipse([fx-r,fy-r,fx+r,fy+r],fill=(190,245,255,int(210-k*12)))
        star4(d,cxp,cyp,52,(255,255,250,255))
        paste_glow(img,cxp,cyp,320,(170,235,255),185)
        vx = lerp(340,740,t)
        vy = 1360-math.sin(t*math.pi)*110
        put_vess(img,"walk",vx,vy+16,830,0)
        sx,sy = staff_head(vx,vy+16,830,"walk")
        paste_glow(img,sx,sy,int(240*pulse),(255,210,120),180)
    elif beat==4:
        # sky constellation matches the map (the setup): framed behind Vess
        cl = CONST_L.resize((960,540),Image.BILINEAR)
        img.alpha_composite(cl,(60,820))
        sig = SIGIL.rotate(t*22,resample=Image.BILINEAR,expand=False)
        img.alpha_composite(sig.resize((500,500),Image.BILINEAR),(290,150))
        put_vess(img,"map",W//2,1680,1060,bob)
        sx,sy = staff_head(W//2,1680,1060,"map")
        paste_glow(img,sx,sy,int(240*pulse),(255,210,120),170)
        paste_glow(img,W//2,1150,int(560*pulse),(255,220,150),110)
    elif beat==5:
        # aurora ribbons
        for band,(col,base,amp,ph) in enumerate([((110,255,190),300,60,0.0),((255,130,220),430,74,1.6),((140,220,255),560,52,3.1)]):
            pts = [(x, base+math.sin(x/190+ph+t*2.4)*amp) for x in range(0,W+40,40)]
            for off,a in [(26,40),(13,80),(0,170)]:
                d.line([(x,y+off) for x,y in pts],fill=col+(a,),width=15 if off==0 else 26)
            # aurora curtains: translucent vertical streaks hanging from the ribbon
            for (x,y) in pts[::2]:
                ln = 120+55*math.sin(x/140+ph+t*1.7)
                d.line([x,y+8,x-14,y+ln],fill=mix(col,(20,60,70),0.45)+(255,),width=30)
        put_vess(img,"plant",430,1560,1040,0)
        sx,sy = staff_head(430,1560,1040,"plant")
        paste_glow(img,sx,sy,int(260*pulse),(255,210,120),190)
        # gate 7 igniting: pillar of light right of Vess, grows with t
        gx = 760; gh = int(lerp(500,1250,t))
        d.rectangle([gx-26,1560-gh,gx+26,1560],fill=(200,255,235,200))
        d.rectangle([gx-10,1560-gh,gx+10,1560],fill=(255,255,250,255))
        paste_glow(img,gx,1560-gh,int(340*pulse),(180,255,220),200)
        sg = SIGIL.resize((300,300),Image.BILINEAR).rotate(t*40,resample=Image.BILINEAR,expand=False)
        img.alpha_composite(sg,(gx-150,1560-gh-150))
        d.polygon([(gx-52,1560),(gx-34,1560-330),(gx+34,1560-330),(gx+52,1560)],fill=(170,200,240,255))
    elif beat==6:
        # seven floating monolith gates crowning Vess, beams converging
        sx,sy = staff_head(W//2,1660,1020,"raise")
        gates = [(150,980),(215,600),(420,330),(660,330),(865,600),(930,980),(540,215)]
        for k,(gx,gy) in enumerate(gates):
            lit = t*14 >= k+1
            d.line([gx,gy,sx,sy],fill=(255,224,150,165 if lit else 45),width=6)
        for k,(gx,gy) in enumerate(gates):
            lit = t*14 >= k+1
            body = (225,238,255) if lit else (105,115,155)
            d.polygon([(gx-62,gy+165),(gx-42,gy-165),(gx+42,gy-165),(gx+62,gy+165)],fill=body+(255,))
            d.polygon([(gx-62,gy+165),(gx-42,gy-165),(gx,gy-165),(gx,gy+165)],fill=mix(body,(40,50,90),0.4)+(255,))
            d.line([(gx+42,gy-165),(gx+62,gy+165)],fill=(255,220,160,255) if lit else (150,180,220,200),width=5)
            sg = (SIGIL_GOLD if lit else SIGIL).resize((175,175),Image.BILINEAR)
            img.alpha_composite(sg,(int(gx-87),int(gy-87)))
            if lit: paste_glow(img,gx,gy,280,(255,214,130),165)
        put_vess(img,"raise",W//2,1660,1020,bob)
        paste_glow(img,sx,sy,int(360*pulse),(255,220,150),210)
    elif beat==7:
        # payoff: the 8 gates form her own constellation overhead
        cl = CONST_L.resize((980,660),Image.BILINEAR)
        img.alpha_composite(cl,(50,150))
        for (px,py) in CONST:
            paste_glow(img,50+980*px,150+660*py,int(150*pulse),(255,220,150),150)
        sig = SIGIL_GOLD.rotate(t*18,resample=Image.BILINEAR,expand=False)
        img.alpha_composite(sig.resize((700,700),Image.BILINEAR),(190,780))
        put_vess(img,"front",W//2,1720,1140,bob)
        sx,sy = staff_head(W//2,1720,1140,"front")
        paste_glow(img,sx,sy,int(420*pulse),(255,226,160),220)
        star4(d,sx,sy,int(70*pulse),(255,255,240,255))
        img.alpha_composite(TITLE_SM,((W-TITLE_SM.width)//2,1760))
    twinkles(img,t+beat,seed=beat*7+3)
    # soft vignette for airbrushed finish
    return img

def make_audio(path):
    sr = 44100; n = sr*DUR
    t = np.arange(n)/sr
    out = np.zeros(n)
    chords = [(110.0,130.81,164.81),(87.31,110.0,130.81),(130.81,164.81,196.0),(98.0,123.47,146.83)]
    for ci,(f1,f2,f3) in enumerate(chords):
        seg = (t>=ci*15)&(t<(ci+1)*15)
        tt = t[seg]-ci*15
        env = np.minimum(tt/3.0,1)*np.minimum((15-tt)/3.0,1)
        pad = sum(np.sin(2*np.pi*f*tt+ph) for f,ph in [(f1,0),(f2,1.3),(f3,2.1),(f1*2,0.7),(f2*2,1.9)])
        pad += 0.4*np.sin(2*np.pi*f1*2.003*tt)
        out[seg] += 0.16*env*pad
    out += 0.10*np.sin(2*np.pi*55*t)*np.minimum(t/4,1)*np.minimum((DUR-t)/4,1)
    rng = random.Random(9)
    scale = [440,523.25,587.33,659.25,783.99,880]
    for k in range(56):
        start = 2.0+k*1.02+rng.uniform(-0.15,0.15)
        f = scale[rng.randrange(len(scale))]
        i0 = int(start*sr); ln = int(1.4*sr)
        tt = np.arange(ln)/sr
        out[i0:i0+ln] += 0.07*np.sin(2*np.pi*f*tt)*np.exp(-tt*3.2)
    out *= np.minimum(t/1.5,1)*np.minimum((DUR-t)/2.5,1)
    out = np.clip(out/np.max(np.abs(out))*0.85,-1,1)
    stereo = np.stack([out,out*0.97],axis=1)
    pcm = (stereo*32767).astype(np.int16)
    with wave.open(path,"wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

def main():
    build_assets()
    wav = os.path.join(SCRATCH,"pad.wav")
    make_audio(wav)
    video = os.path.join(HERE,"video.mp4")
    cmd = ["ffmpeg","-v","error","-y",
           "-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
           "-i",wav,
           "-c:v","libx264","-pix_fmt","yuv420p","-crf","19","-preset","veryfast",
           "-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",video]
    proc = subprocess.Popen(cmd,stdin=subprocess.PIPE)
    total = FPS*DUR; fade = int(FPS*0.5)
    prev_tail = None
    for f in range(total):
        beat = min(int(f/(FPS*BEAT)),7)
        bt = (f-beat*FPS*BEAT)/(FPS*BEAT)
        img = frame(beat,bt)
        # 0.5s crossfade into next beat at beat ends (midpoints untouched)
        local = f - beat*FPS*BEAT
        if beat<7 and local >= FPS*BEAT-fade:
            k = (local-(FPS*BEAT-fade))/fade
            nxt = frame(beat+1,0.0)
            img = Image.blend(img,nxt,k*0.85)
        proc.stdin.write(img.convert("RGB").tobytes())
        if f%240==0: print(f"frame {f}/{total}",flush=True)
    proc.stdin.close(); proc.wait()
    print("wrote",video,os.path.getsize(video))

if __name__=="__main__":
    main()
