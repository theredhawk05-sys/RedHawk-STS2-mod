from PIL import Image, ImageEnhance, ImageFilter, ImageDraw
import math
src=Image.open("_front_clean.png").convert("RGBA"); src.thumbnail((300,370))
W,H=360,440; N=24
def clamp(x):return max(0,min(1,x))
S=lambda t:math.sin(t*2*math.pi)
def frame(dx=0,dy=0,rot=0,sx=1,sy=1,bright=1,sat=1,glow=None,alpha=1,fb=None):
    im=src; a=im.split()[3]; rgb=im.convert("RGB")
    if sat!=1: rgb=ImageEnhance.Color(rgb).enhance(sat)
    if bright!=1: rgb=ImageEnhance.Brightness(rgb).enhance(bright)
    im=rgb.convert("RGBA"); im.putalpha(a)
    im=im.resize((int(im.width*sx),int(im.height*sy)),Image.LANCZOS)
    layer=Image.new("RGBA",(W*2,H*2),(0,0,0,0))
    feet=H//2+H-20+int(dy)
    layer.paste(im,(W-im.width//2+int(dx),feet-im.height))
    layer=layer.rotate(rot,center=(W+int(dx),feet),resample=Image.BICUBIC)
    layer=layer.crop((W//2,H//2,W//2+W,H//2+H))
    if alpha<1: layer.putalpha(layer.split()[3].point(lambda v:int(v*alpha)))
    bg=Image.new("RGBA",(W,H)); d=ImageDraw.Draw(bg)
    for y in range(H): d.line([(0,y),(W,y)],fill=(int(42-20*y/H),int(29-12*y/H),int(26-12*y/H),255))
    if glow:
        col,rad=glow
        g=Image.new("RGBA",(W,H),col+(0,)); g.putalpha(layer.split()[3].filter(ImageFilter.GaussianBlur(rad)).point(lambda v:min(255,int(v*1.4))))
        bg=Image.alpha_composite(bg,g)
    bg=Image.alpha_composite(bg,layer)
    if fb is not None:
        cx=W//2+30-int(170*fb); cy=230; r=int(12+26*fb)
        ov=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(ov)
        for rr,c in [(r*1.6,(217,56,30,120)),(r*1.2,(255,154,42,200)),(r*.7,(255,246,192,255))]:
            od.ellipse([cx-rr,cy-rr,cx+rr,cy+rr],fill=c)
        bg=Image.alpha_composite(bg,ov.filter(ImageFilter.GaussianBlur(2)))
    return bg.convert("RGB")
def atk(t):
    k=0 if t<.4 else (clamp((t-.4)/.15) if t<.55 else clamp(1-(t-.55)/.2))
    return frame(dx=int(60*k),rot=-4*k)
def cast(t):
    k=math.sin(clamp((t-.2)/.4)*math.pi)
    return frame(sx=1+.06*k,sy=1+.06*k,bright=1+.2*k,glow=((255,154,42),14) if k>.05 else None,fb=clamp((t-.45)/.5) if t>.45 else None)
def hurt(t):
    k=0 if t<.5 else (1 if t<.6 else clamp(1-(t-.6)/.4)); on=.5<=t<.7
    return frame(dx=int(-22*k),rot=5*k,bright=2.2 if on else 1,sat=.3 if on else 1)
def die(t):
    k=clamp((t-.35)/.65); return frame(dy=int(10*k),rot=80*k,alpha=1-.75*k)
anims={"idle_loop":lambda t:frame(dy=-5*S(t/2)**2,sy=1+.012*S(t/2)**2),
"attack":atk,"cast":cast,"hurt":hurt,"die":die,
"low_health_loop":lambda t:frame(dy=-2*S(t/2)**2,rot=1.5*S(t),sy=.985+.015*math.cos(t*math.pi)**2),
"wings_form":lambda t:frame(dy=-5*S(t/2)**2,bright=1+.15*S(t/2)**2,glow=((255,176,48),10+14*S(t/2)**2))}
for name,f in anims.items():
    fr=[f(i/N) for i in range(N)]
    fr[0].save(f"gifs/{name}.gif",save_all=True,append_images=fr[1:],duration=70,loop=0)
    if name=="cast": fr[15].save("_chk_cast.png")
