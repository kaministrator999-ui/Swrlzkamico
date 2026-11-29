import numpy as np

def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
def paint(p,uv,f,src):
 H,W=src.shape[:2];out=src.copy();occupied=np.zeros((H,W),bool);edited=np.zeros_like(occupied)
 for ids in f:
  tri=p[ids]
  aa,bb,cc=uv[ids]*[W,-H]+[0,H]
  x0=max(0,int(np.floor(min(aa[0],bb[0],cc[0]))));x1=min(W,int(np.ceil(max(aa[0],bb[0],cc[0])))+1)
  y0=max(0,int(np.floor(min(aa[1],bb[1],cc[1]))));y1=min(H,int(np.ceil(max(aa[1],bb[1],cc[1])))+1)
  if x1<=x0 or y1<=y0:continue
  xx,yy=np.meshgrid(np.arange(x0,x1,dtype=np.float32)+.5,np.arange(y0,y1,dtype=np.float32)+.5)
  det=(bb[1]-cc[1])*(aa[0]-cc[0])+(cc[0]-bb[0])*(aa[1]-cc[1]);assert abs(det)>1e-10
  u=((bb[1]-cc[1])*(xx-cc[0])+(cc[0]-bb[0])*(yy-cc[1]))/det;v=((cc[1]-aa[1])*(xx-cc[0])+(aa[0]-cc[0])*(yy-cc[1]))/det
  inside=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7);sl=np.s_[y0:y1,x0:x1];occupied[sl]|=inside
  if ids.max()>=6763 or tri[:,1].max()<4.12 or tri[:,2].max()<.045:continue
  X,Y,Z=np.moveaxis(u[...,None]*tri[0]+v[...,None]*tri[1]+(1-u-v)[...,None]*tri[2],2,0);A=abs(X)
  c=src[sl].astype(np.float32);r,g,b=np.moveaxis(c,2,0);lum=.2126*r+.7152*g+.0722*b
  gold=smooth((r-b-8)/20)*smooth((g-b-3)/15);cyan=smooth((g-r-8)/20)*smooth((b-r-5)/25);purple=smooth((b-g-15)/22)*smooth((r-g-6)/18)
  eye=np.exp(-((A-.11)/.099)**6-((Y-4.49)/.085)**6)
  mouth=np.exp(-(A/.082)**6-((Y-4.365)/.035)**6)
  brows=np.exp(-((A-.10)/.095)**6-((Y-4.55)/.04)**6)
  mask=smooth((Y-4.13)/.10)*smooth((4.68-Y)/.10)*smooth((Z-.045)/.10)*smooth((.23-A)/.055)*(1-np.maximum.reduce([gold,cyan,purple,eye,mouth,brows]))
  level=70+.35*lum+5*np.exp(-((Y-4.43)/.09)**2-((A-.13)/.065)**2)
  tone=np.stack([level*1.04,level*.98,level*1.18],2)
  d=c*(1-mask[...,None]*.75)+tone*mask[...,None]*.75
  active=inside&(mask>.003);out[sl][active]=np.uint8(np.clip(d,0,255))[active];edited[sl]|=active
 known=occupied.copy();active=edited.copy()
 for _ in range(8):
  nk=known.copy();na=active.copy()
  for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
   take=(~nk)&np.roll(known,(dy,dx),(0,1))&np.roll(active,(dy,dx),(0,1))
   if dy==1:take[0,:]=False
   if dy==-1:take[-1,:]=False
   if dx==1:take[:,0]=False
   if dx==-1:take[:,-1]=False
   out[take]=np.roll(out,(dy,dx),(0,1))[take];nk[take]=True;na[take]=True
  known,active=nk,na
 return out,dict(facePixels=int(edited.sum()),changedPixels=int(np.any(src!=out,axis=2).sum()),geometryUnchanged=True)
