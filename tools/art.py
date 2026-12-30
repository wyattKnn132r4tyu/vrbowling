"""Procedural textures and sounds: lane boards, masking art, contact shadow, pin mesh colours, audio. Needs numpy + pillow."""
import numpy as np, os, wave
from PIL import Image, ImageDraw, ImageFilter
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/'); rng=np.random.default_rng(4)
sv=lambda a,p:Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(A+p)
def boards(path,light,dark,seam,seed):
    r=np.random.default_rng(seed); W,H=2048,4096; n=39; x=np.arange(W)/W*n; b=x.astype(int); fx=x-b
    def fft_noise(sx,sy):                                   # tileable stretched noise
        k=np.fft.rfft2(r.normal(size=(H,W))); fy=np.fft.fftfreq(H)[:,None]*H; fxx=np.fft.rfftfreq(W)[None]*W
        o=np.fft.irfft2(k*np.exp(-(fy/sy)**2-(fxx/sx)**2),s=(H,W)); return ((o-o.mean())/o.std()).astype('f4')
    grain=fft_noise(420,5); fine=fft_noise(800,24); broad=fft_noise(45,3)
    for i in range(n):                                      # each board gets its own offset so grain never crosses a seam
        m=b==i; s=int(r.integers(H)); grain[:,m]=np.roll(grain[:,m],s,0); broad[:,m]=np.roll(broad[:,m],s,0)
    y=np.arange(H)/H; joint=r.random((n,2)); tone=r.normal(0,1,(n,3)); seg=((y[:,None]>joint[:,0].min(0)*0+joint[b,0][None])*1+(y[:,None]>joint[b,1][None])*1)%2
    t=.5+.055*grain+.02*fine+.07*broad+.20*np.where(seg==0,tone[b,0][None],tone[b,1][None])
    c=np.array(dark)[None,None]*(1-np.clip(t,0,1)[...,None])+np.array(light)[None,None]*np.clip(t,0,1)[...,None]
    c=c*(1-seam*np.exp(-(np.minimum(fx,1-fx)/.018)**2))[None,:,None]
    for i in range(n):
        for j in joint[i]: c[:,b==i]*=(1-.35*np.exp(-(((y-j+.5)%1-.5)*H/2.2)**2))[:,None,None]
    sv(c,path)
boards('alley/lane.png',(.86,.68,.45),(.66,.45,.25),.45,1); boards('alley/approach.png',(.80,.60,.38),(.60,.40,.22),.35,2)
# masking unit art: night skyline of pins in the ball colours
W,H=4096,320; im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im)
g=np.linspace(0,1,H)[:,None,None]; x=np.linspace(0,1,W)[None,:,None]
bg=np.array([.10,.03,.24])*(1-g)+np.array([.78,.16,.20])*g**1.6; bg=bg+np.array([.0,.12,.42])*np.clip(np.sin(x*np.pi*3)*.5,0,1)*(1-g); im=Image.fromarray((np.clip(bg*np.ones((H,W,1)),0,1)*255).astype('u1')); d=ImageDraw.Draw(im)
prof=[(0,.42),(.15,.8),(.3,1),(.48,.78),(.62,.45),(.68,.38),(.78,.44),(.9,.53),(.97,.4),(1,.1)]
for i in range(46):
    cx=int((i+.5)*W/46+rng.integers(-22,22)); h=int(rng.integers(150,285)); w=h*.16; pts=[(cx+w*r,H+20-h*z) for z,r in prof]+[(cx-w*r,H+20-h*z) for z,r in prof[::-1]]
    s=float(rng.uniform(.12,.4)); d.polygon(pts,fill=(int(30+90*s),int(10+40*s),int(60+110*s)))
    for z in(.66,.71): d.line([(cx-w*.4,H+20-h*z),(cx+w*.4,H+20-h*z)],fill=(200,60,60),width=4)
im.filter(ImageFilter.GaussianBlur(.8)).save(A+'alley/masking.png')
y,x=np.mgrid[-1:1:128j,-1:1:128j]; r=np.hypot(x,y); a=np.clip(1-r,0,1)**1.7; sv(np.dstack([a*0,a*0,a*0,a]),'alley/shadow.png')
# sound
SR=44100
def wav(n,s,peak=.9):
    s=s/np.abs(s).max()*peak; w=wave.open(A+'audio/'+n+'.wav','wb'); w.setparams((1,2,SR,0,'NONE','')); w.writeframes((s*32767).astype('<i2').tobytes()); w.close()
t=lambda s:np.arange(int(SR*s))/SR
def band(n,lo,hi,seed=0,p=0):
    k=np.fft.rfft(np.random.default_rng(seed).normal(size=n)); f=np.fft.rfftfreq(n,1/SR); return np.fft.irfft(k*((f>lo)&(f<hi))*np.maximum(f,30)**p,n)
n=SR*3; roll=band(n,45,420,1,-.7); roll/=roll.std(); hi=band(n,500,2600,2,-.5); hi/=hi.std(); wav('roll',roll*(1+.18*np.sin(2*np.pi*4*np.arange(n)/SR))+.16*hi,.7)
for i in range(5):                                        # wood and plastic knock: damped modes plus a click
    q=t(.45); r=np.random.default_rng(20+i); s=sum(r.uniform(.4,1)*np.sin(2*np.pi*f*r.uniform(.94,1.06)*q+r.uniform(0,6))*np.exp(-q*k) for f,k in((620,28),(1180,36),(1730,44),(2650,60),(3900,85),(5200,120)))
    s+=band(len(q),1500,9000,30+i)/band(len(q),1500,9000,30+i).std()*np.exp(-q*160)*1.6; wav(f'pin{i}',s)
q=t(.6); wav('drop',np.sin(2*np.pi*(62+40*np.exp(-q*30))*q)*np.exp(-q*11)+.35*band(len(q),200,1800,9)/band(len(q),200,1800,9).std()*np.exp(-q*45))
q=t(1.6); s=band(len(q),70,900,12,-.4); wav('machine',s/s.std()*np.minimum(1,q*6)*np.minimum(1,(1.6-q)*4)*(1+.5*np.sin(2*np.pi*11*q)),.35)
n=SR*6; s=band(n,50,700,14,-1.1); f=int(SR*.5); e=np.linspace(0,1,f); s2=s[:-f].copy(); s2[:f]=s2[:f]*np.sqrt(e)+s[-f:]*np.sqrt(1-e); wav('room',s2,.25)
Image.open(os.path.join(A,'balls/icon_src.jpg')).convert('RGB').save(A+'../icon.png') if os.path.exists(os.path.join(A,'balls/icon_src.jpg')) else None
