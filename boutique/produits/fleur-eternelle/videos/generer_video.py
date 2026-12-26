import subprocess, sys
from PIL import Image, ImageFilter, ImageDraw, ImageFont
D='/home/user/bot-dropshipping/boutique/produits/fleur-eternelle/'
OUT=D+'videos/tiktok-1-presentation.mp4'
W,H,FPS=1080,1920,30
BOLD='/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
SEMI='/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
NAVY=(26,26,46); OR=(255,90,54); WHITE=(255,255,255)
def f(p,s): return ImageFont.truetype(p,s)
def bg_for(img):
    b=img.copy(); r=max(W/b.width,H/b.height); b=b.resize((int(b.width*r)+2,int(b.height*r)+2))
    x=(b.width-W)//2;y=(b.height-H)//2; b=b.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(40))
    return Image.blend(b,Image.new('RGB',(W,H),(20,20,30)),0.35)
# scenes: (image, top text lines [(text,color)], bottom label, duration)
S=[('1-roses-rouges.jpg',[('Le cadeau qui',WHITE),('ne fane jamais',OR)],'',3.0),
   ('1-roses-rouges.jpg',[('À construire',WHITE),('soi-même',OR)],'Roses rouges',2.6),
   ('2-pivoine-rose.jpg',[('À construire',WHITE),('soi-même',OR)],'Pivoine rose',2.6),
   ('3-fleurs-roses.jpg',[('À construire',WHITE),('soi-même',OR)],'Fleurs roses',2.6),
   ('4-le-trio.jpg',[('Les 3 modèles',WHITE),('44,99 €',OR)],'Trouvaille — lien en bio',3.4)]
def card(img,t,label,top):
    fr=bg_for(img)
    z=1.0+0.06*t  # slow zoom
    iw=int(W*0.94*z); ih=int(img.height*iw/img.width)
    im=img.resize((iw,ih))
    # crop to frame box 0.94W wide
    bw=int(W*0.94); bh=int(img.height*bw/img.width)
    x=(iw-bw)//2;y=(ih-bh)//2; im=im.crop((x,y,x+bw,y+bh))
    mask=Image.new('L',(bw,bh),0); ImageDraw.Draw(mask).rounded_rectangle((0,0,bw,bh),40,fill=255)
    py=(H-bh)//2+60
    fr.paste(im,((W-bw)//2,py),mask)
    d=ImageDraw.Draw(fr)
    fb=f(BOLD,118); yy=py-60-len(top)*130
    for txt,c in top:
        w=d.textlength(txt,font=fb); d.text(((W-w)/2+3,yy+4),txt,font=fb,fill=(0,0,0,120)); d.text(((W-w)/2,yy),txt,font=fb,fill=c); yy+=130
    if label:
        fl=f(SEMI,58); w=d.textlength(label,font=fl); x0=(W-w)/2-40; y0=py+bh+60
        d.rounded_rectangle((x0,y0,x0+w+80,y0+100),50,fill=OR if 'bio' not in label else WHITE)
        d.text((x0+40,y0+18),label,font=fl,fill=WHITE if 'bio' not in label else NAVY)
    return fr
imgs={s[0]:Image.open(D+s[0]).convert('RGB') for s in S}
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
   '-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-shortest','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-c:a','aac','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
XF=0.35; prev=None
for i,(fn,top,label,dur) in enumerate(S):
    n=int(dur*FPS)
    for k in range(n):
        fr=card(imgs[fn],k/FPS,label,top)
        if prev is not None and k<XF*FPS: fr=Image.blend(prev,fr,k/(XF*FPS))
        p.stdin.write(fr.tobytes())
    prev=fr
p.stdin.close(); p.wait(); print('done',OUT)
