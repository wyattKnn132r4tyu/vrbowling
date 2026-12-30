"""Seamless ball textures: 3D noise sampled on the sphere, saved as equirect albedo / ORM / height maps."""
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
K=int(__import__("os").environ.get("K","1")); W,H=2048*K,1024*K
F='/usr/share/fonts/opentype/inter/'
def grid():
    u=(np.arange(W)+.5)/W*2*np.pi; v=np.pi/2-(np.arange(H)+.5)/H*np.pi
    u,v=np.meshgrid(u.astype('f4'),v.astype('f4')); return np.stack([np.cos(v)*np.sin(u-np.pi),np.sin(v),np.cos(v)*np.cos(u-np.pi)],-1)
def noise(p,seed):
    """Tileable gradient noise, evaluated in threads by rows."""
    from concurrent.futures import ThreadPoolExecutor
    r=np.random.default_rng(seed); g=r.normal(size=(32768,3)).astype('f4'); g/=np.linalg.norm(g,axis=-1,keepdims=True)
    def part(q):
        q=q.reshape(-1,3); fl=np.floor(q); f=(q-fl).astype('f4'); i=fl.astype('i4')&31; w=f*f*f*(f*(f*6-15)+10); out=np.zeros(len(q),'f4')
        for c in range(8):
            d=(c&1,c>>1&1,c>>2&1); gg=g.take((((i[:,0]+d[0])&31)<<10)|(((i[:,1]+d[1])&31)<<5)|((i[:,2]+d[2])&31),0)
            o=sum((f[:,k]-d[k])*gg[:,k] for k in range(3))
            for k in range(3): o=o*(w[:,k] if d[k] else 1-w[:,k])
            out+=o
        return out
    with ThreadPoolExecutor(4) as ex: return np.concatenate(list(ex.map(part,np.array_split(p,32)))).reshape(p.shape[:2])
def fbm(p,seed,o=4):
    return sum(noise(p*2**k+k*7.3,seed+k)*.5**k for k in range(o))
def warp(p,seed,amt,f=1.):
    return p+amt*np.stack([fbm(p*f+9*k,seed+10*k,2) for k in range(3)],-1)
S=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
hexc=lambda h:(np.array([int(h[i:i+2],16) for i in(1,3,5)],'f4')/255)**2.2
mix=lambda a,b,t:a*(1-t[...,None])+b*t[...,None]
def text(items):
    """items: (string, font file, size px, u, v, rot). returns 0..1 mask"""
    m=Image.new('L',(W,H),0)
    for s,f,z,u,v,rot in items:
        fo=ImageFont.truetype(f,z); b=fo.getbbox(s); t=Image.new('L',(b[2]-b[0]+8,b[3]-b[1]+8),0)
        ImageDraw.Draw(t).text((4-b[0],4-b[1]),s,255,font=fo)
        t=t.rotate(rot,expand=True,resample=Image.BICUBIC); m.paste(t,(int(u*W-t.width/2),int(v*H-t.height/2)),t)
    return np.asarray(m,'f4')/255
def make(id):
    p=grid()
    if id=='purple':
        q=warp(p*1.15,3,1.7); a=S(-.3,.42,fbm(q*1.2,40)); fil=1-S(0,.10,np.abs(fbm(q*1.5+5,60)))
        c=mix(hexc('#2a0b52'),hexc('#5b1f9c'),a); c=mix(c,hexc('#8d55cf'),fil*.38*a)
        rough=.30+.06*fbm(p*9,80); metal=.0*a
        t=text([('HAMMER',F+'Inter-ExtraBoldItalic.otf',210*K//2,.5,.5,0),('PURPLE PEARL URETHANE',F+'Inter-Bold.otf',62*K//2,.5,.578,0),('78D',F+'Inter-ExtraBold.otf',96*K//2,.5,.63,0)]); fill=hexc('#f1eef7')
    elif id=='nodoubt':
        q=warp(p*1.0,7,2.1); n=fbm(q*1.1,41); m=fbm(q*1.0+11,55)
        c=mix(hexc('#3d434c'),hexc('#1238a6'),S(-.22,.20,n)); c=mix(c,hexc('#4d1690'),S(-.02,.30,m))
        fil=1-S(0,.05,np.abs(fbm(q*1.7+21,66))); c=mix(c,hexc('#8aa0cc'),fil*.16); c=c*(.75+.6*S(-.4,.5,fbm(q*2.6,77)))[...,None]
        rough=.11+.03*fbm(p*9,80); 
        t=text([('RADICAL',F+'Inter-ExtraBold.otf',120*K//2,.5,.425,0),('NO DOUBT',F+'Inter-ExtraBoldItalic.otf',230*K//2,.5,.51,0)]); fill=hexc('#ffffff')
    else:
        q=warp(p*.9,5,1.3); a=S(-.3,.4,fbm(q,42)); c=mix(hexc('#0b2f78'),hexc('#1f66c9'),a); c=mix(c,hexc('#7fb2ee'),.20*(1-S(0,.10,np.abs(fbm(q*1.4,62)))))
        rough=.17+.05*fbm(p*7,80)
        t=text([('15',F+'Inter-ExtraBold.otf',420*K//2,.5,.5,0),('HOUSE',F+'Inter-Bold.otf',90*K//2,.5,.63,0)]); fill=hexc('#f4f4ee')
    # wear: fine sanding lines wrapped around the ball plus sparse scuffs
    lines=noise(p*np.array([3,240,3],'f4'),90)
    amt={'purple':.05,'nodoubt':.02,'house':.03}[id]
    sc=S(.32,.5,noise(p*np.array([14,90,14],'f4')+3,95))*S(.0,.3,fbm(p*2.2,97)); wear={'purple':.10,'nodoubt':.03,'house':.22}[id]
    rough=np.clip(rough+amt*lines+wear*sc,.04,.8); c=mix(c,fill,t); rough=rough*(1-t)+.45*t
    h=.6-.5*np.asarray(Image.fromarray((t*255).astype('u1')).filter(ImageFilter.GaussianBlur(1.5)),'f4')/255
    # normal map from height (engraving depth)
    gx=np.gradient(h,axis=1)*3.5*K; gy=np.gradient(h,axis=0)*3.5*K; nz=1/np.sqrt(gx**2+gy**2+1)
    N=np.stack([-gx*nz,gy*nz,nz],-1)*.5+.5
    sv=lambda a,n,q=None:Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(n)
    sv(c**(1/2.2),f'art/{id}_albedo.png'); sv(np.stack([np.ones_like(rough),rough,np.zeros_like(rough)],-1),f'art/{id}_orm.png'); sv(N,f'art/{id}_normal.png')
for i in sys.argv[1:] or ['purple','nodoubt','house']: make(i)
