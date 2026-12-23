# -*- coding: utf-8 -*-
"""Интерактивная новогодняя открытка — один файл, только стандартный Python.

Запуск: python3 New_Year_2027.py
Щёлкните по ёлке или нажмите Space. R — повторить, Esc — выход.
"""
import math
import random
import re
import textwrap
import sys
import time
from dataclasses import dataclass

W, H = 1080, 720
CX, TREE_TOP, TREE_BASE = 540, 204, 558
GOLD = "#ffe4a1"
ICE = "#e7f7ff"


def blend(a, b, t):
    t = max(0, min(1, t))
    return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}"
                         for i in (1, 3, 5))


def star_points(x, y, r, count=5, inner=.43, angle=-math.pi/2):
    return [(x+math.cos(angle+i*math.pi/count)*r*(1 if i%2==0 else inner),
             y+math.sin(angle+i*math.pi/count)*r*(1 if i%2==0 else inner))
            for i in range(count*2)]

def format_recipients(raw):
    """Use names as typed, with commas or semicolons separating recipients."""
    parts=[" ".join(part.split()) for part in re.split(r"[,;\n]+",raw) if part.strip()]
    if not parts:return ""
    if len(parts)==1:return parts[0]
    return ", ".join(parts[:-1])+" и "+parts[-1]


PALETTES = [
    ("#c64068", "#ff8aa3", "#8d234d", "#ffe4aa"),
    ("#228f95", "#62d9c9", "#12616c", "#e7f5ea"),
    ("#d49a3b", "#ffdc8a", "#a46a23", "#fff3c9"),
    ("#557bbb", "#9dbeed", "#34548e", "#f0e2b9"),
    ("#ac6ab9", "#e3a9e3", "#75468c", "#ffe1aa"),
    ("#eef2ed", "#ffffff", "#9cb6bd", "#cf5975"),
]


@dataclass
class Gift:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    rotation: float
    spin: float
    floor: float
    palette: tuple
    rest: bool = False


@dataclass
class Spark:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    maxlife: float
    color: str
    size: float
    rotation: float


class Scene:
    def __init__(self):
        self.rng = random.Random()
        self.snow = [[self.rng.uniform(0,W), self.rng.uniform(0,H),
                      self.rng.uniform(1,3.8),self.rng.uniform(18,65),
                      self.rng.uniform(0,math.tau)] for _ in range(110)]
        self.recipients=""
        self.raw_recipients=""
        self.reset()

    def set_recipients(self,raw):
        self.raw_recipients=raw
        self.recipients=format_recipients(raw)
        self.reset()

    def reset(self):
        self.state = "tree"
        self.timer = 0.
        self.gifts = []
        self.sparks = []
        self.santa_x = -100.
        self.santa_direction = 1
        self.santa_step = 0.
        self.santa_walking = False
        self.active_gift = None
        self.pickup_time = 0.
        self.pickup_start = (0.,0.,0.,0.)
        self.collected = 0

    def click(self):
        if self.state == "tree":
            self.state, self.timer = "charge", 0.
        elif self.state == "celebrate":
            self.reset()

    def explode(self):
        self.state, self.timer = "burst", 0.
        # Pairs spread in opposite directions, like a magical firework.
        for i in range(32):
            side = -1 if i % 2 == 0 else 1
            self.gifts.append(Gift(
                CX + self.rng.uniform(-35,35), 382+self.rng.uniform(-36,38),
                side*self.rng.uniform(90,305), -self.rng.uniform(170,550),
                self.rng.uniform(28,57),self.rng.uniform(-.6,.6),
                self.rng.uniform(-5.4,5.4),self.rng.uniform(532,612),
                self.rng.choice(PALETTES)))
        for i in range(200):
            a=self.rng.uniform(0,math.tau)
            speed=self.rng.uniform(65,480)
            life=self.rng.uniform(.65,2.4)
            self.sparks.append(Spark(CX+self.rng.uniform(-40,40),
                380+self.rng.uniform(-35,35),math.cos(a)*speed,
                math.sin(a)*speed-65,life,life,
                self.rng.choice([GOLD,ICE,"#62e2c5","#f8b4c7","#aaf1ff"]),
                self.rng.uniform(1.4,5.2),self.rng.uniform(0,math.tau)))

    def step(self, dt, now):
        self.timer += dt
        for p in self.snow:
            p[0] = (p[0]+math.sin(now*.55+p[4])*13*dt) % W
            p[1] += p[3]*dt
            if p[1] > H+6:
                p[0],p[1]=self.rng.uniform(0,W),-6
        if self.state == "charge" and self.timer >= .38:
            self.explode()
        if self.state in ("burst","collect","celebrate"):
            for g in self.gifts:
                if g.rest or g is self.active_gift: continue
                g.vy += 620*dt
                g.x += g.vx*dt
                g.y += g.vy*dt
                g.rotation += g.spin*dt
                if g.x < g.size/2+8 or g.x > W-g.size/2-8:
                    g.x=max(g.size/2+8,min(W-g.size/2-8,g.x))
                    g.vx *= -.42
                floor=g.floor-g.size*.53
                if g.y>=floor and g.vy>0:
                    g.y=floor
                    if g.vy>95:
                        g.vy *= -.35
                        g.vx *= .61
                        g.spin *= .49
                    else:
                        g.vy=0
                        g.vx *= .86
                        g.spin *= .78
                        g.rotation *= .75
                        if abs(g.vx)<13 and abs(g.spin)<.35:
                            g.rest=True
                if g.y>=floor-.5 and g.vy<28:
                    g.rotation *= .87
            for s in self.sparks:
                s.x+=s.vx*dt;s.y+=s.vy*dt
                s.vx*=max(0,1-.6*dt);s.vy+=175*dt
                s.rotation+=dt*2;s.life-=dt
            self.sparks=[s for s in self.sparks if s.life>0]
            if self.state=="burst" and self.timer>2.9:
                self.state="collect"
            if self.state=="collect":
                self.collect_gifts(dt)

    def collect_gifts(self, dt):
        """Walk to the next parcel, then lift it into the sack."""
        self.santa_walking=False
        if self.active_gift is not None:
            g=self.active_gift
            self.pickup_time+=dt
            u=min(1.,self.pickup_time/.24)
            sx,sy,size,rotation=self.pickup_start
            t=u*u*(3-2*u)
            bx=self.santa_x-self.santa_direction*43
            g.x=sx+(bx-sx)*t
            g.y=sy+(493-sy)*t-58*math.sin(math.pi*u)
            g.size=size*(1-.83*t)
            g.rotation=rotation+math.pi*.55*u
            if u>=1:
                self.gifts.remove(g)
                self.active_gift=None
                self.collected+=1
                for _ in range(7):
                    life=self.rng.uniform(.25,.55)
                    self.sparks.append(Spark(bx,493,
                        self.rng.uniform(-90,90),self.rng.uniform(-110,-30),
                        life,life,GOLD,self.rng.uniform(1,3.8),self.rng.uniform(0,math.tau)))
            return
        if self.gifts:
            # Work steadily from left to right, including the parcels at the edges.
            g=min(self.gifts,key=lambda k:k.x)
            target=max(52,min(W-52,g.x))
        else:
            g=None
            target=CX
        delta=target-self.santa_x
        move=math.copysign(min(abs(delta),165*dt),delta) if delta else 0
        if abs(move)>.01:
            self.santa_direction=1 if move>0 else -1
            self.santa_x+=move
            self.santa_step+=abs(move)*.062
            self.santa_walking=True
        if abs(target-self.santa_x)<1.:
            if g is not None:
                self.active_gift=g
                self.pickup_start=(g.x,g.y,g.size,g.rotation)
                self.pickup_time=0.
            else:
                self.state="celebrate"
                self.santa_walking=False
                self.santa_direction=1


class Artist:
    """Canvas drawing in a 1080 x 720 virtual coordinate system."""
    def __init__(self, canvas):
        self.c = canvas
        self.s=1
        self.ox=self.oy=0
        self.tag="bg"
        rng=random.Random(23)
        self.stars=[(rng.uniform(26,W-26),rng.uniform(24,480),rng.uniform(.5,2.0),
                     rng.uniform(0,math.tau)) for _ in range(155)]
        self.forest=[]
        for i in range(52):
            x=i*22+rng.uniform(-10,10)
            self.forest.append((x,rng.uniform(466,519),rng.uniform(38,128)))
        self.ornaments=[]
        # Ornament positions follow the shape of the evergreen.
        for y in (278,316,357,399,444,487,522):
            half=(y-TREE_TOP)*.43
            for i in range(max(2,round(half/24))):
                x=CX+(-half*.72+(i+.5)*(half*1.44)/max(2,round(half/24)))+rng.uniform(-7,7)
                self.ornaments.append((x,y+rng.uniform(-9,9),rng.uniform(5,9),rng.choice(PALETTES)))
        self.lights=[]
        for j in range(5):
            cy=292+j*48
            radius=38+j*23
            for i in range(15):
                f=i/14
                self.lights.append((CX+(2*f-1)*radius,cy+18*math.sin(math.pi*f),rng.uniform(0,math.tau)))
        self.needle_marks=[]
        rng=random.Random(91)
        for cy,half in ((283,50),(336,85),(396,112),(460,140),(520,164)):
            for _ in range(30):
                dx=rng.uniform(-half*.78,half*.78)
                self.needle_marks.append((CX+dx,cy+rng.uniform(-24,17),rng.uniform(4.5,12),rng.choice(["#3b9174","#2e7d65","#65a48a"])))

    def setup(self,w,h):
        self.s=min(w/W,h/H)
        self.ox=(w-W*self.s)/2;self.oy=(h-H*self.s)/2
        self.c.delete("all")
        self.tag="bg"
        self.background()

    def xy(self,x,y): return self.ox+x*self.s,self.oy+y*self.s
    def coords(self,points): return [v for x,y in points for v in self.xy(x,y)]
    def rect(self,x,y,x2,y2,fill,outline="",width=1):
        self.c.create_rectangle(*self.xy(x,y),*self.xy(x2,y2),fill=fill,outline=outline,width=max(1,width*self.s),tags=self.tag)
    def oval(self,x,y,rx,ry,fill,outline="",width=1):
        self.c.create_oval(*self.xy(x-rx,y-ry),*self.xy(x+rx,y+ry),fill=fill,outline=outline,width=max(1,width*self.s),tags=self.tag)
    def poly(self,pts,fill,outline="",smooth=False,width=1):
        self.c.create_polygon(*self.coords(pts),fill=fill,outline=outline,smooth=smooth,splinesteps=16,width=max(1,width*self.s),tags=self.tag)
    def line(self,pts,color,width=1,smooth=False):
        self.c.create_line(*self.coords(pts),fill=color,width=max(1,width*self.s),smooth=smooth,splinesteps=16,
                           capstyle="round",joinstyle="round",tags=self.tag)
    def text(self,x,y,text,size,color=ICE,family="Helvetica",weight="normal"):
        self.c.create_text(*self.xy(x,y),text=text,fill=color,font=(family,max(8,round(size*self.s)),weight),tags=self.tag)
    def pill(self,x,y,w,h,fill,edge):
        self.rect(x+h/2,y,x+w-h/2,y+h,fill)
        self.oval(x+h/2,y+h/2,h/2,h/2,fill)
        self.oval(x+w-h/2,y+h/2,h/2,h/2,fill)
        self.line([(x+h/2,y),(x+w-h/2,y)],edge)
        self.line([(x+h/2,y+h),(x+w-h/2,y+h)],edge)
    def glow(self,x,y,r,color,bg,steps=6):
        for i in range(steps,0,-1):
            t=i/steps
            self.oval(x,y,r*t,r*t,blend(color,bg,.68+.31*t))

    def background(self):
        # Deep teal winter sky with a warm horizon.
        for y in range(0,H,4):
            t=y/H
            self.rect(0,y,W,y+4.4,blend("#071522","#23475b",t**1.25))
        for x,y,r,_ in self.stars:
            self.oval(x,y,r,r,blend("#90c5d7","#122b3b",.45))
        # Moon with concentric glow (no external image assets).
        for i in range(18,0,-1):
            f=i/18
            self.oval(952,181,46+36*f,46+36*f,blend("#c1d9e2","#122b3b",.78+.22*f))
        self.oval(952,181,43,43,"#e4f0e9")
        self.oval(966,171,35,35,"#dbe9e6")
        self.oval(937,188,7,6,"#cfdfdf")
        self.oval(963,200,11,8,"#d1e1e0")
        # Distant mountains and frosted hills.
        self.poly([(-10,479),(87,397),(181,439),(299,362),(421,446),
                   (541,390),(665,446),(812,363),(936,445),(1090,374),
                   (1090,600),(-10,600)],"#193747")
        self.poly([(-10,502),(97,429),(221,465),(359,410),(532,481),(702,422),(870,482),
                   (1007,423),(1090,480),(1090,600),(-10,600)],"#204554")
        for i,(x,y,h) in enumerate(self.forest):
            col=("#1a3b47","#254c55","#2d555c")[i%3]
            self.pine(x,y,h,col)
        self.poly([(-20,514),(80,506),(196,530),(350,501),(535,517),(721,521),(933,493),
                   (1100,523),(1100,735),(-20,735)],"#668c9b",smooth=True)
        self.poly([(-20,557),(142,524),(303,563),(480,535),(653,554),(828,539),(1098,551),
                   (1105,735),(-20,735)],"#b4d2da",smooth=True)
        self.poly([(-20,602),(135,587),(265,606),(443,579),(579,600),(756,580),(928,601),(1105,585),
                   (1105,735),(-20,735)],"#d8e9e9",smooth=True)
        # Snowy shadow behind the focal area.
        for i in range(12,0,-1):
            f=i/12
            self.oval(CX,566,216*f+24,32*f+2,blend("#5a8296","#b4d2da",.48+.38*f))
        self.line([(30,26),(110,26)],"#597685")
        self.text(540,27,"✦   31 ДЕКАБРЯ 2026   /   1 ЯНВАРЯ 2027   ✦",11,"#a4ced3",weight="bold")
        self.text(540,77,"С Новым 2027 годом!",42,"#f7f3e7","Georgia","bold")

    def pine(self,x,y,h,c):
        self.rect(x-1.6,y-h*.13,x+1.6,y,c)
        for j in range(3):
            top=y-h+j*h*.23
            width=h*(.13+j*.055)
            bottom=top+h*.52
            self.poly([(x,top),(x-width,bottom-5),(x-width*.56,bottom-7),
                       (x-width*.8,bottom),(x+width*.8,bottom),(x+width*.56,bottom-7),(x+width,bottom-5)],c)

    def gift(self,g):
        x,y,w,r=g.x,g.y,g.size,g.rotation
        main,bright,dark,ribbon=g.palette
        def p(a,b):return (x+a*math.cos(r)-b*math.sin(r),y+a*math.sin(r)+b*math.cos(r))
        def polygon(pts,col):self.poly([p(a,b) for a,b in pts],col)
        w2=w/2;top=-w*.40;bottom=w*.43;d=w*.19
        # Slight isometric front, side and top faces.
        polygon([(-w2,top),(w2,top),(w2,bottom),(-w2,bottom)],main)
        polygon([(w2,top),(w2+d,top-d),(w2+d,bottom-d),(w2,bottom)],dark)
        polygon([(-w2,top),(w2,top),(w2+d,top-d),(-w2+d,top-d)],bright)
        polygon([(-w2-.025*w,top-.035*w),(w2+.025*w,top-.035*w),(w2+.025*w,top+.11*w),(-w2-.025*w,top+.11*w)],bright)
        ribbonw=w*.105
        polygon([(-ribbonw,top),(ribbonw,top),(ribbonw,bottom),(-ribbonw,bottom)],ribbon)
        polygon([(-w2,0),(w2,0),(w2,w*.11),(-w2,w*.11)],ribbon)
        polygon([(-ribbonw,top),(ribbonw,top),(ribbonw+d,top-d),(-ribbonw+d,top-d)],ribbon)
        # Ribbon bow.
        bow=p(0,top-d*.52)
        self.line([bow,p(-w*.26,top-w*.30),p(-w*.38,top-w*.43),
                   p(-w*.19,top-w*.49),bow],ribbon,max(2,w*.06),True)
        self.line([bow,p(w*.28,top-w*.26),p(w*.38,top-w*.40),
                   p(w*.22,top-w*.44),bow],ribbon,max(2,w*.06),True)
        self.oval(*bow,w*.069,w*.059,ribbon)

    def tree(self,t,pulse=1):
        def a(x,y):return (CX+(x-CX)*pulse,TREE_BASE+(y-TREE_BASE)*pulse)
        def poly(pts,c,smooth=False):self.poly([a(x,y) for x,y in pts],c,smooth=smooth)
        def line(pts,c,w=1,smooth=False):self.line([a(x,y) for x,y in pts],c,w*pulse,smooth)
        def oval(x,y,rx,ry,c):
            xx,yy=a(x,y);self.oval(xx,yy,rx*pulse,ry*pulse,c)
        poly([(CX-25,510),(CX+25,510),(CX+27,565),(CX-27,565)],"#705245")
        poly([(CX-11,512),(CX-4,512),(CX-4,565),(CX-11,565)],"#98725b")
        # Wide, irregular boughs; overlapping dark and light facets.
        layers=[(363,555,177),(317,502,150),(277,447,126),(242,388,94),(TREE_TOP,330,66)]
        for idx,(top,bot,half) in enumerate(layers):
            pts=[(CX,top),(CX-half*.17,top+36),(CX-half*.36,top+62),
                 (CX-half*.27,top+64),(CX-half*.58,bot-53),(CX-half*.45,bot-55),
                 (CX-half*.78,bot-30),(CX-half*.66,bot-34),(CX-half,bot-15),
                 (CX-half*.71,bot-8),(CX-half*.52,bot-13),(CX-half*.35,bot-1),
                 (CX-half*.14,bot-8),(CX,bot+1),(CX+half*.21,bot-5),
                 (CX+half*.42,bot-2),(CX+half*.58,bot-13),(CX+half*.77,bot-8),(CX+half,bot-14),
                 (CX+half*.68,bot-36),(CX+half*.78,bot-31),
                 (CX+half*.44,bot-57),(CX+half*.57,bot-50),
                 (CX+half*.24,top+57),(CX+half*.34,top+61),(CX+half*.15,top+29)]
            poly([(x+3,y+5) for x,y in pts],"#153a3e")
            poly(pts,["#215f50","#246d58","#287860","#308367","#3a9271"][idx])
            poly([(CX,top),(CX-half*.33,top+58),(CX-half*.48,bot-47),(CX-half*.71,bot-12),
                  (CX-half*.25,bot-20),(CX,bot-8),(CX-half*.13,bot-61)],"#34876a",True)
            poly([(CX,top+13),(CX+half*.28,top+60),(CX+half*.54,bot-49),(CX+half*.85,bot-16),
                  (CX+half*.27,bot-25),(CX,bot-9),(CX+half*.16,bot-58)],"#195b50",True)
            # Frost delicately lying on the left tips.
            poly([(CX,top+8),(CX-half*.12,top+31),(CX-half*.29,top+52),
                  (CX-half*.37,top+55),(CX-half*.20,top+32),(CX,top+8)],"#afd8cc",True)
            poly([(CX-half*.54,bot-52),(CX-half*.74,bot-22),(CX-half*.82,bot-18),
                  (CX-half*.72,bot-28),(CX-half*.58,bot-51)],"#b7d9d4",True)
        for x,y,length,c in self.needle_marks:
            if abs(x-CX)<(y-TREE_TOP)*.47:
                line([(x-length*.6,y),(x,y+length*.35),(x+length*.5,y-2)],c,.65)
        # Warm fairy-light garlands drape over the front of the branches.
        for j in range(5):
            cy=292+48*j;radius=38+23*j
            line([(CX-radius,cy),(CX-radius*.55,cy+13),(CX,cy+19),
                  (CX+radius*.55,cy+13),(CX+radius,cy)],"#9a9e64",1.3,True)
        for x,y,phase in self.lights:
            lum=(1+math.sin(t*2.7+phase))*.5
            oval(x,y,5.4+lum*2,5.4+lum*2,blend("#ebdc79","#347e64",.65))
            oval(x,y,2.3+lum*.6,2.3+lum*.6,blend("#ffce78","#fff5d5",lum))
        for x,y,r,colors in self.ornaments:
            main,highlight,shade,_=colors
            oval(x,y+r*.15,r,r,shade)
            oval(x,y,r*.92,r*.92,main)
            oval(x-r*.29,y-r*.34,r*.31,r*.29,highlight)
            line([(x,y-r-5),(x,y-r)],GOLD,.75)
        # Sparkling star topper, faceted into gold and light gold.
        sx,sy=a(CX,TREE_TOP-9);radius=28*pulse
        for i in range(7,0,-1):
            factor=i/7
            self.oval(sx,sy,radius+factor*17,radius+factor*17,
                      blend("#ffe6a0","#173a46",.72+.28*factor))
        pts=star_points(sx,sy,radius,5,.44)
        self.poly(pts,"#f5cb6b")
        for i in range(0,10,2):
            self.poly([(sx,sy),pts[i],pts[(i+1)%10]],"#fff2bc")
        self.oval(sx,sy,2+math.sin(t*3)*.6,2+math.sin(t*3)*.6,"#fff9de")

    def santa(self,scene,t):
        """Original illustrated Grandfather Frost, with an animated sack and steps."""
        x=scene.santa_x
        facing=scene.santa_direction
        swing=math.sin(scene.santa_step) if scene.santa_walking else 0
        bob=-abs(swing)*3+math.sin(t*2.7)*.7
        y=612+bob
        if scene.active_gift is not None:
            bend=math.sin(math.pi*min(1,scene.pickup_time/.24))
        else:bend=0
        def p(a,b):return (x+a*facing,y+b)
        def poly(pts,c,smooth=False):self.poly([p(a,b) for a,b in pts],c,smooth=smooth)
        def ov(a,b,rx,ry,c):
            xx,yy=p(a,b);self.oval(xx,yy,rx,ry,c)
        def ln(pts,c,width=1,smooth=False):self.line([p(a,b) for a,b in pts],c,width,smooth)
        # Footprint shadow, two softly swinging boots and red trousers.
        self.oval(x,616,51,10,"#9dbbc7")
        for a,k in ((-15,swing),(15,-swing)):
            dy=-max(0,k)*7
            poly([(a-10,-49),(a+10,-49),(a+8+k*7,-15+dy),(a-9+k*7,-15+dy)],"#a92c46")
            poly([(a-12+k*7,-21+dy),(a+11+k*7,-21+dy),
                  (a+19+k*7,-7+dy),(a+21+k*7,1+dy),(a-13+k*7,1+dy)],
                 "#263748",True)
            ln([(a-8+k*7,-1+dy),(a+17+k*7,-1+dy)],"#587181",1.3)
        # Sack grows as the gifts are placed inside.
        fullness=scene.collected/32
        sx=-43
        size=1+fullness*.28
        def sack(pts,c,smooth=True):
            poly([(sx+a*size,b) for a,b in pts],c,smooth)
        sack([(-11,-124),(1,-119),(12,-126),(13,-114),(7,-107),
              (31,-80),(32,-49),(19,-29),(-22,-29),(-35,-44),(-36,-75),(-19,-105)],"#773548")
        sack([(-10,-113),(10,-111),(17,-88),(20,-61),(8,-42),
              (-16,-39),(-27,-50),(-26,-74)],"#a65265")
        sack([(-12,-114),(3,-118),(15,-115),(11,-108),(-11,-108)],"#d8ab65",False)
        ln([(-56,-110),(-39,-109),(-33,-105)],"#f0cf88",2.4,True)
        ov(-48,-109,4,4,"#ffe4a1")
        # A long dark-crimson coat, ivory fur edging, golden belt buckle.
        dy=bend*9
        poly([(-25,-121+dy),(-33,-104+dy),(-40,-73),(-42,-39),
              (-35,-26),(35,-26),(44,-40),(38,-78),(28,-105+dy),(19,-121+dy)],"#96374e",True)
        poly([(-22,-119+dy),(-30,-97),(-33,-72),(-35,-42),
              (-21,-33),(1,-33),(0,-119+dy)],"#c94758",True)
        poly([(2,-115+dy),(26,-104),(36,-80),(38,-41),(18,-34),(3,-35)],"#ab344e",True)
        ln([(-38,-40),(-29,-32),(0,-31),(31,-32),(39,-41)],"#f6eee4",12,True)
        ln([(2,-121+dy),(1,-95),(1,-80),(2,-62),(1,-41)],"#fff4df",10,True)
        poly([(-37,-67),(37,-67),(37,-56),(-37,-56)],"#263747")
        poly([(-12,-69),(12,-69),(12,-54),(-12,-54)],"#e5b35d")
        poly([(-7,-65),(7,-65),(7,-58),(-7,-58)],"#334557")
        # Sleeves and mitten hands; reaching motion when lifting gifts.
        arm=math.sin(scene.santa_step+.5)*7 if scene.santa_walking else 0
        ln([(-25,-108+dy),(-35,-88),(-27,-74+arm)],"#a02d46",18,True)
        ln([(-35,-81+arm),(-27,-74+arm)],"#f5eee4",11)
        ov(-25,-69+arm,10,9,"#d9b06f")
        ln([(25,-108+dy),(36+17*bend,-87+8*bend),(30+28*bend,-74+13*bend-arm)],"#c74758",18,True)
        ln([(34+22*bend,-82+10*bend-arm),(30+28*bend,-74+13*bend-arm)],"#f7eee3",12)
        ov(32+29*bend,-68+14*bend-arm,11,10,"#e1ba7b")
        # Scarf, face, full white beard and a red fur-trimmed hat.
        ov(0,-125+dy,24,17,"#d7e5df")
        ln([(-21,-119+dy),(0,-116+dy),(18,-120+dy)],"#d7ad60",9,True)
        ov(0,-144+dy,25,24,"#f1d2b5")
        ov(-22,-143+dy,7,9,"#d7ab9b")
        ov(22,-143+dy,7,9,"#d7ab9b")
        poly([(-24,-141+dy),(-29,-128+dy),(-24,-112+dy),
              (-16,-104+dy),(-7,-110+dy),(0,-100+dy),(9,-109+dy),
              (18,-105+dy),(26,-115+dy),(29,-130+dy),(22,-141+dy),
              (16,-135+dy),(0,-133+dy),(-14,-135+dy)],"#e3edeb",True)
        poly([(-22,-138+dy),(-20,-123+dy),(-9,-113+dy),(0,-108+dy),
              (7,-114+dy),(13,-112+dy),(21,-124+dy),(20,-139+dy),
              (0,-132+dy)],"#fffbf2",True)
        ov(-10,-148+dy,3,3,"#263747");ov(10,-148+dy,3,3,"#263747")
        ln([(-17,-153+dy),(-10,-155+dy),(-5,-153+dy)],"#fcf8f2",3.3,True)
        ln([(5,-153+dy),(10,-155+dy),(16,-153+dy)],"#fcf8f2",3.3,True)
        ov(-18,-140+dy,5,3,"#e5a89e");ov(18,-140+dy,5,3,"#e5a89e")
        ov(0,-140+dy,6,5,"#e8b3a5")
        poly([(-2,-136+dy),(-10,-138+dy),(-19,-132+dy),(-8,-131+dy),(0,-134+dy)],"#fffdf5",True)
        poly([(2,-136+dy),(10,-138+dy),(19,-132+dy),(8,-131+dy),(0,-134+dy)],"#fffdf5",True)
        ln([(-4,-128+dy),(0,-126+dy),(4,-128+dy)],"#b37873",1.6,True)
        poly([(-26,-163+dy),(-24,-180+dy),(-12,-194+dy),
              (13,-198+dy),(32,-188+dy),(38,-173+dy),(23,-174+dy),
              (17,-164+dy)],"#bd4058",True)
        poly([(-20,-168+dy),(-16,-185+dy),(-5,-192+dy),(15,-193+dy),
              (26,-184+dy),(18,-180+dy),(-5,-170+dy)],"#d7616e",True)
        ln([(-26,-161+dy),(-13,-164+dy),(10,-163+dy),(26,-160+dy)],"#fcf7ed",11,True)
        ov(37,-177+dy,8.5,8.5,"#f9f8ef")
        # A little scattering of gold embroidery on the coat.
        for a,b in [(-23,-85),(22,-85),(-23,-49),(23,-49)]:
            xx,yy=p(a,b);self.poly(star_points(xx,yy,4,4,.34),GOLD)

    def frame(self,scene,t):
        self.c.delete("frame")
        self.tag="frame"
        raw=scene.recipients
        greeting=(raw+", с наступающим!") if raw else "Пусть новый год будет наполнен чудесами."
        lines=textwrap.wrap(greeting,width=64,break_long_words=True)
        for i,line in enumerate(lines):
            self.text(CX,121+i*20,line,16 if len(lines)>1 else 17,"#b8d5df")
        self.pill(886,12,164,30,"#163744","#466c78")
        self.text(968,27,"Изменить имена",11,"#c9e6e9",weight="bold")
        # Stars twinkle, while slightly transparent-looking snow falls.
        for i,(x,y,r,p) in enumerate(self.stars):
            if i%5==0:
                v=(1+math.sin(t*1.7+p))*.5
                self.oval(x,y,r+v*.45,r+v*.45,blend("#6090a0","#e9fcff",v))
        if scene.state in ("tree","charge"):
            scale=1.
            if scene.state=="charge":
                scale=1-.19*math.sin(min(1,scene.timer/.38)*math.pi/2)
            self.tree(t,scale)
            for x,y,w,i in [(369,579,41,0),(411,590,53,4),(454,577,34,2),(669,579,43,3),(713,589,50,1)]:
                self.gift(Gift(x,y,0,0,w,-.03 if i%2 else .025,0,0,PALETTES[i]))
            if scene.state=="charge":
                q=scene.timer/.38
                for j in range(12):
                    angle=math.tau*j/12+t*5
                    self.poly(star_points(CX+math.cos(angle)*119*(1-q*.5),384+math.sin(angle)*175*(1-q*.4),4+q*4,4),
                              GOLD)
        else:
            if scene.timer<.55:
                u=scene.timer/.55
                self.oval(CX,382,40+400*u,30+245*u,"",blend("#fff4d1","#537f8e",u),max(1,5*(1-u)))
                if u<.44:
                    for j in range(12):
                        angle=j*math.tau/12
                        x=CX+math.cos(angle)*(30+u*240);y=382+math.sin(angle)*(30+u*240)
                        self.line([(x,y),(x+math.cos(angle)*34,y+math.sin(angle)*34)],"#fbe8af",2.5)
            for g in sorted(scene.gifts,key=lambda k:k.y):
                if g is scene.active_gift: continue
                if g.y>500:
                    self.oval(g.x,min(g.floor,g.y+g.size*.5),g.size*.48,g.size*.11,"#adcbd3")
                self.gift(g)
            for s in scene.sparks:
                factor=max(0,s.life/s.maxlife)
                color=blend("#284657",s.color,min(1,factor*2))
                self.poly(star_points(s.x,s.y,s.size*factor+.6,4,.32,s.rotation),color)
            if scene.state in ("collect","celebrate"):
                self.santa(scene,t)
                if scene.active_gift is not None:
                    self.gift(scene.active_gift)
            if scene.state=="collect":
                self.text(CX,254,"Дед Мороз собирает подарки",25,"#fff1c8","Georgia","bold")
                self.text(CX,295,f"В мешке: {scene.collected} из 32",18,"#d1e7eb")
            if scene.state=="celebrate":
                title=(raw+"!") if raw else "С Новым годом!"
                chunks=textwrap.wrap(title,width=42,break_long_words=True)
                size=32 if len(chunks)==1 else 23
                start=245 if len(chunks)==1 else 220
                for i,chunk in enumerate(chunks):
                    self.text(CX,start+i*29,chunk,size,"#fff1c8","Georgia","bold")
                self.text(CX,309,"Пусть сбудутся мечты, а новый год принесёт радость!",18,"#d1e7eb")
                self.text(CX,339,"Счастья, здоровья и самых ярких приключений!",16,"#d1e7eb")
                self.text(CX,378,"✦   Все подарки собраны!   ✦",18,"#ffdf9a",weight="bold")
        # Snow in the foreground has two depths and soft colors.
        for x,y,r,speed,phase in scene.snow:
            if 24<y<642:
                c=blend("#93b6c8","#f7fcff",min(1,r/3.5))
                self.oval(x,y,r*.7,r*.7,c)
                if r>3.1:
                    self.line([(x-r*1.5,y),(x+r*1.5,y)],c,.7)
                    self.line([(x,y-r*1.5),(x,y+r*1.5)],c,.7)
        if scene.state=="celebrate":
            label="↻   Повторить волшебство"
        elif scene.state=="collect":
            label=f"Подарки: {scene.collected} / 32"
        elif scene.state in ("burst","charge"):
            label="Сюрприз!"
        else:
            label="✦   Нажми на ёлку"
        self.pill(382,647,316,42,"#153f4c","#5b8b94")
        self.text(CX,668,label,15,"#f5f8ee",weight="bold")
        self.text(CX,704,"Пробел — сюрприз   ·   R — повторить   ·   N — имена   ·   Esc — выход",10,"#507581")


def main():
    try:
        import tkinter as tk
    except ImportError:
        print("Нужен Python с Tkinter. Установите Python с python.org или python-tk для вашей версии Homebrew.")
        return
    root=tk.Tk()
    root.title("Новогоднее чудо — 2027")
    root.configure(bg="#071522")
    root.geometry("1080x720")
    root.minsize(630,420)
    canvas=tk.Canvas(root,bg="#071522",highlightthickness=0,bd=0)
    canvas.pack(fill="both",expand=True)
    scene,art=Scene(),Artist(canvas)
    root.update_idletasks()
    art.setup(canvas.winfo_width(),canvas.winfo_height())
    canvas.bind("<Configure>",lambda e:art.setup(e.width,e.height))
    # A compact start form; the entire card stays local.
    # No names are sent anywhere or stored on disk.
    name_form=tk.Frame(root,bg="#122c3a",highlightbackground="#60858d",highlightthickness=1,
                       padx=32,pady=26)
    tk.Label(name_form,text="Новогоднее чудо",font=("Georgia",24,"bold"),
             fg="#fff1d2",bg="#122c3a").pack(pady=(0,8))
    tk.Label(name_form,text="Кого поздравляем?",font=("Helvetica",16,"bold"),
             fg="#e1f4ef",bg="#122c3a").pack()
    tk.Label(name_form,text="Введи одно или несколько имён через запятую.",
             font=("Helvetica",12),fg="#abcbd2",bg="#122c3a").pack(pady=(8,15))
    names=tk.StringVar()
    entry=tk.Entry(name_form,textvariable=names,font=("Helvetica",15),
                   bg="#e8f3f1",fg="#173744",insertbackground="#173744",
                   relief="flat",justify="center",width=35)
    entry.pack(fill="x",ipady=9)
    tk.Label(name_form,text="Например: Анна, Максим",font=("Helvetica",11),
             fg="#9bbac6",bg="#122c3a").pack(pady=(8,2))
    error_var=tk.StringVar()
    tk.Label(name_form,textvariable=error_var,font=("Helvetica",11),
             fg="#ffb5c3",bg="#122c3a").pack(pady=(0,4))
    form_open=True

    def open_form():
        nonlocal form_open
        form_open=True
        names.set(scene.raw_recipients)
        error_var.set("")
        name_form.place(relx=.5,rely=.49,anchor="center")
        name_form.lift()
        entry.focus_set()
        entry.selection_range(0,"end")

    def submit(raw=None):
        nonlocal form_open
        value=names.get() if raw is None else raw
        if len(format_recipients(value))>115:
            error_var.set("Пожалуйста, не более 115 символов.")
            return
        scene.set_recipients(value)
        form_open=False
        name_form.place_forget()
        canvas.focus_set()

    tk.Button(name_form,text="Открыть открытку",font=("Helvetica",14,"bold"),
              command=submit,padx=20,pady=9).pack(fill="x",pady=(4,4))
    tk.Button(name_form,text="Продолжить без имён",font=("Helvetica",11),
              command=lambda:submit(""),padx=12,pady=5).pack(pady=(2,0))
    def enter_names(event):
        submit()
        return "break"
    entry.bind("<Return>",enter_names)
    def hit(e):
        if form_open:return
        x=(e.x-art.ox)/art.s;y=(e.y-art.oy)/art.s
        if 886<=x<=1050 and 12<=y<=42:
            open_form()
            return
        tree_hit=177<=y<=576 and abs(x-CX)<(y-177)*.46+32
        button_hit=382<=x<=698 and 647<=y<=689
        if (scene.state=="tree" and (tree_hit or button_hit)) or (scene.state=="celebrate" and button_hit):
            scene.click()
    def hover(e):
        if form_open:return
        x=(e.x-art.ox)/art.s;y=(e.y-art.oy)/art.s
        over=(scene.state=="tree" and 177<=y<=576 and abs(x-CX)<(y-177)*.46+32) or (scene.state in ("tree","celebrate") and 382<=x<=698 and 647<=y<=689) or (886<=x<=1050 and 12<=y<=42)
        canvas.configure(cursor="hand2" if over else "")
    canvas.bind("<Button-1>",hit);canvas.bind("<Motion>",hover)
    root.bind("<space>",lambda e:scene.click() if not form_open else None)
    root.bind("<r>",lambda e:scene.reset() if not form_open else None)
    root.bind("<R>",lambda e:scene.reset() if not form_open else None)
    root.bind("<n>",lambda e:open_form() if not form_open else None)
    root.bind("<N>",lambda e:open_form() if not form_open else None)
    root.bind("<Escape>",lambda e:root.destroy())
    open_form()
    last=time.perf_counter();start=last
    def tick():
        nonlocal last
        current=time.perf_counter()
        if not form_open:scene.step(min(.05,current-last),current-start)
        last=current
        art.frame(scene,current-start)
        root.after(32,tick)
    tick()
    root.mainloop()


def self_test():
    class Dummy:
        def __getattr__(self,name):
            # Test every draw call without requiring a window server.
            return lambda *a,**kw: None
    assert format_recipients("Анна")=="Анна"
    assert format_recipients(" Анна,  Максим ; Ольга  ")=="Анна, Максим и Ольга"
    assert format_recipients(" , ; ")==""
    s=Scene();s.set_recipients("Анна, Максим");a=Artist(Dummy())
    a.setup(1080,720);a.frame(s,0)
    s.click()
    for i in range(22):s.step(.02,i*.02)
    assert s.state=="burst" and len(s.gifts)==32 and s.sparks
    a.frame(s,.44)
    for i in range(2500):
        s.step(.02,.44+i*.02)
        if i%50==0:a.frame(s,i*.02)
        if s.state=="celebrate":break
    assert s.state=="celebrate" and s.collected==32, (s.state,s.collected)
    assert not s.gifts and abs(s.santa_x-CX)<1
    a.frame(s,50);s.click();assert s.state=="tree" and not s.gifts and s.collected==0
    assert s.recipients=="Анна и Максим"
    s.set_recipients("Ольга");assert s.recipients=="Ольга" and s.state=="tree"
    print("OK: ёлка, взрыв, Дед Мороз собирает все 32 подарка, финал и повтор.")


if __name__=="__main__":
    if "--self-test" in sys.argv:self_test()
    else:main()
