"""Optional rebuild of the site's procedural seabed, beach and lawn maps.
NumPy calculates fields in physical coordinates. Pillow encodes the RGB arrays.
The main USD generator uses the packaged maps and has no dependency on these libraries.
"""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
rng=np.random.default_rng(83121)

def save(name,a,q=93):
    Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(ROOT/(name+'.jpg'),quality=q,subsampling=0)

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def noise(x,y,n,m=None):
    m=m or n
    u,v=x*n,y*m
    a,b=np.floor(u).astype('i'),np.floor(v).astype('i')
    f,g=smooth(u-a),smooth(v-b)
    grid=rng.uniform(-1,1,(m,n)).astype('f')
    return ((1-f)*((1-g)*grid[b%m,a%n]+g*grid[(b+1)%m,a%n])+
            f*((1-g)*grid[b%m,(a+1)%n]+g*grid[(b+1)%m,(a+1)%n]))

def coast(n=3072):
    # Distance from the two concentric ellipses and their round end caps.
    # Domain warp changes the width of the offshore sand shoals only.
    axis=(np.arange(n,dtype='f')+.5)/n
    u,v=axis[None,:],axis[::-1,None]
    x,y=1200*(u-.5),1200*(v-.5)+64
    rad=np.hypot(x,y)
    for _ in range(3):
        sy=y*(1+11/np.maximum(35,rad-11))
        rad=np.hypot(x,sy)
    tip=np.arccos(-96/224)
    d=np.where(np.arctan2(np.abs(x),sy)>tip,np.hypot(abs(x)-235*np.sin(tip),y+96)-65,abs(rad-235)-65)
    c=noise(u,v,15); k=noise(u,v,42); s=noise(u+0.012*k,v+.008*c,78,111)
    rip=noise(u+.003*s,v+.004*k,237,388)
    sand=d*(1+.31*c+.24*k+.125*s+.051*rip)
    # Broad shallow apron with patchy eelgrass, sand bars, and a deeper fairway.
    edge=smooth((590-np.maximum(abs(x),abs(y-64)))/135)
    patch=noise(u+.015*k+.002*s,v+.007*s,118,77)
    deep=(c*6+k*3+patch*1.5)*edge
    cols=[(8,57,69),(8,72,86),(13,95,105),(34,126,126),(73,154,139),(129,181,153),(173,201,167)]
    bands=[(53,186),(30,99),(16,64),(8,34),(1,16),(-1,6)]
    foam=np.exp(-((d-1.7-.57*rip-.83*s)/.84)**2)*(.59+.39*rip)
    foam+=.28*np.exp(-((d-3.84-.84*s-.49*rip)/.51)**2)*smooth((k+rip+.1)*1.64)
    fleck=noise(u+.0016*patch,v+.0012*rip,690,805)
    meadow=smooth((patch+.24*rip-.19)*2.6)*smooth((d-4)/19)*(1-smooth((d-50)/70))
    pattern=(.028*s+.032*rip+.024*fleck+.029*patch-.16*meadow)*edge
    out=np.empty((n,n,3),'u1')
    for i in range(3):
        channel=cols[0][i]+deep
        for (lo,hi),rgb in zip(bands,cols[1:]):
            channel=channel+(rgb[i]-channel)*(1-smooth((sand-lo)/(hi-lo)))
        channel=channel*(1+pattern)
        out[:,:,i]=np.clip(channel+(219-channel)*np.clip(foam+.14*foam*fleck,0,.95),0,255)
    save('Shelf_base',out,94)

def marble(n=1536):
    # Sparse mineral branches on polished white marble. Periodic turbulence
    # keeps the veins aligned across floor tiles and the walls of the showers.
    t=np.arange(n,dtype='f')/n
    x,y=t[None,:],t[:,None]
    a,b,c,d,e,f=[noise(x,y,i) for i in (3,9,24,64,173,489)]
    grain=rng.standard_normal((n,n)).astype('f')
    p=x+y+.145*a+.061*b+.026*c+.012*d+.006*e+.0023*f
    q=2*x+y-.135*a+.085*b+.026*c+.007*d+.0024*e+.0013*f
    v=abs(np.sin(np.pi*p))
    w=abs(np.sin(np.pi*q))
    trace=(np.exp(-v*49)*.84+np.exp(-v*12)*.31)*(.8+.37*c+.31*f)
    trace+=np.exp(-w*54)*smooth(.47+b+.43*e)*.77
    trace+=np.exp(-abs(np.sin(np.pi*(p+.096*b+.031*c+.007*e)))*88)*smooth(.39-a+.12*grain)*.54
    shade=181+1.5*a+1.6*b+1.2*c+.73*grain-46*trace
    save('Statuario_base',np.stack([shade+.65*trace,shade,shade-1.8*trace],-1),95)
    h=.12*trace+.005*e+.002*f
    dy,dx=np.gradient(h)
    save('Statuario_normal',np.stack((128+dx*96,128-dy*96,np.full_like(h,255)),-1))
    save('Statuario_rough',128+18*b+11*d+39*trace)

def ground(leaf,n=768):
    t=np.arange(n,dtype='f')/n
    x,y=t[None,:],t[:,None]
    a,b,c,r=[noise(x,y,f) for f in (4,13,57,158)]
    g=rng.standard_normal((n,n)).astype('f')
    if leaf:
        stems=noise(x+.005*r,y+.004*c,656,218)
        edge=noise(x,y,282,449)
        h=.18*c+.45*r+.9*stems+.41*edge+.25*g
        tone=180+16*a+10*b+13*c+10*r+35*stems+11*g
        tint=[b*11+8*a,-3*a,-6*b]
        strength=.74
    else:
        ripple=np.sin(2*np.pi*(34*y+4*x+.47*a+.35*b+.077*c))
        h=.58*ripple+.08*c+.083*r+.141*g
        tone=180+5*a+4*b+2*c+3.2*ripple+2.9*r+7*g-19*(g>2.22)
        tint=[b*1.3,0,-a*3]
        strength=.38
    key='Verdure' if leaf else 'Strand'
    save(key+'_base',np.stack([tone+k for k in tint],axis=2),89)
    nx=(np.roll(h,1,1)-np.roll(h,-1,1))*strength
    ny=(np.roll(h,-1,0)-np.roll(h,1,0))*strength
    length=(nx**2+ny**2+1)**-.5
    save(key+'_normal',127.5+127.5*np.stack([nx*length,ny*length,length],axis=2),83)
    save(key+'_rough',np.repeat((126+b*23+c*19+r*9+g*7)[:,:,None],3,axis=2),76)

if __name__=='__main__':
    coast()
    ground(False)
    ground(True)
    marble()
