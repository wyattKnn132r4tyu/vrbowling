"""Core shapes solved so mass, low RG and differential match the published 15 lb specs.
Silhouettes are GUESSES (no cutaway image was readable); the numbers are real."""
import numpy as np
R=4.25; IN=2.54; LB=453.59237     # inches, g
# profile: (height, radius) unit-ish points, top to bottom along the pin axis, plus an optional second block radius
SHAPES={
 'led':     dict(pts=[(1,.0),(.98,.30),(.86,.55),(.66,.72),(.42,.74),(.2,.62),(.05,.5),(-.1,.5),(-.22,.66),(-.4,.72),(-.62,.62),(-.8,.45),(-.92,.42),(-1,.36),(-1,0)],rho=1.75,shell=1.0),
 'nodoubt': dict(pts=[(1,0),(1,.34),(.93,.44),(.70,.46),(.60,.60),(.48,.78),(.2,.84),(-.2,.84),(-.48,.78),(-.60,.60),(-.70,.46),(-.93,.44),(-1,.34),(-1,0)],rho=2.0,shell=.75),
 'pancake': dict(pts=[(1,0),(1,.8),(.8,1),(-.8,1),(-1,.8),(-1,0)],rho=2.2,shell=.35),
}
def lathe(pts,a,b,n=1500):
    p=np.array(pts); z=np.linspace(-1,1,n); r=np.interp(z,p[::-1,0],p[::-1,1]); return z*a,r*b
def props(shape,a,b,rf,rs=1.19,z0=0.):
    s=SHAPES[shape]; ri=R-s['shell']; z,r=lathe(s['pts'],a,b); z=z+z0; dz=z[1]-z[0]; k=IN**3
    ms=lambda rad,rho:(4/3*np.pi*rad**3*rho*k, .4*4/3*np.pi*rad**5*rho*k)
    m1,i1=ms(R,rs); m2,i2=ms(ri,rf-rs); d=s['rho']-rf
    dm=np.pi*r**2*dz*d*k; mc=dm.sum(); ia=(dm*r**2/2).sum(); it=(dm*(r**2/4+z**2)).sum()
    m=m1+m2+mc; zc=(dm*z).sum()/m
    return m/LB, np.sqrt((i1+i2+ia)/m), np.sqrt((i1+i2+it)/m-zc**2)
def solve(shape,rg,diff,w=15,rhos=(1.5,1.7,1.9,2.1,2.3,2.5,2.7,2.9,3.1),shells=(.75,.9,1.05,1.2,1.5),rss=(1.19,1.25,1.31,1.37)):
    """Search plausible core densities, shell thicknesses and sizes. Filler density is fixed by the total weight."""
    best=None; s=SHAPES[shape]; p=np.array(s['pts']); u=np.linspace(-1,1,400); prof=np.interp(u,p[::-1,0],p[::-1,1]); k=IN**3; du=u[1]-u[0]
    A,B=np.meshgrid(np.linspace(.3,3.3,151),np.linspace(.4,3.6,161),indexing='ij')
    s2,s4=(prof**2).sum()*du,(prof**4).sum()*du; z1=(prof**2*u).sum()*du; z2=(prof**2*u*u).sum()*du
    V=np.pi*A*B**2*s2*k; Ia=np.pi*A*B**4*s4/2*k; It=Ia/2+np.pi*A**3*B**2*z2*k; Z=np.pi*A**2*B**2*z1*k
    M=w*LB
    for sh,rs in [(x,y) for x in shells for y in rss]:
        ri=R-sh; v2=4/3*np.pi*ri**3*k; v1=4/3*np.pi*R**3*k
        for rc in rhos:
            rf=(M-v1*rs+v2*rs-V*rc)/(v2-V); d=rc-rf
            i0=.4*(v1*R**2*rs+v2*ri**2*(rf-rs)); lo=np.sqrt((i0+Ia*d)/M); hi=np.sqrt((i0+It*d)/M-(Z*d/M)**2)
            e=np.hypot((lo-rg)/.002,(hi-lo-diff)/.001)+4*np.clip(.7-rf,0,9)*10+4*np.clip(rf-1.45,0,9)*10+(np.hypot(A,B*.5)>ri-.05)*99
            e=e+.25*abs(B/A-s.get('asp',.75))
            e=np.where(np.isfinite(e),e,1e9)
            n=np.unravel_index(e.argmin(),e.shape)
            if best is None or e[n]<best[0]: best=(e[n],dict(a=float(A[n]),b=float(B[n]),core=rc,filler=float(rf[n]),shell=sh,cover=rs,rg=float(lo[n]),diff=float(hi[n]-lo[n]),lb=w))
    return best[1]
if __name__=='__main__':
    SHAPES['pancake']['asp']=1.6
    for a in (('led',2.632,.034),('nodoubt',2.485,.051),('pancake',2.68,.008)): print(a,solve(*a))
